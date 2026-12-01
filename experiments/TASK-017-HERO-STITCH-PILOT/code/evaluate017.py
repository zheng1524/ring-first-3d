"""Post-freeze scoring on identical domains, known placement, no GT registration."""
from common017 import *
import argparse
import shutil
NAMES=['DISTURBED','BODY_FIRST','STITCH_FIRST']

def paired_depth(target,domain,maps):
    common=domain&np.isfinite(target)
    for d in maps.values():common &= np.isfinite(d)
    rows={}
    for key,d in maps.items():
        covered=domain&np.isfinite(d)
        rows[key]=dict(domain_N=int(domain.sum()),common_N=int(common.sum()),covered_N=int(covered.sum()),missing_N=int((domain&~np.isfinite(d)).sum()),MAE_mm=float(np.mean(abs(d[common]-target[common]))) if common.any() else float('nan'),abs_sum_mm=float(np.sum(abs(d[common]-target[common]))),status='EVALUABLE' if common.any() else 'NOT_EVALUABLE')
    return common,rows

def reference_samples(mesh,n=64):
    # Same seeded, area-weighted samples per target triangle, reused for every route.
    rng=np.random.default_rng(17);uv=rng.random((len(mesh['F']),n,2));flip=uv.sum(2)>1;uv[flip]=1-uv[flip]
    bary=np.concatenate([1-uv.sum(2,keepdims=True),uv],axis=2)
    tri=mesh['V'][mesh['F']];P=np.einsum('fsk,fkj->fsj',bary,tri).reshape(-1,3)
    a=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)/2
    return P,np.repeat(a/n,n),np.repeat(np.arange(len(tri)),n)

def surface_footprint(points,mesh,frame,tolerance):
    K,C=np.asarray(frame['K']),np.asarray(frame['C'])
    uv,z=project(points,K,C)
    hit=cast(scene(mesh['V'],mesh['F']),uv,K,C)[0]
    return np.isfinite(hit)&(np.abs(hit-z)<=tolerance)

def main(run):
    frozen=read(run/'PREDICTION_FREEZE.json')
    assert all(sha(run/p)==v for p,v in frozen['files'].items()),'PREDICTION_CHANGED'
    out=run/'evaluation';out.mkdir(exist_ok=False)
    meta=read(run/'input/MANIFEST.json');frames=meta['frames'];source=read(run/'evaluation_only/SOURCE_SCENE.json')
    pri=run/'evaluation_only';pred=run/'prediction'
    source_freeze=read(SOURCE/'OBSERVATION_FREEZE.json')
    for rel in ['private/TARGET.npz','private/DESIGN.json','public/P1.npz','public/RING.npz']:
        assert sha(SOURCE/rel)==source_freeze['files'][rel],rel
    target=dict(np.load(SOURCE/'private/TARGET.npz'));design=read(SOURCE/'private/DESIGN.json')
    shutil.copy2(SOURCE/'private/TARGET.npz',pri/'TARGET.npz');shutil.copy2(SOURCE/'private/DESIGN.json',pri/'DESIGN.json')
    ring=dict(np.load(run/'input/RING.npz'));rs=scene(ring['V'],ring['F'])
    material=np.zeros(len(target['F']),bool);material[np.array(design['stalk_material_face_ids'])]=True
    shapes={name:dict(np.load(pred/(name+'_SURFACE.npz'))) for name in NAMES}
    source_shapes={name:[dict(np.load(pred/(name+'_'+key+'.npz'))) for key in ['A','B']] for name in NAMES}
    scenes={name:scene(m['V'],m['F']) for name,m in shapes.items()}
    dom=dict(np.load(pred/'DOMAINS.npz'));est=read(pred/'ESTIMATES.json')['routes']
    known=read(pri/'PERTURBATION.json')['added_axial_mm']
    # Unfitted B overlap pixels. All route source surfaces must intersect these same rays.
    fb=frames[1];K,C=np.asarray(fb['K']),np.asarray(fb['C']);uv=source_shapes['DISTURBED'][1]['uv']
    seam={};seam_common=dom['B_validation'].copy()
    for name in NAMES:
        za,zb=[cast(scene(m['V'],m['F']),uv,K,C)[0] for m in source_shapes[name]]
        seam[name]=(za,zb);seam_common &= np.isfinite(za)&np.isfinite(zb)
    clean=[];clean_scenes=[]
    for f,key in zip(frames,['A','B']):
        d=np.load(pri/(key+'_clean.npz'))['depth_mm'];labels=np.load(run/'input'/(key+'.npz'))['labels']
        m=patch(d,labels==1,np.asarray(f['K']),np.asarray(f['C']));clean.append(m);clean_scenes.append(scene(m['V'],m['F']))
    tb=ray_map(target['V'],target['F'],K,C,(360,640));u=uv.astype(int)
    localB=material[np.maximum(tb['face'][u[:,1],u[:,0]],0)]&tb['valid'][u[:,1],u[:,0]]
    az=cast(clean_scenes[0],uv,K,C)[0];bz=project(clean[1]['V'],K,C)[1]
    uniqueB=~np.isfinite(az)|(np.abs(az-bz)>.08);local_unique=localB&uniqueB
    kept_vertex=np.zeros(len(uv),bool);kept_vertex[np.unique(clean[1]['F'][dom['B_keep_faces']])]=True
    # Surface support union uses the known target ONLY after prediction freeze.
    P,w,fid=reference_samples(target);visibility=[]
    for f,ss in zip(frames,clean_scenes):
        kp,cp=np.asarray(f['K']),np.asarray(f['C']);px,pz=project(P,kp,cp)
        z=cast(ss,px,kp,cp)[0];rz=cast(rs,px,kp,cp)[0]
        visible=np.isfinite(z)&(abs(z-pz)<.03)&(pz<rz)&(px[:,0]>=0)&(px[:,0]<640)&(px[:,1]>=0)&(px[:,1]<360)
        visibility.append(visible)
    union=visibility[0]|visibility[1];unique=visibility[1]&~visibility[0];local=unique&material[fid]
    summary=[]
    for name in NAMES:
        za,zb=seam[name];diff=abs(za[seam_common]-zb[seam_common])
        delta=source_shapes[name][1]['V']-clean[1]['V']
        # Footprint membership requires a real ray/triangle hit, not merely a
        # closest point near an edge. Version1 proximity-halo metric is archived.
        ma,mb=source_shapes[name]
        owned_b=dict(mb,F=mb['F'][dom['B_keep_faces']])
        covered_a=surface_footprint(P,ma,frames[0],.08)
        covered_b=surface_footprint(P,owned_b,frames[1],.08)
        supported=covered_a|covered_b
        double=union&covered_a&covered_b
        b=np.array(est[name]['axial_correction_mm'])
        summary.append(dict(route=name,relative_recovery_error_mm=float(abs((b[1]-b[0])-known)),overlap_fixed_validation_N=int(dom['B_validation'].sum()),overlap_common_N=int(seam_common.sum()),overlap_MAE_mm=float(diff.mean()),overlap_p95_mm=float(np.quantile(diff,.95)),local_unique_pixel_N=int(local_unique.sum()),local_retained_pixel_N=int((local_unique&kept_vertex).sum()),local_point_MAE_mm=float(np.linalg.norm(delta[local_unique],axis=1).mean()) if local_unique.any() else float('nan'),local_centroid_error_mm=float(np.linalg.norm(delta[local_unique].mean(0))) if local_unique.any() else float('nan'),observed_union_area_mm2=float(w[union].sum()),supported_union_area_mm2=float(w[union&supported].sum()),B_unique_area_mm2=float(w[unique].sum()),B_unique_retained_area_mm2=float(w[unique&supported].sum()),B_unique_stalk_area_mm2=float(w[local].sum()),B_unique_stalk_retained_area_mm2=float(w[local&supported].sum()),residual_duplicate_area_mm2=float(w[double].sum()),submitted_triangle_area_mm2=area(shapes[name])))
    save(out/'GEOMETRY.json',summary);table(out/'GEOMETRY.csv',summary)
    np.savez_compressed(out/'LOCAL_DOMAINS.npz',B_unique=uniqueB,B_local=localB,B_unique_local=local_unique,B_retained_vertex=kept_vertex,seam_common=seam_common)
    perframe=[];preview={}
    allheld=[f for f in source['frames'] if f['role']=='HOLDOUT']
    for f in allheld:
        for field,hh in [('RGB','RGB_sha256'),('Mask','Mask_sha256'),('native_depth','depth_sha256')]:
            assert sha(f[field])==f[hh],('HOLDOUT_HASH_MISMATCH',field)
        K,C=np.asarray(f['K']),np.asarray(f['C']);labels=cv2.imread(f['Mask'],0);dep=np.load(f['native_depth'])['depth_mm'];gt=labels==1
        rg=ray_map(ring['V'],ring['F'],K,C,labels.shape);tm=ray_map(target['V'],target['F'],K,C,labels.shape)
        lm=gt&tm['valid']&material[np.maximum(tm['face'],0)]
        maps={name:ray_map(m['V'],m['F'],K,C,labels.shape) for name,m in shapes.items()}
        depths={name:np.where(r['valid']&(r['z']<rg['z']),r['z'],np.inf) for name,r in maps.items()}
        common,overall=paired_depth(dep,gt,depths);local_common,lr=paired_depth(dep,lm,depths)
        for name in NAMES:
            r=overall[name];l=lr[name];visible=np.isfinite(depths[name])
            perframe.append(dict(frame=f['original_id'],route=name,role=f['role'],**r,local_domain_N=l['domain_N'],local_common_N=l['common_N'],local_covered_N=l['covered_N'],local_missing_N=l['missing_N'],local_MAE_mm=l['MAE_mm'],local_abs_sum_mm=l['abs_sum_mm'],local_status=l['status'],known_background_excess_N=int((visible&(labels==0)).sum()),ring_front_excess_N=int((visible&(labels==2)).sum())))
        # Copy only the four selected-scene holdouts, never whole videos.
        key=f['case'][-3:]+'_'+f['id']
        for field,suffix in [('RGB','.png'),('Mask','_mask.png'),('native_depth','_depth.npz')]:shutil.copy2(f[field],pri/(key+suffix))
        np.savez_compressed(out/(key+'_MAPS.npz'),target_depth=dep,labels=labels,local=lm,common=common,local_common=local_common,ring_z=rg['z'],**depths)
        preview[key]=dict(frame=f['original_id'],K=K,C=C,local_N=int(lm.sum()))
    table(out/'HOLDOUT_FRAMES.csv',perframe)
    held=[]
    for name in NAMES:
        rows=[r for r in perframe if r['route']==name];s=lambda key:sum(r[key] for r in rows)
        held.append(dict(route=name,frames_N=len(rows),domain_N=s('domain_N'),common_N=s('common_N'),covered_N=s('covered_N'),missing_N=s('missing_N'),MAE_mm=s('abs_sum_mm')/s('common_N') if s('common_N') else float('nan'),local_domain_N=s('local_domain_N'),local_common_N=s('local_common_N'),local_covered_N=s('local_covered_N'),local_missing_N=s('local_missing_N'),local_MAE_mm=s('local_abs_sum_mm')/s('local_common_N') if s('local_common_N') else float('nan'),known_background_excess_N=s('known_background_excess_N'),ring_front_excess_N=s('ring_front_excess_N')))
    table(out/'HOLDOUT_SUMMARY.csv',held);save(out/'HOLDOUT_SUMMARY.json',held);save(out/'VIEWS.json',preview)
    save(out/'EVALUATION_PROTOCOL.json',dict(GT_role='POST_FREEZE_ONLY_KNOWN_CONDITIONAL_SHAPE_NOT_ANATOMICAL_TRUTH',no_GT_registration=True,independent_shapes_N=1,physical_placements_N=1,fit_selected_N=2,heldout_frames_N=4,area_rule='64 deterministic seed17 barycentric samples per target face, exact area weights; count union once; support requires actual original-camera ray/triangle intersection within0.08mm axial; clean observed visibility within0.03mm; evaluation v2 fixes proximity halo',area_samples_N=len(P),local_material_faces_N=int(material.sum()),stable_fit_material_overlap_N=[int((material[np.maximum(ray_map(target['V'],target['F'],np.asarray(f['K']),np.asarray(f['C']),(360,640))['face'][m['uv'][:,1],m['uv'][:,0]],0)]&dom[key+'_fit']).sum()) for key,f,m in zip(['A','B'],frames,clean)],sources={str(SOURCE/'private/TARGET.npz'):sha(SOURCE/'private/TARGET.npz'),str(SOURCE/'private/DESIGN.json'):sha(SOURCE/'private/DESIGN.json')},prediction_freeze_sha256=sha(run/'PREDICTION_FREEZE.json')))
    assert all(sha(run/p)==v for p,v in frozen['files'].items())
    print(json.dumps(dict(geometry=summary,holdout=held),indent=2),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);main(p.parse_args().run)
