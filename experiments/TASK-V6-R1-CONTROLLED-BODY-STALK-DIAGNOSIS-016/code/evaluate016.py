"""Post-freeze evaluation. Private geometry and held observations are evaluation only."""
from context016 import *
from ring_first_3d.synthetic.raster import ray_map
from scipy.spatial import cKDTree
import cv2

NAMES=['BODY_IP88_PLUS','BODY_IP88_MINUS','STALK_IP88_A','STALK_IP88_B','VIRTUAL_IP12']

def freeze_predictions():
    files={}
    for name in NAMES:
        root=T/'controls'/name
        frozen=read(root/'BLIND_FREEZE.json')
        for rel,digest in frozen['files'].items():
            p=root/rel;assert sha(p)==digest
            files[str(p.relative_to(T))]=digest
        if name.startswith('BODY_'):
            a=read(root/'body_region_ablation/PREDICTION_FREEZE.json')
            for rel,digest in a['files'].items():
                p=root/'body_region_ablation'/rel;assert sha(p)==digest
                files[str(p.relative_to(T))]=digest
    out=T/'evidence/PREDICTION_FREEZE.json'
    if out.exists():assert read(out)['files']==files
    else:save(out,dict(status='ALL_BLIND_AND_FIT_PROPOSALS_FROZEN_BEFORE_POST_EVALUATION',files=files,heldout_used_for_prediction=False,GT_used_for_prediction=False,code={p.name:sha(p) for p in sorted((T/'code').glob('*.py'))}))
    return files

def evaluate():
    freeze_predictions();frames=[];geometries=[];regions=[];traces=[];summaries=[]
    for name in NAMES:
        root=T/'controls'/name;manifest=read(root/'public/SCENE.json');design=read(root/'private/DESIGN.json')
        p1=dict(np.load(root/'public/P1.npz'));target=dict(np.load(root/'private/TARGET.npz'));cad=dict(np.load(root/'public/RING.npz'))
        result=read(root/'blind/015/RESULT.json');meshes={'P1':p1,'BLIND_P2':dict(np.load(root/'blind/015/P2.npz'))}
        bodyrows=[r for r in result['shortlisted'] if r['arm']=='BODY014' and r['status']=='ACCEPTED']
        meshes['BODY_ONLY_NATIVE']=dict(np.load(min(bodyrows,key=lambda r:r['local']['after_px'])['candidate_path'])) if bodyrows else p1
        # Body-only refers to actually native-tested body proposals; not exhaustive new search.
        if (root/'oracle/ON/P2.npz').exists():meshes['ORACLE_GATE_ON']=dict(np.load(root/'oracle/ON/P2.npz'))
        if (root/'oracle/OFF/P2.npz').exists():meshes['ORACLE_GATE_OFF']=dict(np.load(root/'oracle/OFF/P2.npz'))
        meshes['KNOWN_TARGET_DIAGNOSTIC']=target
        isbody=name.startswith('BODY_');isstalk=name.startswith('STALK_')
        moved=np.linalg.norm(target['V']-p1['V'],axis=1)>1e-9 if isbody else None
        if isbody:
            displacement=target['V']-p1['V'];normal=displacement/np.maximum(np.linalg.norm(displacement,axis=1)[:,None],1e-12)
            for variant,mesh in meshes.items():
                if mesh['V'].shape!=p1['V'].shape:continue
                delta=mesh['V']-p1['V'];error=np.linalg.norm(mesh['V']-target['V'],axis=1)
                geometries.append(dict(case=name,variant=variant,target_vertices_N=int(moved.sum()),non_target_vertices_N=int((~moved).sum()),target_MAE_mm=float(error[moved].mean()),target_max_error_mm=float(error[moved].max()),non_target_MAE_mm=float(error[~moved].mean()),target_peak_displacement_mm=float(np.linalg.norm(delta[moved],axis=1).max()),target_direction_dot_mean_mm=float(np.sum(delta[moved]*normal[moved],axis=1).mean()),target_expected_peak_mm=float(np.linalg.norm(displacement,axis=1).max())))
            for phase,regfile in [('baseline','blind/seed014/REGIONS.json'),('depth_region_priority','body_region_ablation/REGIONS.json')]:
                rr=read(root/regfile)
                for r in rr['regions']:
                    ids=np.asarray(r['region_vertex_ids']);regions.append(dict(case=name,phase=phase,seed_vertex=r['vertex'],target_center_vertex=design['center_vertex'],seed_to_center_euclidean_mm=float(np.linalg.norm(p1['V'][r['vertex']]-p1['V'][design['center_vertex']])),region_N=len(ids),target_overlap_N=int(moved[ids].sum()),target_N=int(moved.sum()),depth_median_mm=r['depth_axial_median_mm'],quality=r['quality']))
                if phase=='baseline':
                    rows=rr['audit']['depth_rows'];best=max(rows,key=lambda r:abs(r['delta_axial_mm']))
                    traces.append(dict(case=name,source_id=best['source_id'],native_pixel_id=best['native_pixel_id'],observed_world_mm=best['world'],P1_hit_face=best['face'],face_vertices=p1['F'][best['face']],assigned_vertex=best['vertex'],assignment_rule='F[hit_face][0], not closest barycentric vertex',delta_axial_mm=best['delta_axial_mm'],assigned_vertex_in_target=bool(moved[best['vertex']]),selected_region_vertices=[r['vertex'] for r in rr['regions']],assigned_vertex_in_selected_regions=any(best['vertex'] in r['region_vertex_ids'] for r in rr['regions']),blind_vertex_displacement_mm=meshes['BLIND_P2']['V'][best['vertex']]-p1['V'][best['vertex']],GT_target_vertex_displacement_mm=displacement[best['vertex']] ))
        for f in manifest['frames']:
            labels=cv2.imread(f['Mask'],0);shape=labels.shape;K,C=np.asarray(f['K']),np.asarray(f['C']);dep=np.load(f['native_depth'])['depth_mm'];gt=labels==1
            rg=ray_map(cad['V'],cad['F'],K,C,shape);tm=ray_map(target['V'],target['F'],K,C,shape)
            if isbody:face_region=np.asarray(design['target_face_mask'],bool)
            elif isstalk:
                face_region=np.zeros(len(target['F']),bool);face_region[np.asarray(design['stalk_material_face_ids'],int)]=True
            else:face_region=np.ones(len(target['F']),bool)
            fi=tm.get('face',tm.get('face_id'));assert fi is not None,tm.keys()
            local=gt&tm['valid']&face_region[np.maximum(fi,0)]
            # Fixed GT first-hit region is evaluation-only and shared by every mesh.
            maps={v:ray_map(m['V'],m['F'],K,C,shape) for v,m in meshes.items()}
            visible={v:r['valid']&(r['z']<rg['z']) for v,r in maps.items()}
            paired=gt&visible['P1']&visible['BLIND_P2']&np.isfinite(dep)
            for variant,mesh in meshes.items():
                rm=maps[variant];pred=visible[variant];common=gt&pred&np.isfinite(dep);lc=local&pred&np.isfinite(dep);pair=paired&pred;lp=pair&local
                frames.append(dict(case=name,variant=variant,frame=f['original_id'],role=f['role'],video=f['case'],GT_foreground_N=int(gt.sum()),pred_foreground_N=int(pred.sum()),intersection_N=int((gt&pred).sum()),union_N=int((gt|pred).sum()),IoU=float((gt&pred).sum()/max(1,(gt|pred).sum())),depth_common_N=int(common.sum()),depth_missing_N=int((gt&~pred).sum()),depth_abs_sum_mm=float(np.abs(dep[common]-rm['z'][common]).sum()),local_GT_visible_N=int(local.sum()),local_common_N=int(lc.sum()),local_missing_N=int((local&~pred).sum()),local_depth_abs_sum_mm=float(np.abs(dep[lc]-rm['z'][lc]).sum()),paired_fixed_N=int(paired.sum()),paired_available_N=int(pair.sum()),paired_depth_abs_sum_mm=float(np.abs(dep[pair]-rm['z'][pair]).sum()),paired_local_N=int(lp.sum()),paired_local_abs_sum_mm=float(np.abs(dep[lp]-rm['z'][lp]).sum())))
        summaries.append(dict(case=name,condition=manifest['condition'],initialization=manifest['initialization'],physical_placement=manifest['placement'],FIT_N=sum(f['role']=='FIT' for f in manifest['frames']),HOLDOUT_N=sum(f['role']=='HOLDOUT' for f in manifest['frames']),blind_status=result['status'],blind_selected=result['selected']['id'] if result['selected'] else 'P1',body_only='best accepted body among original actual native shortlist, else P1',anatomical_GT='author original whole shape, no part labels' if name=='VIRTUAL_IP12' else 'designed conditional geometry; historical anatomy NOT established',oracle_is_prediction=False))
        print('016_POST_EVALUATED',name,flush=True)
    grouped=[]
    for name in NAMES:
        for variant in sorted({r['variant'] for r in frames if r['case']==name}):
            for role in ['FIT','HOLDOUT']:
                rr=[r for r in frames if (r['case'],r['variant'],r['role'])==(name,variant,role)]
                s=lambda k:sum(r[k] for r in rr)
                grouped.append(dict(case=name,variant=variant,role=role,frames_N=len(rr),foreground_N=s('GT_foreground_N'),IoU_pooled=s('intersection_N')/max(s('union_N'),1),depth_common_N=s('depth_common_N'),depth_coverage=s('depth_common_N')/max(s('GT_foreground_N'),1),depth_MAE_mm=s('depth_abs_sum_mm')/s('depth_common_N') if s('depth_common_N') else float('nan'),local_visible_N=s('local_GT_visible_N'),local_common_N=s('local_common_N'),local_coverage=s('local_common_N')/s('local_GT_visible_N') if s('local_GT_visible_N') else float('nan'),local_depth_MAE_mm=s('local_depth_abs_sum_mm')/s('local_common_N') if s('local_common_N') else float('nan'),paired_fixed_N=s('paired_fixed_N'),paired_available_N=s('paired_available_N'),paired_MAE_mm=s('paired_depth_abs_sum_mm')/s('paired_available_N') if s('paired_available_N') else float('nan'),paired_local_N=s('paired_local_N'),paired_local_MAE_mm=s('paired_local_abs_sum_mm')/s('paired_local_N') if s('paired_local_N') else float('nan')))
    for file,rows in [('CONTROL_FRAMES.csv',frames),('CONTROL_METRICS.csv',grouped),('BODY_GEOMETRY.csv',geometries),('BODY_REGION_OVERLAP.csv',regions)]:table(T/'evaluation'/file,rows)
    save(T/'evaluation/POINT_TRACE.json',traces);save(T/'evaluation/CONTROL_SUMMARY.json',summaries)
    a=read(T/'controls/BODY_IP88_PLUS/public/SCENE.json')['frames'];b=read(T/'controls/BODY_IP88_MINUS/public/SCENE.json')['frames']
    save(T/'evaluation/SIGNED_OBSERVATION_COMPARISON.json',dict(frames_N=len(a),identical_mask_N=sum(x['Mask_sha256']==y['Mask_sha256'] for x,y in zip(a,b)),different_depth_N=sum(x['depth_sha256']!=y['depth_sha256'] for x,y in zip(a,b)),note='Full labels include Ring; same labels do not imply same depth.'))

if __name__=='__main__':evaluate()
