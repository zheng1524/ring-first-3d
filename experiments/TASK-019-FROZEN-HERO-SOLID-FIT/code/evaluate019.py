"""Post-freeze surface occupancy, true heldout projection, and original GT shape."""
from solid019 import *
from fit019 import projection_metrics
import argparse,cv2,csv,traceback
T15=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-R1-POSE-015/experiments/TASK-V6-R1-POSE-AND-STALK-HYPOTHESES-015')
T8=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-R1-FAST-011/experiments/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008')

def require_freeze(run):
 f=read(run/'PREDICTION_FREEZE.json');assert f['GT_accessed'] is False
 for p,h in f['files'].items():assert sha(run/p)==h,('PREDICTION_CHANGED',p)
 for name,h in f['code'].items():assert sha(TASK/'code'/name)==h,('PREDICTOR_CODE_CHANGED',name)
 return f

def table(path,rows):
 keys=list(dict.fromkeys(k for r in rows for k in r));p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('w') as f:
  w=csv.DictWriter(f,fieldnames=keys,lineterminator="\n");w.writeheader();w.writerows([{k:json.dumps(clean(v),ensure_ascii=False) if isinstance(v,(list,dict,np.ndarray)) else v for k,v in r.items()} for r in rows])

def material_metrics(surface,m,features,cfg,plane):
 V,F=surface['V'],surface['F'];tri=V[F];area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)/2
 bary=np.array([[2/3,1/6,1/6],[1/6,2/3,1/6],[1/6,1/6,2/3]])
 P=np.einsum('ki,fij->fkj',bary,tri).reshape(-1,3);weights=np.repeat(area/3,3);distance=signed_distance(m,P);outside=distance>cfg['contain_tolerance_mm']
 reliable=features['reliable_inward'];probe=signed_distance(m,features['probe'][reliable]);w=features['area_weight'][reliable]
 c=mesh_checks(m);height=m['V']@plane[:3]+plane[3]
 return dict(total_input_area_mm2=float(area.sum()),covered_area_mm2=float(weights[~outside].sum()),covered_fraction=float(weights[~outside].sum()/area.sum()),outside_area_mm2=float(weights[outside].sum()),outside_distance_mean_mm=float(np.average(distance[outside],weights=weights[outside])) if outside.any() else 0.,outside_distance_p95_mm=float(np.percentile(distance[outside],95)) if outside.any() else 0.,probe_distance_mm=cfg['probe_distance_mm'],probe_support_area_mm2=float(w.sum()),probe_unknown_area_mm2=float(features['area_weight'][~reliable].sum()),inward_occupancy_fraction=float(w[probe<=0].sum()/w.sum()) if w.sum() else float('nan'),contain_tolerance_mm=cfg['contain_tolerance_mm'],height_above_base_mm=float(height.max()),below_plane_max_mm=float(max(0,-height.min())),volume_mm3=c['volume_mm3'],mesh=c,quadrature='3 symmetric barycentric points per original triangle; original unmodified triangle-area denominator',probe_quadrature='fixed area-uniform sampled faces, reliable curvature/camera normal only')

def held_views(folder):
 views=[];cad_index=read(folder/'CAD_INDEX.json')
 for f in read(folder/'FRAMES.json'):
  if f['role']!='HOLDOUT':continue
  for k in ['RGB','Mask']:assert sha(f[k])==f[k+'_sha256']
  labels=cv2.imread(f['Mask'],0);cad=dict(np.load(folder/cad_index[f['case']]));ring=ray_map(cad['V'],cad['F'],np.array(f['K']),np.array(f['C']),labels.shape)
  unknown=(cv2.dilate((labels==2).astype(np.uint8),np.ones((7,7),np.uint8))>0)|(labels>2)
  views.append(dict(frame=f,labels=labels,unknown=unknown,ring=ring,cad=cad))
 return views

def gt_head_support(gt):
 # Evaluation-only, label-free central broad-shape support. Full GT stays in scoring.
 V,F=gt['V'],gt.get('F_material',gt['F']);P,_,_=sample_mesh(V,F,6000,1901);keep=np.ones(len(P),bool)
 for _ in range(2):
  Q=P[keep];center=np.median(Q,axis=0);cov=np.cov(Q.T)+np.eye(3)*1e-4;inv=np.linalg.inv(cov);d=np.einsum('ni,ij,nj->n',P-center,inv,P-center);threshold=np.percentile(d[keep],90);keep=d<=threshold
 centroids=V[F].mean(1);d=np.einsum('ni,ij,nj->n',centroids-center,inv,centroids-center);selected=d<=threshold
 if selected.sum()<20:raise ValueError('INSUFFICIENT_GT_HEAD_SUPPORT')
 mesh=trimesh.Trimesh(V,F,process=False)
 return dict(V=V,F=F[selected]),dict(method='two passes of 90% area-sampled Mahalanobis central support; no shape labels; head support proxy, not author semantic label',face_ids=np.flatnonzero(selected),material_area_fraction=float(mesh.area_faces[selected].sum()/mesh.area),center_mm=center)

def gt_scores(folder,case,cfg,body,final,review):
 require_freeze(folder.parent)
 entry=read(T15/'postfreeze'/str(case['index'])/'GT_SHAPE.json')['GT_identity']
 assert entry['status'].startswith('VERIFIED') and sha(entry['mesh_path'])==entry['sha256']
 assert sha(entry['original_blend']['path'])==entry['original_blend']['sha256']
 assert float(entry['unit_factor_to_mm'])==1.,'EXPECTED_ALREADY_MM_EXPORT'
 sys.path.insert(0,str(T8/'code'));import gt008
 evaluate_shape,shape_metrics,load_gt=gt008._runtime();gt=load_gt(entry)
 head,support=gt_head_support(gt)
 # BODY is the head-only model; use its material faces, excluding the inferred bottom.
 common=evaluate_shape(body,head,volume_comparable=False,samples=cfg['GT_samples'],iterations=cfg['GT_iterations'],seed=5005)
 T=np.asarray(common['T']);inverse=np.linalg.inv(T);np.testing.assert_allclose(T@inverse,np.eye(4),atol=1e-10)
 assert abs(np.linalg.det(T[:3,:3])-1)<1e-8
 aligned=dict(V=gt['V']@inverse[:3,:3].T+inverse[:3,3],F=gt['F'])
 export(folder/'delivery/gt_aligned.ply',aligned,np.tile([151,112,187,255],(len(gt['F']),1)))
 np.savez_compressed(folder/'evaluation/GT_ALIGNED.npz',**aligned)
 states={};independent_cache={}
 for name,m in [('BODY_ONLY',body),('FINAL',final)]+([('REJECTED_CANDIDATE',review)] if review is not None else []):
  metric=shape_metrics(m,gt,T,samples=cfg['GT_samples'],seed=5005,volume_comparable=False)
  key=hashlib.sha256(np.ascontiguousarray(m['V']).tobytes()+np.ascontiguousarray(m['F']).tobytes()).hexdigest()
  if name=='REJECTED_CANDIDATE':independent=None
  else:
   if key not in independent_cache:independent_cache[key]=evaluate_shape(m,gt,volume_comparable=False,samples=cfg['GT_samples'],iterations=cfg['GT_iterations'],seed=5005)
   independent=independent_cache[key]
  cap=m.get('inferred_base_faces',np.zeros(len(m.get('F_solid',m['F'])),bool));cap_result=dict(status='NO_INFERRED_CAP')
  if cap.any():
   P,_,_=sample_mesh(m['V'],m['F_solid'][cap],2000,1902);world=P@T[:3,:3].T+T[:3,3];sc=scene(gt['V'],gt['F']);distance=sc.compute_distance(o3d.core.Tensor(world.astype(np.float32)),nthreads=2).numpy()
   cap_result=dict(status='INFERRED_PREDICTION_BOTTOM_ONLY',area_mm2=float(trimesh.Trimesh(m['V'],m['F_solid'][cap],process=False).area),to_GT_mean_mm=float(distance.mean()),to_GT_p95_mm=float(np.percentile(distance,95)),GT_bottom_semantics='unverified; not a cap accuracy score')
  states[name]=dict(common_head=metric,independent_best=independent,inferred_bottom=cap_result,volume_error=float('nan'),voxel_IoU=float('nan'),volume_status='NOT_EVALUABLE_CAP_SEMANTICS')
 best=min(r['symmetric_MSE_mm2'] for r in common['alignment']['candidates']);near=[r for r in common['alignment']['candidates'] if r['symmetric_MSE_mm2']<=best*1.05+1e-8]
 rotations=[np.asarray(r['T'])[:3,:3] for r in near];angles=[float(np.degrees(np.arccos(np.clip((np.trace(a@b.T)-1)/2,-1,1)))) for a in rotations for b in rotations]
 receipt=dict(GT_identity=entry,GT_export_sha256=sha(entry['mesh_path']),original_blend_sha256=sha(entry['original_blend']['path']),common_pred_to_GT=T,common_GT_to_pred=inverse,common_support=support,prediction_support='same BODY_ONLY material head (inferred bottom excluded), fixed for final and every candidate',head_alignment=common['alignment'],head_support_residual=common['independent'],near_optimal_5percent_starts_N=len(near),near_optimal_rotation_spread_deg=max(angles,default=0),pose_ambiguity='Head support is geometry-only. Near-optimal rotation spread is not anatomical stalk angular certainty; deployment GT pose remains unknown.',states=states,scale=1.,mirror=False,nonrigid=False,GT_shape_domain='all supplied original GT faces; no author material/cap labels available',volume_status='NOT_EVALUABLE_CAP_SEMANTICS',runtime_kernels=dict(gt008=str(Path(gt008.__file__)),gt008_sha256=sha(gt008.__file__)))
 save(folder/'evaluation/GT.json',receipt);return receipt


def main(run):
 frozen=require_freeze(run);cfg=read(run/'CONFIG.json');rows=[]
 for case in cfg['cases']:
  folder=run/case['id'];out=folder/'evaluation';out.mkdir(exist_ok=False)
  try:
   surface=dict(np.load(folder/'FROZEN_SURFACE.npz'));body=dict(np.load(folder/'prediction/BODY.npz'));final=dict(np.load(folder/'prediction/FINAL.npz'));features=dict(np.load(folder/'prediction/FEATURES.npz'));base=read(folder/'prediction/BASE.json');result=read(folder/'prediction/RESULT.json')
   reviews=[r for r in result['candidates'] if r.get('coverage_gain') is not None];chosen=max(reviews,key=lambda r:r['coverage_gain']) if reviews else None;review=dict(np.load(folder/'prediction'/(chosen['name']+'.npz'))) if chosen else None
   metrics={name:material_metrics(surface,m,features,cfg,np.array(base['plane'])) for name,m in [('BODY_ONLY',body),('FINAL',final)]+([('REJECTED_CANDIDATE',review)] if review is not None else [])};save(out/'MATERIAL.json',metrics)
   views=held_views(folder);projections={name:projection_metrics(m,views) for name,m in [('FROZEN_OPEN',surface),('BODY_ONLY',body),('FINAL',final)]+([('REJECTED_CANDIDATE',review)] if review is not None else [])};save(out/'HELDOUT.json',projections)
   table(out/'HELDOUT_FRAMES.csv',[dict(variant=name,**r) for name,v in projections.items() for r in v['frames']]);save(out/'REVIEW_SELECTION.json',dict(candidate=chosen['name'] if chosen else None,reason='highest FIT coverage gain among generated union candidates, independent of heldout and GT'))
   print(case['id'],'POSTFREEZE geometry/heldout ready; GT alignment',flush=True);g=gt_scores(folder,case,cfg,body,final,review)
   m=metrics['FINAL'];h=projections['FINAL']['total'];scores=g['states']['FINAL']['common_head'];ind=g['states']['FINAL']['independent_best']['independent']
   row=dict(case=case['id'],status='EVALUATED',selection=result['status'],base_status=base['status'],FIT_N=sum(f['role']=='FIT' for f in read(folder/'FRAMES.json')),HOLDOUT_N=len(views),source_N=2,**{k:v for k,v in m.items() if not isinstance(v,dict)},heldout_foreground_coverage=h['foreground_coverage'],heldout_background_N=h['background_outside_N'],heldout_foreground_N=h['foreground_N'],heldout_ring_occluded_N=h['ring_occluded_N'],heldout_unknown_N=h['unknown_visible_N'],GT_pred_to_GT_mean_mm=scores['pred_to_GT']['mean_mm'],GT_pred_to_GT_P95_mm=scores['pred_to_GT']['p95_mm'],GT_to_pred_mean_mm=scores['GT_to_pred']['mean_mm'],GT_to_pred_P95_mm=scores['GT_to_pred']['p95_mm'],GT_coverage_05mm=scores['thresholds']['0.5']['GT_coverage'],prediction_precision_05mm=scores['thresholds']['0.5']['prediction_precision'],independent_best_symmetric_mean_mm=ind['symmetric_mean_mm'],GT_volume_error=float('nan'),GT_voxel_IoU=float('nan'),GT_volume_status='NOT_EVALUABLE_CAP_SEMANTICS',near_optimal_rotation_spread_deg=g['near_optimal_rotation_spread_deg'])
   rows.append(row);print(case['id'],'EVALUATED','coverage',m['covered_fraction'],'GT mean',scores['symmetric_mean_mm'],flush=True)
  except Exception as exc:
   save(out/'FAILED.json',dict(error=repr(exc),trace=traceback.format_exc()));rows.append(dict(case=case['id'],status='FAILED',error=repr(exc)));print(case['id'],'EVALUATION_FAILED',repr(exc),flush=True)
 save(run/'SUMMARY.json',rows);table(run/'SUMMARY.csv',rows);require_freeze(run)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,default=TASK/'run');main(p.parse_args().run)
