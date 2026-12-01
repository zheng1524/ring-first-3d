"""Real-only input capture via strict015, immutable003 surfaces, FIT-only source selection."""
from geometry018 import *
import os,copy,argparse,traceback,hashlib
TASK=Path(__file__).resolve().parents[1]
T15=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-R1-POSE-015/experiments/TASK-V6-R1-POSE-AND-STALK-HYPOTHESES-015')

def bootstrap(out):
    os.environ['TASK015_OUTPUT_ROOT']=str(out/'strict015');os.environ['TASK014_OUTPUT_ROOT']=str(out/'strict014');os.environ['TASK013_OUTPUT_ROOT']=str(out/'strict013')
    sys.path[:0]=[str(T15/'qa'),str(T15/'code')]
    import strict_entry015 as strict
    boundary=strict.install()
    return strict,boundary

def capture(case,out,cfg,strict):
    import cv2
    from alignment003 import source_mesh
    folder=out/case['id'];folder.mkdir(exist_ok=False)
    item,data,fit,p0,p1,receipt,ev,anchors=strict.c.prepare(case['index'],write=False)
    expected=read(T15/'runs'/case['group']/case['configuration']/'SOURCE.json')
    assert receipt['P1_sha256']==expected['P1_sha256'] and receipt['coordinate_frame']==expected['coordinate_frame']
    ledger=read(T15/'runs'/case['group']/case['configuration']/'FRAMES.json')
    frame_by={(r['video'],r['raw_frame']):r for r in ledger['rows']}
    fit_ids={(f['case'],int(f['id'].split('_')[-1])) for f in fit['frames']}
    held={(f['case'],int(f['id'].split('_')[-1])) for f in data['frames'] if f['role']=='HOLDOUT'}
    frames=[];input_hashes={str(T15/'runs'/case['group']/case['configuration']/'SOURCE.json'):sha(T15/'runs'/case['group']/case['configuration']/'SOURCE.json')}
    for f in data['frames']:
        r=frame_by[(f['case'],int(f['id'].split('_')[-1]))]
        row={k:f[k] for k in ['case','id','index','role','K','C','RGB','Mask']}
        row.update(RGB_sha256=r['RGB_sha256'],Mask_sha256=r['Mask_sha256'],original_frame_ID=r['original_frame_ID'],DXY_frozen=bool(r.get('dxy')),DXY_algorithm=bool(r.get('R1_DXY_algorithm')),curves=r.get('curves_path'),curves_sha256=r.get('curves_sha256'))
        frames.append(row)
    save(folder/'FRAMES.json',frames);save(folder/'SOURCE.json',receipt);save(folder/'UPSTREAM_003.json',data['record'])
    np.savez_compressed(folder/'P1.npz',V=p1['V'],F=p1['F'])
    cadfiles={}
    for video,cad in data['video_cads'].items():
        fn='RING_'+video[-3:]+'.npz';np.savez_compressed(folder/fn,V=cad['V'],F=cad['F']);cadfiles[video]=fn
    save(folder/'CAD_INDEX.json',cadfiles)
    # Explicit unit/projection checks before surface alignment; original camera algebra only.
    checks=[];screen=[]
    for video in item['videos']:
        chosen=[f for f in frames if f['case']==video and f['role']=='FIT']
        screen.append(chosen[0])
    if len(screen)==1:screen.append([f for f in frames if f['role']=='FIT'][-1])
    for f in screen:
        im=cv2.imread(f['RGB']);labels=cv2.imread(f['Mask'],0);assert sha(f['RGB'])==f['RGB_sha256'] and sha(f['Mask'])==f['Mask_sha256']
        cad=data['video_cads'][f['case']];K,C=np.asarray(f['K']),np.asarray(f['C']);uv,z=project(cad['V'],K,C)
        X=unproject(uv,z,K,C);assert np.max(abs(X-cad['V']))<1e-8
        rr=ray_map(cad['V'],cad['F'],K,C,labels.shape);pred=rr['valid']&(labels!=1);known=labels==2
        checks.append(dict(frame=f['case']+'/'+f['id'],image_shape=list(im.shape),camera_det=float(np.linalg.det(C[:3,:3])),ring_world_span_mm=np.ptp(cad['V'],axis=0),min_camera_depth_mm=float(z.min()),ray_roundtrip_mm=float(np.max(abs(X-cad['V']))),visible_ring_IoU=float((pred&known).sum()/max(1,(pred|known).sum())),ring_label_N=int(known.sum()),projected_ring_N=int(pred.sum()),inherited_SCREEN=receipt['SCREEN']))
    save(folder/'RING_PROJECTION_CHECK.json',checks)
    bias={r['source_id']:r for r in data['record']['bias']}
    pool=[];catalog=[];errors=[]
    for s in fit['sources']:
        meta=s['meta'];src=meta['source'];sid=meta['source_id'];target=(meta['case'],int(meta['raw_target']));parents={(meta['case'],int(x)) for x in [meta['raw_target'],*meta['support']]}
        hold=sorted(parents&held);eligible=target in fit_ids and not hold
        row=dict(source_id=sid,case=meta['case'],target_raw=int(meta['raw_target']),reference_index=int(meta['reference']),support=meta['support'],target_current_role='FIT' if target in fit_ids else ('HOLDOUT' if target in held else 'NOT_SELECTED_FIT'),parents_HOLDOUT_intersection=hold,DXY_frozen=bool(frame_by.get(target,{}).get('dxy')),DXY_algorithm=bool(frame_by.get(target,{}).get('R1_DXY_algorithm')),eligible=eligible,status='CANDIDATE' if eligible else ('PARENT_HOLDOUT' if hold else 'TARGET_NOT_CURRENT_FIT'))
        if eligible:
            try:
                for path,h in [(src['raw_mesh'],src['raw_mesh_sha256']),(src['selection'],src['selection_sha256']),(src['native_depth'],src['native_sha256'])]:
                    assert sha(path)==h,('SOURCE_HASH_MISMATCH',path);input_hashes[path]=h
                old=float(bias[sid]['b_mm']);m0=source_mesh(s,old)
                m=compact(m0['V'],m0['F'],m0['ids'])
                m.update(C=s['C'],K=s['K'],source_id=sid,old_bias_mm=old,meta=meta,bias=bias[sid])
                native=np.load(src['native_depth']);C_expected=np.asarray(src['T_local_to_common'])@native['c2w'][src['reference']]
                np.testing.assert_allclose(m['C'],C_expected,atol=1e-6)
                uv,z=project(m['V'],m['K'],m['C']);assert z.min()>0
                m['stable']=stable_faces(m,p1,cfg);m['scene']=scene(m['V'],m['F']);m['samples']=samples(m,cfg['sample_faces'])
                m['parents']=parents;m['uv']=uv;m['native_size']=[352,640]
                row.update(trusted_faces_N=len(m['F']),trusted_area_mm2=area(m),stable_faces_N=int(m['stable'].sum()),old_bias_mm=old,coordinate_frame=receipt['coordinate_frame'],camera_chain='s.C == approved_M @ native.c2w[reference]',mesh_transform_applied_once=True)
                m['catalog_index']=len(catalog);pool.append(m)
            except Exception as exc:row.update(status='ASSET_OR_GEOMETRY_ERROR',error=repr(exc));errors.append(traceback.format_exc())
        catalog.append(row)
    save(folder/'AVAILABLE_SOURCES.json',catalog)
    if len(pool)<2:
        save(folder/'STATUS.json',dict(status='INSUFFICIENT_ELIGIBLE_REAL_SOURCES',available=len(catalog),eligible=len(pool),errors=errors));return
    order=sorted(range(len(pool)),key=lambda i:(-area(pool[i]),pool[i]['source_id']))
    candidates=[];selected=None
    for ai in order:
        a=pool[ai]
        for bi in order:
            if ai==bi:continue
            b=pool[bi];angle=float(np.degrees(np.arccos(np.clip(a['C'][:3,2]@b['C'][:3,2],-1,1))))
            if angle<cfg['min_direction_deg']:continue
            pair=pair_support(a,b,a['samples'],b['samples'],cfg)
            n=int(pair['stable'].sum());unique=float(b['samples']['weight'][pair['unique']].sum())
            candidates.append(dict(A=ai,B=bi,A_id=a['source_id'],B_id=b['source_id'],angle_deg=angle,stable_sample_N=n,unique_area_est_mm2=unique,overlap_area_est_mm2=float(b['samples']['weight'][pair['overlap']].sum()),conflict_area_est_mm2=float(b['samples']['weight'][pair['conflict']].sum()),shared_parents_N=len(a['parents']&b['parents']),eligible_pair=n>=2*cfg['min_fit_samples']))
        options=[r for r in candidates if r['A']==ai and r['eligible_pair']]
        if options:selected=max(options,key=lambda r:(r['unique_area_est_mm2'],r['stable_sample_N'],-r['shared_parents_N'],r['B_id']));break
    status='PAIR_SELECTED' if selected else 'SEPARATE_NO_RELIABLE_OVERLAP'
    if selected is None:
        ai,bi=order[:2];selected=dict(A=ai,B=bi,A_id=pool[ai]['source_id'],B_id=pool[bi]['source_id'],stable_sample_N=0,unique_area_est_mm2=None)
    chosen=[pool[selected[k]] for k in ['A','B']]
    for label,m in zip(['A','B'],chosen):
        np.savez_compressed(folder/(label+'.npz'),**{k:m[k] for k in ['V','F','original_vertex_id','original_face_id','stable','uv','C','K']})
        save(folder/(label+'_SOURCE.json'),dict(meta=m['meta'],existing_003_bias=m['bias'],old_bias_mm=m['old_bias_mm'],units='mm',coordinate_frame=receipt['coordinate_frame'],native_pixel_center='integer; K is HERO native 352x640, frame K is 360x640; do not interchange',parents=sorted(m['parents']),parent_holdout_intersection=sorted(m['parents']&held)))
        catalog[m['catalog_index']]['status']='SELECTED_'+label
    for r in catalog:
        if r['status']=='CANDIDATE':r['status']='NOT_SELECTED_AREA_OVERLAP_ORDER'
    save(folder/'AVAILABLE_SOURCES.json',catalog);table(folder/'PAIR_CANDIDATES.csv',candidates)
    # Related source count: connected components through shared original frames.
    parent_sets=[m['parents'] for m in chosen];components=1 if parent_sets[0]&parent_sets[1] else 2
    save(folder/'SELECTION.json',dict(status=status,selected=selected,source_ids=[m['source_id'] for m in chosen],available_N=len(catalog),eligible_N=len(pool),selected_N=2,not_selected_N=len(catalog)-2,FIT_N=receipt['FIT_N'],HOLDOUT_N=receipt['HOLDOUT_N'],selected_parent_components=components,selected_parent_holdout_intersection=[],third_source='NOT_ENABLED_FIXED_TWO_SOURCE_PILOT',rule='largest credible A with eligible B, B maximizes area outside A first-hit footprint; then stable overlap and fewer shared parents; all FIT-only',errors=errors))
    input_hashes[str(Path(receipt['source_folder'])/'P1.npz')]=receipt['P1_sha256']
    save(folder/'INPUT_HASHES.json',input_hashes);save(folder/'STATUS.json',dict(status=status,available=len(catalog),eligible=len(pool)))
    print(case['id'],status,'sources',len(catalog),'eligible',len(pool),'overlap',selected['stable_sample_N'],flush=True)

def main(out):
    out=out.resolve();out.mkdir(parents=True,exist_ok=False);cfg=read(TASK/'config.json');strict,boundary=bootstrap(out)
    save(out/'STRICT_BOUNDARY.json',boundary);save(out/'CONFIG.json',cfg)
    status=[]
    for case in cfg['cases']:
        try:capture(case,out,cfg,strict);status.append(dict(case=case['id'],**read(out/case['id']/'STATUS.json')))
        except Exception as exc:
            save(out/case['id']/'STATUS.json',dict(status='CAPTURE_FAILED',error=repr(exc),trace=traceback.format_exc()));status.append(dict(case=case['id'],status='CAPTURE_FAILED',error=repr(exc)));print(case['id'],'FAILED',repr(exc),flush=True)
    save(out/'CAPTURE_STATUS.json',status)
    files={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file() and not any(x.startswith('strict') for x in p.relative_to(out).parts)}
    save(out/'INPUT_FREEZE.json',dict(files=files,code={p.name:sha(p) for p in (TASK/'code').glob('*.py')},base_commit='41d27c6fdcb1c4aa64e3d384866ecba91889e2c7',GT_read=False,HOLDOUT_observation_arrays_read=False,actual_first_step='strict015 install then real FIT RGB and HERO'))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);main(p.parse_args().out)
