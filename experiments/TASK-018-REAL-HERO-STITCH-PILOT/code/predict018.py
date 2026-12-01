"""Frozen-source two-order comparison. Increment-only corrections, no heldout decode."""
from geometry018 import *
import argparse,datetime,traceback
TASK=Path(__file__).resolve().parents[1]
NAMES=['RAW','BODY_FIRST','STITCH_FIRST']

def install_guard(run):
    blocked=set()
    for p in run.glob('*/FRAMES.json'):
        for f in read(p):
            if f['role']=='HOLDOUT':blocked.update(str(Path(f[k]).resolve()) for k in ['RGB','Mask','curves'] if f.get(k))
    seen=[]
    def hook(event,args):
        if event=='open' and isinstance(args[0],(str,bytes,Path)):
            p=str(Path(args[0]).resolve())
            if p in blocked or '/new-polyp-dxy/' in p or '/GT/' in p or '/evaluation/' in p:raise ValueError('PREDICTOR_READ_FORBIDDEN:'+p)
            if p.endswith(('.npz','.json','.png','.ply')):seen.append(p)
    sys.addaudithook(hook);return seen,blocked

def process(case,run,cfg):
    folder=run/case['id'];selection=read(folder/'SELECTION.json');out=folder/'prediction';out.mkdir(exist_ok=False)
    p1=dict(np.load(folder/'P1.npz'));ps=scene(p1['V'],p1['F'])
    sources=[];prior=[]
    for key in ['A','B']:
        m=dict(np.load(folder/(key+'.npz')));m['scene']=scene(m['V'],m['F']);m['samples']=samples(m,cfg['sample_faces']);sources.append(m);prior.append(read(folder/(key+'_SOURCE.json'))['old_bias_mm'])
    pair=[pair_support(sources[1-i],sources[i],sources[1-i]['samples'],sources[i]['samples'],cfg) for i in range(2)]
    train=[];validation=[];pdepth=[]
    for m,r in zip(sources,pair):
        uv=r['uv'];split=((np.floor(uv[:,0]/cfg['block_px'])+np.floor(uv[:,1]/cfg['block_px'])).astype(int)%2)==0
        pz=cast(ps,uv,m['K'],m['C'])[0]
        # Freeze identical stable support for both orders; P1 used only on those rays.
        support=r['stable']&np.isfinite(pz)
        train.append(support&split);validation.append(support&~split);pdepth.append(pz)
    can_fit=all(t.sum()>=cfg['min_fit_samples'] for t in train)
    proposed=np.array([np.median((r['native_z']-pz)[t]) if t.any() else 0. for r,pz,t in zip(pair,pdepth,train)])
    relative=float(np.median((pair[1]['native_z']-pair[1]['hit'])[train[1]])) if train[1].any() else 0.
    baseline=np.array([bounded_increment(o,x,cfg['delta_bound_mm'],cfg['total_axial_bound_mm']) for o,x in zip(prior,proposed)]) if can_fit else np.zeros(2)
    stitched=np.array([0.,bounded_increment(prior[1],relative,cfg['delta_bound_mm'],cfg['total_axial_bound_mm'])]) if can_fit else np.zeros(2)
    owner=ownership(*sources,cfg);keeps=[np.ones(len(sources[0]['F']),bool),owner['keep']]
    records={};files=[]
    for name,inc in zip(NAMES,[np.zeros(2),baseline,stitched]):
        corrected=[]
        for m,d in zip(sources,inc):
            V=apply_axial(m['V'],m['C'],d);corrected.append(dict(m,V=V))
        # Reuse 017 shared translation kernel on sampled stable observations.
        sample_meshes=[dict(V=apply_axial(m['samples']['P'],m['C'],d)) for m,d in zip(sources,inc)]
        t,trace=(np.zeros(3),[]) if name=='RAW' or not can_fit else rigid_body_step(sample_meshes,[dict(K=m['K'],C=m['C']) for m in sources],train,p1,cfg['translation_bound_mm'])
        for m in corrected:m['V']=m['V']+t
        combined=merge_sources(corrected,keeps)
        combined['face_region']=np.r_[np.zeros(len(sources[0]['F']),np.int8),np.where(owner['unique'],1,np.where(owner['conflict'],2,3))[keeps[1]].astype(np.int8)]
        np.savez_compressed(out/(name+'_surface.npz'),**combined);files.append(out/(name+'_surface.npz'))
        for k,m in zip(['A','B'],corrected):
            np.savez_compressed(out/(name+'_'+k+'.npz'),**{v:m[v] for v in ['V','F','original_face_id','original_vertex_id','C','K']});files.append(out/(name+'_'+k+'.npz'))
        measurements=[]
        for i,m in enumerate(corrected):
            rr=pair[i];uv=rr['uv'];za=cast(scene(corrected[1-i]['V'],corrected[1-i]['F']),uv,m['K'],m['C'])[0];zb=cast(scene(m['V'],m['F']),uv,m['K'],m['C'])[0]
            measurements.append(dict(other_z=za,own_z=zb))
        np.savez_compressed(out/(name+'_seam.npz'),A_other=measurements[0]['other_z'],A_own=measurements[0]['own_z'],B_other=measurements[1]['other_z'],B_own=measurements[1]['own_z']);files.append(out/(name+'_seam.npz'))
        bound=bool(np.any(abs(inc-np.array([0.,relative] if name=='STITCH_FIRST' else proposed))>1e-6)) if name!='RAW' else False
        records[name]=dict(increment_axial_mm=inc,existing_003_axial_mm=prior,cumulative_axial_mm=np.array(prior)+inc,shared_translation_mm=t,shared_translation_norm_mm=float(np.linalg.norm(t)),translation_trace=trace,budget_limited=bound,status='SEPARATE_INSUFFICIENT_STABLE_SUPPORT' if not can_fit else ('PARTIAL_BUDGET_LIMITED' if bound else 'BOUNDED_CORRECTION'),total_triangle_area_mm2=area(combined))
        assert np.all(abs(np.array(prior)+inc)<=cfg['total_axial_bound_mm']+1e-6)
        assert np.all(abs(inc)<=cfg['delta_bound_mm']+1e-6)
    np.savez_compressed(out/'DOMAINS.npz',A_fit=train[0],B_fit=train[1],A_validation=validation[0],B_validation=validation[1],A_sample_uv=pair[0]['uv'],B_sample_uv=pair[1]['uv'],A_sample_face=sources[0]['original_face_id'][sources[0]['samples']['face']],B_sample_face=sources[1]['original_face_id'][sources[1]['samples']['face']],**{'B_'+k:v for k,v in owner.items()});files.append(out/'DOMAINS.npz')
    save(out/'ESTIMATES.json',dict(routes=records,proposed_body_increment_mm=proposed,proposed_relative_B_mm=relative,fit_N=[int(x.sum()) for x in train],validation_N=[int(x.sum()) for x in validation],all_sources_same_input_level='003 once-corrected trusted native faces',shared_face_ownership='pre-increment A priority; contradictory layers kept separate, not area gain',stable_rule='observation mesh interior+normal continuity+P1 normal agreement+actual mutual first hits; no morphology or world Z rules',can_fit=can_fit));files.append(out/'ESTIMATES.json')
    delivery=folder/'delivery';delivery.mkdir(exist_ok=False);exports={}
    for filename,name in [('raw_visible.ply','RAW'),('body_first_visible.ply','BODY_FIRST'),('stitched_visible.ply','STITCH_FIRST')]:
        m=dict(np.load(out/(name+'_surface.npz')));exports[filename]=export_ply(delivery/filename,m,m['face_source']);files.append(delivery/filename)
    exports['body_P1.ply']=export_ply(delivery/'body_P1.ply',p1,np.zeros(len(p1['F']),int));files.append(delivery/'body_P1.ply')
    s=dict(np.load(out/'STITCH_FIRST_surface.npz'))
    np.savez_compressed(delivery/'SOURCE_MAPPING.npz',**{k:v for k,v in s.items() if k not in ['V','F']});files.append(delivery/'SOURCE_MAPPING.npz')
    save(delivery/'SURFACE.json',dict(case=case,units='mm',coordinate_frame=read(folder/'SOURCE.json')['coordinate_frame'],source_ids=selection['source_ids'],colors_rgba=COLORS[:2],face_regions={'0':'reference_A','1':'unique_B_observed','2':'contradictory_B_separate','3':'mixed_boundary_B'},mapping='SOURCE_MAPPING.npz: original native face/vertex IDs; numbering follows stitched_visible.ply; same F order in raw/body_first/stitched',source_receipts={k:read(folder/(k+'_SOURCE.json')) for k in ['A','B']},transforms=records,open_surface=True,hidden_surface_completion=False,exports=exports,status=records['STITCH_FIRST']['status']));files.append(delivery/'SURFACE.json')
    print(case['id'],'fit',[int(t.sum()) for t in train],'baseline',baseline,'stitch',stitched,'t',records['STITCH_FIRST']['shared_translation_norm_mm'],flush=True)
    return files

def main(run):
    run=run.resolve();cfg=read(run/'CONFIG.json');frozen=read(run/'INPUT_FREEZE.json')
    assert all(sha(run/p)==h for p,h in frozen['files'].items()),'INPUT_CHANGED'
    seen,blocked=install_guard(run);files=[];statuses=[]
    for case in cfg['cases']:
        try:
            paths=process(case,run,cfg);files.extend(paths);statuses.append(dict(case=case['id'],status='PREDICTED'))
        except Exception as exc:
            p=run/case['id']/'PREDICTION_ERROR.json';save(p,dict(status='FAILED',error=repr(exc),trace=traceback.format_exc()));files.append(p);statuses.append(dict(case=case['id'],status='FAILED',error=repr(exc)));print(case['id'],'PREDICTION_FAILED',repr(exc),flush=True)
    save(run/'PREDICTION_STATUS.json',statuses);files.append(run/'PREDICTION_STATUS.json')
    save(run/'PREDICTION_IO.json',dict(blocked_HOLDOUT_paths_N=len(blocked),decoded_HOLDOUT=0,GT_read=False,accesses=sorted(set(seen))));files.append(run/'PREDICTION_IO.json')
    save(run/'PREDICTION_FREEZE.json',dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files={str(p.relative_to(run)):sha(p) for p in files},code={p.name:sha(p) for p in (TASK/'code').glob('*.py')},status='FROZEN_BEFORE_REAL_HOLDOUT_EVALUATION'))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);main(p.parse_args().run)
