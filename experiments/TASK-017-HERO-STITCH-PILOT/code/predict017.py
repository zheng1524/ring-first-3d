"""Two paired predictors. No GT, clean B, perturbation value or heldout I/O."""
from common017 import *
import argparse
import datetime

def guarded_prediction_io(run):
    blocked=[SOURCE.resolve(),(run/'evaluation_only').resolve()]
    accesses=[]
    def hook(event,args):
        if event!='open' or not isinstance(args[0],(str,bytes,Path)):return
        path=Path(args[0]).resolve()
        if any(p==path or p in path.parents for p in blocked):
            raise ValueError('PREDICTOR_FORBIDDEN:'+str(path))
        if path.suffix in ['.npz','.json','.png']:accesses.append(str(path))
    sys.addaudithook(hook)
    return accesses

def normals(m):
    return trimesh.Trimesh(m['V'],m['F'],process=False).vertex_normals.copy()

def overlap(source,target,f,cfg):
    # Restrict actual target triangles to observation-derived stable head.
    sf=target['F'][target['stable'][target['F']].all(1)]
    ss=scene(target['V'],sf)
    K,C=np.asarray(f['K']),np.asarray(f['C'])
    z,face,bary=cast(ss,source['uv'],K,C)
    native=project(source['V'],K,C)[1]
    n=normals(source)
    tn=trimesh.Trimesh(target['V'],sf,process=False).face_normals
    good=source['stable']&np.isfinite(z)&(np.abs(native-z)<=cfg['overlap_depth_gate_mm'])
    safe=np.maximum(face,0)
    good &= np.abs((n*tn[safe]).sum(1))>=cfg['normal_dot_min']
    return good,z

def rigid_body_step(meshes,frames,fit,p1,bound):
    """Shared translation only; original Ring/cameras/P1 never move."""
    ps=scene(p1['V'],p1['F']);X=np.concatenate([m['V'][s] for m,s in zip(meshes,fit)])
    t=np.zeros(3)
    trace=[]
    for _ in range(4):
        Q,N,_=closest(ps,X+t)
        residual=np.sum((Q-X-t)*N,axis=1)
        weights=1/np.maximum(1,np.abs(residual)/.05)
        delta=np.linalg.lstsq(N*np.sqrt(weights)[:,None],residual*np.sqrt(weights),rcond=None)[0]
        trial=t+delta
        if np.linalg.norm(trial)>bound:trial*=bound/np.linalg.norm(trial)
        t=trial;trace.append(dict(t_mm=t.copy(),median_abs_residual_mm=float(np.median(abs(residual)))))
    return t,trace

def main(run):
    run=run.resolve();out=run/'prediction';out.mkdir(exist_ok=False)
    accesses=guarded_prediction_io(run)
    meta=read(run/'input/MANIFEST.json');cfg=read(run/'input/CONFIG.json');freeze=read(run/'INPUT_FREEZE.json')
    assert all(sha(run/'input'/p)==v for p,v in freeze['public_files'].items())
    p1=dict(np.load(run/'input/P1.npz'));ps=scene(p1['V'],p1['F']);frames=meta['frames']
    meshes=[]
    for f in frames:
        require_fit_role(f);d=np.load(run/'input'/f['observation']);m=patch(d['depth_mm'],d['labels']==1,np.asarray(f['K']),np.asarray(f['C']))
        m['stable']=stable_mask(m,d['depth_mm'].shape);meshes.append(m)
    common=[];other_z=[];fits=[];validations=[];body_z=[]
    for i in range(2):
        good,z=overlap(meshes[i],meshes[1-i],frames[i],cfg)
        pz=cast(ps,meshes[i]['uv'],np.asarray(frames[i]['K']),np.asarray(frames[i]['C']))[0]
        good &= np.isfinite(pz)
        train=good&split_pixels(meshes[i]['uv']);val=good&~split_pixels(meshes[i]['uv'])
        assert train.sum()>=100 and val.sum()>=100,'INSUFFICIENT_OVERLAP'
        common.append(good);other_z.append(z);fits.append(train);validations.append(val);body_z.append(pz)
    native=[project(m['V'],np.asarray(f['K']),np.asarray(f['C']))[1] for m,f in zip(meshes,frames)]
    direct=np.array([np.median((z-pz)[sel]) for z,pz,sel in zip(native,body_z,fits)])
    relative=float(np.median((native[1]-other_z[1])[fits[1]]))
    bound=cfg['axial_bound_mm'];direct=np.clip(direct,-bound,bound);relative=float(np.clip(relative,-bound,bound))
    # Common A-priority ownership from observed first intersections, no GT.
    # This shared topology prepass does NOT feed correction into the baseline.
    bm=meshes[1];af=frames[1];az=cast(scene(meshes[0]['V'],meshes[0]['F']),bm['uv'],np.asarray(af['K']),np.asarray(af['C']))[0]
    duplicate=np.isfinite(az)&(np.abs((native[1]-relative)-az)<=cfg['dedup_tolerance_mm'])
    keep=~duplicate[bm['F']].all(1)
    receipts={};outputs=[]
    for name,b in [('DISTURBED',np.zeros(2)),('BODY_FIRST',direct),('STITCH_FIRST',np.array([0.,relative]))]:
        corrected=[dict(m,V=apply_axial(m['V'],np.asarray(f['C']),float(bi))) for m,f,bi in zip(meshes,frames,b)]
        t,trace=(np.zeros(3),[]) if name=='DISTURBED' else rigid_body_step(corrected,frames,fits,p1,cfg['global_translation_bound_mm'])
        for m in corrected:m['V']=m['V']+t
        combined=merge(*corrected,keep)
        for i,key in enumerate(['A','B']):
            dest=out/(name+'_'+key+'.npz');np.savez_compressed(dest,**{k:corrected[i][k] for k in ['V','F','uv']});outputs.append(dest)
        dest=out/(name+'_SURFACE.npz');np.savez_compressed(dest,**combined);outputs.append(dest)
        receipts[name]=dict(axial_correction_mm=b,common_translation_mm=t,common_translation_norm_mm=float(np.linalg.norm(t)),translation_fit_trace=trace,retained_A_faces=len(meshes[0]['F']),retained_B_faces=int(keep.sum()),dropped_B_duplicate_faces=int((~keep).sum()),surface_area_mm2=area(combined))
    np.savez_compressed(out/'DOMAINS.npz',A_stable=meshes[0]['stable'],B_stable=meshes[1]['stable'],A_common=common[0],B_common=common[1],A_fit=fits[0],B_fit=fits[1],A_validation=validations[0],B_validation=validations[1],B_keep_faces=keep,B_duplicate_vertices=duplicate)
    outputs.append(out/'DOMAINS.npz')
    save(out/'ESTIMATES.json',dict(routes=receipts,fit_N=[int(x.sum()) for x in fits],validation_N=[int(x.sum()) for x in validations],global_method='4 robust point-to-plane translation steps, same common stable FIT head for both sources/routes; norm<=0.15 mm',ownership='A priority; remove B triangle only if all vertices seen on A within 0.08mm after observation-only relative prepass. Same retained topology for all routes; mixed boundary triangles kept; residual duplicates measured after freeze.',parameters='baseline has two axial scalars; stitch fixes A and estimates B. Both allow same ±1.5mm per-source axial bound and shared translation norm<=0.15mm. No rotations, no geometry generation.'))
    outputs.append(out/'ESTIMATES.json')
    save(out/'IO_AUDIT.json',dict(allowed_observation_files=[str(run/'input'/f['observation']) for f in frames],accesses=sorted(set(accesses)),blocked_roots=blocked if False else [str(SOURCE),str(run/'evaluation_only')],private_reads=0,holdout_reads=0))
    outputs.append(out/'IO_AUDIT.json')
    save(run/'PREDICTION_FREEZE.json',dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files={str(p.relative_to(run)):sha(p) for p in outputs},code={p.name:sha(p) for p in (TASK/'code').glob('*.py')},status='FROZEN_BEFORE_TARGET_MATERIAL_AND_HOLDOUT_EVALUATION'))
    print(json.dumps(dict(estimates={k:{n:v[n] for n in ['axial_correction_mm','common_translation_mm']} for k,v in receipts.items()},fit_N=[int(x.sum()) for x in fits]),default=lambda x:x.tolist(),indent=2),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);main(p.parse_args().run)
