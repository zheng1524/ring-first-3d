"""Single postfreeze paired holdout read; historical rigid scale-one GT scoring."""
from common022 import *
from fit019 import load_fit,projection_metrics
from evaluate019 import held_views,material_metrics,T8,T15
from evidence022 import frame_evidence
import argparse

def main(run):
 verify_prediction(run);cfg=read(run/'CONFIG.json');rows=[];frames=[]
 for case in CASES:
  f=run/case['id'];out=f/'evaluation';out.mkdir(exist_ok=True);result=read(f/'prediction/RESULT.json');best=next(r for r in result['candidates'] if r.get('name')==result['best_candidate']);cd=f/'prediction'/best['name'];body=dict(np.load(f/'HEAD.npz'));tube=dict(np.load(cd/'TUBE.npz'));models=dict(HEAD=body,CANDIDATE=dict(np.load(cd/'COMBINED.npz')),FORMAL=dict(np.load(f/'prediction/FINAL.npz')));surface=dict(np.load(f/'AB_SURFACE.npz'));features=dict(np.load(f/'FEATURES.npz'));plane=np.array(read(f/'BASE.json')['plane']);sources=[dict(s,native_path=str(f/(s['label']+'_NATIVE.npz'))) for s in read(f/'SOURCES.json')]
  held=held_views(f);fit=load_fit(f,cfg)['views'];save(out/'POSTFREEZE_ACCESS.json',dict(UTC=now(),prediction_freeze_sha256=sha(run/'PREDICTION_FREEZE.json'),HOLDOUT=[dict(frame=v['frame']['case']+'/'+v['frame']['id'],RGB_sha256=sha(v['frame']['RGB']),Mask_sha256=sha(v['frame']['Mask'])) for v in held],selection_already_frozen=True))
  projections={k:{'FIT':projection_metrics(m,fit),'HOLDOUT':projection_metrics(m,held)} for k,m in models.items()};save(out/'PROJECTION.json',projections)
  heldvis=frame_evidence(tube,body,held,np.load(cd/'TUBE_CLASSES.npz')['kind'],sources);save(out/'HOLDOUT_VISIBILITY.json',heldvis)
  for k,groups in projections.items():
   for group,p in groups.items():frames.extend([dict(case=case['id'],variant=k,group=group,**r) for r in p['frames']])
  for r in result['candidates']:
   c=f/'prediction'/r['name'];table(c/'FIT_VISIBILITY.csv',read(c/'FIT_VISIBILITY.json'))
  table(out/'HOLDOUT_VISIBILITY.csv',heldvis)
  material={k:material_metrics(surface,m,features,cfg,plane) for k,m in models.items()};save(out/'MATERIAL.json',material)
  entry=read(T15/'postfreeze'/str(case['index'])/'GT_SHAPE.json')['GT_identity'];assert entry['status'].startswith('VERIFIED') and sha(entry['mesh_path'])==entry['sha256'];assert sha(entry['original_blend']['path'])==entry['original_blend']['sha256'];assert entry['unit_factor_to_mm']==1
  sys.path.insert(0,str(T8/'code'));import gt008
  evaluate_shape,shape_metrics,load_gt=gt008._runtime();gt=load_gt(entry);previous=read(T21/'run'/case['id']/'evaluation/GT.json');T=np.array(previous['display_pred_to_GT']);assert abs(np.linalg.det(T[:3,:3])-1)<1e-8;inv=np.linalg.inv(T);aligned=dict(V=gt['V']@inv[:3,:3].T+inv[:3,3],F=gt['F']);np.savez_compressed(out/'GT_DISPLAY.npz',**aligned);export(f/'delivery/GT_display_only.ply',aligned,np.tile([151,112,187,255],(len(gt['F']),1)))
  states={}
  for k,m in models.items():
   if k=='FORMAL' and not result['adopted']:states[k]=dict(alias='HEAD');continue
   path=out/('GT_'+k+'.json')
   if path.exists():s=read(path)
   else:
    print(case['id'],'GT_SHAPE_ONLY',k,flush=True);s=evaluate_shape(m,gt,volume_comparable=False,samples=6000,iterations=60,seed=5005);save(path,s)
   common=shape_metrics(m,gt,T,samples=6000,seed=5005,volume_comparable=False);cap=m.get('inferred_base_faces',np.zeros(len(m['F_solid']),bool));cs=dict(status='NO_INFERRED_CAP',area_mm2=0.)
   if cap.any():
    P,_,_=sample_mesh(m['V'],m['F_solid'][cap],2000,1902);X=P@T[:3,:3].T+T[:3,3];d=scene(gt['V'],gt['F']).compute_distance(o3d.core.Tensor(X.astype(np.float32)),nthreads=2).numpy();cs=dict(status='INFERRED_CAP_SEPARATE_NOT_MAIN_SHAPE',area_mm2=float(trimesh.Trimesh(m['V'],m['F_solid'][cap],process=False).area),common_pose_to_GT_mean_mm=float(d.mean()),common_pose_to_GT_P95_mm=float(np.percentile(d,95)),semantic_GT_cap_labels=False)
   states[k]=dict(independent_best=s,common_display_pose=common,inferred_cap=cs)
  save(out/'GT.json',dict(GT_identity=entry,UTC=now(),scale=1.,mirror=False,nonrigid=False,samples=6000,iterations=60,seed=5005,states=states,display_pred_to_GT=T,display_pose_source=str(T21/'run'/case['id']/'evaluation/GT.json'),display_pose_source_sha256=sha(T21/'run'/case['id']/'evaluation/GT.json'),orientation_status=previous['orientation_status'],GT_source_before_freeze=False,GT_in_selection=False,GT_runtime_sha256=sha(gt008.__file__),rule='Historical fixed-scale independent best full-GT shape; one unchanged 021 baseline display pose for head, candidate and formal. Main surface excludes inferred caps. No verified stalk labels; global shape is supplementary, deployment orientation unknown.'))
  fv=read(cd/'FIT_VISIBILITY.json');pv=projections['CANDIDATE']['FIT']['total'];bh=projections['HEAD']['FIT']['total'];axes=2*np.array(best['proposal']['semiaxes_mm'])[1:];row=dict(case=case['id'],best_candidate=best['name'],adopted=result['adopted'],status=result['status'],wall_source_area_mm2=best['wall_source_area_mm2'],wall_total_area_mm2=best['wall_area_mm2'],native_visible_wall_area_mm2=best['native']['total_native_wall_area_mm2'],native_supported_wall_area_mm2=best['native']['supported_wall_area_mm2'],native_support_fraction=best['native']['supported_fraction'],exposed_length_mm=best['join']['exposed_length_from_actual_join_mm'],exposed_length_range_mm=best['join']['exposed_length_range_mm'],section_full_width_min_mm=axes.min(0),section_full_width_max_mm=axes.max(0),FIT_N=len(fit),HOLDOUT_N=len(held),FIT_any_visible_N=sum(r['visible_foreground_N']>0 for r in fv),FIT_support_N=best['decision']['support_FIT_N'],FIT_contradiction_N=best['decision']['contradiction_FIT_N'],FIT_new_foreground_px=sum(r['new_foreground_N'] for r in fv),FIT_tube_known_background_px=sum(r['background_N'] for r in fv),FIT_new_background_px=pv['background_outside_N']-bh['background_outside_N'],FIT_existing_head_occluded_px=sum(r['existing_head_occluded_N'] for r in fv),FIT_trusted_HERO_head_front_px=sum(r['trusted_HERO_head_front_N'] for r in fv),FIT_hidden_head_px=sum(r['hidden_head_N'] for r in fv),FIT_hidden_Ring_px=sum(r['hidden_ring_N'] for r in fv),FIT_unknown_px=sum(r['unknown_N'] for r in fv),native_depth_abs_median_mm=best['native']['depth_abs_median_mm'],native_depth_abs_P95_mm=best['native']['depth_abs_P95_mm'],geometry_valid=best['geometry']['valid'],geometry_intersections=best['geometry']['union_intersection']['intersections'],Open3D_raw_flags=best['geometry']['union_intersection']['open3d_nonadjacent_flags'],reasons=best['decision']['reasons'],head_volume_mm3=material['HEAD']['volume_mm3'],candidate_volume_mm3=material['CANDIDATE']['volume_mm3'],formal_volume_mm3=material['FORMAL']['volume_mm3'])
  for k in models:
   for group,p in projections[k].items():
    for metric in ['foreground_coverage','background_outside_N','foreground_N','covered_foreground_N']:row[k+'_'+group+'_'+metric]=p['total'][metric]
   state=states['HEAD'] if k=='FORMAL' and not result['adopted'] else states[k]
   for domain in ['independent_best','common_display_pose']:
    metric=state[domain]['independent'] if domain=='independent_best' else state[domain]
    row[k+'_GT_'+domain+'_symmetric_mean_mm']=metric['symmetric_mean_mm'];row[k+'_GT_'+domain+'_symmetric_P95_mm']=metric['symmetric_p95_mm']
  rows.append(row);table(run/'SUMMARY.csv',rows);save(run/'SUMMARY.json',rows);table(run/'PER_FRAME.csv',frames);verify_prediction(run);print(case['id'],'POSTFREEZE_EVALUATED',flush=True)
 save(run/'EVALUATION_COMPLETE.json',dict(UTC=now(),cases_N=2,FIT_N=24,HOLDOUT_N=6,prediction_freeze_sha256=sha(run/'PREDICTION_FREEZE.json'),predictions_unchanged=True))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,default=TASK22/'run');main(p.parse_args().run)
