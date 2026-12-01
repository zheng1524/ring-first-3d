"""Frozen predictions only: common HERO denominator, true images, independent rigid GT."""
from common021 import *
from fit019 import load_fit,projection_metrics
from evaluate019 import held_views,material_metrics,T8,T15
from arcs021 import real_arcs,at
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree
import argparse,cv2

rn=dict(np=np,trimesh=trimesh,cKDTree=cKDTree,signed_distance=signed_distance,export=export,save=save)
definitions('experiments/TASK-020-HEAD-CONTACT-ABLATION/code/evaluate020.py',['released'],rn)
an=dict(np=np)
AUDIT=T20/'evidence/GT_pose_audit/audit.py'
definitions(str(AUDIT),['geom','plane_patch'],an)

def verify(run):
 r=check_freeze(run,'PREDICTION_FREEZE.json');assert not r['GT_read'] and not r['HOLDOUT_decoded']
 for p,h in r['code'].items():assert sha(ROOT/p)==h,('PREDICTOR_CHANGED',p)
 return r

def edge_metrics(m,views,selection):
 rows=[];allerrors={g:[] for g in ['FIT_SELECTED','FIT_REST','FIT','HOLDOUT']}
 selected={r['frame'] for r in selection['rows'] if r['selected']}
 for v in views:
  f=v['frame'];a,counts=real_arcs(f,v['labels']);r=ray_map(m['V'],m['F_solid'],np.array(f['K']),np.array(f['C']),v['labels'].shape);vis=r['valid']&(r['z']<v['ring']['z']-.01)
  # At observed head-edge pixels, negative signed distance means predicted overextension.
  sd=distance_transform_edt(~vis)-distance_transform_edt(vis);d=at(sd,a['uv'],np.nan) if len(a['uv'])>=24 else np.empty(0);key=f['case']+'/'+f['id'];group='HOLDOUT' if f['role']=='HOLDOUT' else ('FIT_SELECTED' if key in selected else 'FIT_REST')
  allerrors[group].append(d)
  if f['role']=='FIT':allerrors['FIT'].append(d)
  rows.append(dict(frame=key,role=f['role'],group=group,**counts,**edge_summary(d)))
 return dict(frames=rows,groups={g:edge_summary(np.concatenate(v) if v else np.empty(0)) for g,v in allerrors.items()},definition='one-sided signed 2D distance at actual observed head-arc proxy; same >=24 real points/frame gate; overshoot=max(-SD,0), undershoot=max(SD,0); eligible pixels weighted equally; Ring occultation same as projection; not full silhouette Chamfer or semantic head annotation')

def edge_summary(d):
 d=d[np.isfinite(d)];over=np.maximum(0,-d);under=np.maximum(0,d)
 return dict(arc_pixels_N=len(d),overshoot_mean_px=float(over.mean()) if len(d) else float('nan'),overshoot_P95_px=float(np.percentile(over,95)) if len(d) else float('nan'),undershoot_mean_px=float(under.mean()) if len(d) else float('nan'),undershoot_P95_px=float(np.percentile(under,95)) if len(d) else float('nan'),absolute_mean_px=float(abs(d).mean()) if len(d) else float('nan'),status='EVALUABLE' if len(d) else 'NOT_EVALUABLE_NO_OBSERVED_ARC')

def held_arcs(folder,held):
 # Held curves were deliberately absent from predictor manifests. Resolve only after freeze.
 verify(folder.parent);frames=read(folder/'FRAMES.json');root=Path(next(f['curves'] for f in frames if f.get('curves'))).parents[2];receipts=[]
 for v in held:
  f=dict(v['frame']);path=root/f['case']/f['id']/'FRAME.json';d=read(path)
  assert d['case']==f['case'] and d['frame_id']==f['id'] and d['role']=='HOLDOUT'
  for key in ['RGB','Mask']:assert d[key+'_sha256']==f[key+'_sha256']==sha(f[key])
  curves=d['arrays'];assert sha(curves['path'])==curves['sha256'];f.update(curves=curves['path'],curves_sha256=curves['sha256']);v['frame']=f;receipts.append(dict(frame=f['case']+'/'+f['id'],receipt_path=str(path),receipt_sha256=sha(path),arrays=curves,DXY_commit=d['DXY_commit'],selected_record_id=d['selected_record_id']))
 save(folder/'evaluation/HOLDOUT_DXY_RECEIPTS.json',dict(UTC=now(),prediction_freeze_sha256=sha(folder.parent/'PREDICTION_FREEZE.json'),records=receipts));return held

def gt_case(folder,case,models,cfg):
 verify(folder.parent);entry=read(T15/'postfreeze'/str(case['index'])/'GT_SHAPE.json')['GT_identity'];assert entry['status'].startswith('VERIFIED');assert sha(entry['mesh_path'])==entry['sha256'];assert sha(entry['original_blend']['path'])==entry['original_blend']['sha256'];assert float(entry['unit_factor_to_mm'])==1
 sys.path.insert(0,str(T8/'code'));import gt008
 evaluate_shape,shape_metrics,load_gt=gt008._runtime();gt=load_gt(entry);states={};out=folder/'evaluation';plane=np.array(read(folder/'heads/BASE.json')['plane'])
 for key,m in models.items():
  path=out/('GT_'+key+'.json')
  if path.exists():s=read(path)
  else:
   print(case['id'],'GT independent',key,flush=True);s=evaluate_shape(m,gt,volume_comparable=False,samples=cfg['GT_samples'],iterations=cfg['GT_iterations'],seed=5005);save(path,s)
  T=np.array(s['T']);assert abs(np.linalg.det(T[:3,:3])-1)<1e-8;cap=m['inferred_base_faces'];cs=dict(status='NO_INFERRED_CAP',area_mm2=0.)
  if cap.any():
   F=m['F_solid'][cap];P,_,_=sample_mesh(m['V'],F,2000,1902);X=P@T[:3,:3].T+T[:3,3];d=scene(gt['V'],gt['F']).compute_distance(o3d.core.Tensor(X.astype(np.float32)),nthreads=2).numpy();cs=dict(status='INFERRED_CAP_SEPARATE_NOT_MAIN_SHAPE',area_mm2=float(trimesh.Trimesh(m['V'],F,process=False).area),to_GT_mean_mm=float(d.mean()),to_GT_P95_mm=float(np.percentile(d,95)),GT_cap_labels='UNVERIFIED')
  states[key]=dict(independent_best=s,inferred_cap=cs)
 baseline=states['AB_BASE']['independent_best'];scoreT=np.array(baseline['T']);displayT=scoreT.copy();patch=an['plane_patch'](gt['V'],gt['F']) if not case['id'].startswith('Ip') else None;side=dict(status='IP_NO_BASE_ANCHOR',score_pose_flipped=False)
 if not case['id'].startswith('Ip'):
  if patch is None:side=dict(status='NO_RELIABLE_GT_PLANE',score_pose_flipped=None)
  else:
   normal,center,mask,area=patch;dot=lambda T:float((np.linalg.inv(T)[:3,:3]@normal)@plane[:3]);before=dot(scoreT);good=[r for r in baseline['alignment']['candidates'] if dot(np.array(r['T']))>0]
   if before<0 and good:displayT=np.array(min(good,key=lambda r:r['symmetric_MSE_mm2'])['T'])
   side=dict(status='SAME_SIDE_CANDIDATE' if dot(displayT)>0 else 'NO_SAME_SIDE_CANDIDATE',score_pose_flipped=before<0,score_normal_dot=before,display_normal_dot=dot(displayT),GT_planar_area_mm2=area,display_rule='choose best same-side candidate from unchanged baseline ICP starts; no normal snapping or root/lowest-point translation')
 inv=np.linalg.inv(displayT);aligned=dict(V=gt['V']@inv[:3,:3].T+inv[:3,3],F=gt['F']);np.savez_compressed(out/'GT_DISPLAY.npz',**aligned);export(folder/'delivery/GT_display.ply',aligned,np.tile([151,112,187,255],(len(gt['F']),1)))
 scoreinv=np.linalg.inv(scoreT);np.savez_compressed(out/'GT_BASE_SCORE_POSE.npz',V=gt['V']@scoreinv[:3,:3].T+scoreinv[:3,3],F=gt['F'])
 candidates=baseline['alignment']['candidates'];best=min(r['symmetric_MSE_mm2'] for r in candidates);near=[np.array(r['T'])[:3,:3] for r in candidates if r['symmetric_MSE_mm2']<=1.05*best+1e-8];spread=max([float(Rotation.from_matrix(a@b.T).magnitude()*180/np.pi) for a in near for b in near],default=0)
 receipt=dict(GT_identity=entry,scale=1.,mirror=False,nonrigid=False,full_GT_domain=True,inferred_prediction_cap_excluded=True,states=states,display_pred_to_GT=displayT,baseline_independent_pred_to_GT=scoreT,side=side,nearoptimal_rotation_spread_deg=spread,orientation_status='UNDETERMINED_MULTIPLE_POSES' if spread>30 else 'RIGID_SHAPE_POSE_ONLY_DEPLOYMENT_UNKNOWN',rule='independent best full-GT shape alignment for main score; baseline fixes one common display pose; no GT in real-camera projection',GT_runtime_sha256=sha(gt008.__file__));save(out/'GT.json',receipt);return receipt

def main(run):
 verify(run);cfg=read(run/'CONFIG021.json');rows=[];perframe=[];sources=[]
 for case in CASES:
  f=run/case['id'];out=f/'evaluation';out.mkdir(exist_ok=True);cells=read(f/'heads/CELLS.json');models={k:dict(np.load(f/'heads'/k/'HEAD.npz')) for k in dict.fromkeys(cells.values())};surface=dict(np.load(f/'AB_SURFACE.npz'));features=dict(np.load(f/'heads/AB_FEATURES.npz'));base=read(f/'heads/BASE.json');plane=np.array(base['plane']);sel=read(f/'arcs/SELECTION.json');fit=load_fit(f,cfg)['views'];held=held_arcs(f,held_views(f));views=fit+held
  update=models[cells['AB_2D']];release=rn['released'](surface,features,models['AB_BASE'],update,cfg,f)
  projections={};edges={};materials={}
  for key,m in models.items():
   projections[key]={g:projection_metrics(m,vs) if vs else None for g,vs in [('FIT',fit),('FIT_SELECTED',[fit[i] for i in sel['selected_indices']]),('FIT_REST',[v for i,v in enumerate(fit) if i not in sel['selected_indices']]),('HOLDOUT',held)]};edges[key]=edge_metrics(m,views,sel);materials[key]=material_metrics(surface,m,features,cfg,plane)
  save(out/'PROJECTION.json',projections);save(out/'EDGES.json',edges);save(out/'MATERIAL.json',materials);g=gt_case(f,case,models,cfg)
  for cell,key in cells.items():
   m=models[key];rec=read(f/'heads'/key/'FIT.json');c,Q,a=decode(np.array(rec['p']),np.array(rec['Q0']));s=g['states'][key]['independent_best']['independent'];cap=g['states'][key]['inferred_cap'];material=materials[key]
   row=dict(case=case['id'],cell=cell,actual_result=key,alias=cell!=key,source_N=2,cell_status='NOT_EVALUABLE_NO_2D_ARCS_BASELINE_RETAINED' if cell.endswith('2D') and not sel['selected_indices'] else ('ONLY_TWO_SOURCES_ALIAS' if cell.startswith('MULTI') else 'EVALUATED'),axes_full_mm=2*a,long_short_ratio=float(a.max()/a.min()),volume_mm3=material['volume_mm3'],gap_mm=float(max(0,np.min(m['V']@plane[:3]+plane[3]))),AB_head_area_mm2=release['head_proxy_area_mm2'],AB_head_inclusion=release['old_head_proxy_coverage'] if key=='AB_BASE' else release['new_head_proxy_coverage'],AB_total_area_mm2=material['total_input_area_mm2'],AB_all_inclusion=material['covered_fraction'],expanded_all_area_mm2=material['total_input_area_mm2'],expanded_all_inclusion=material['covered_fraction'],CD_unique_head_mm2=0.,CD_unique_external_mm2=0.,GT_symmetric_mean_mm=s['symmetric_mean_mm'],GT_symmetric_P95_mm=s['symmetric_p95_mm'],GT_coverage_05mm=s['thresholds']['0.5']['GT_coverage'],GT_precision_05mm=s['thresholds']['0.5']['prediction_precision'],inferred_cap_area_mm2=cap['area_mm2'],GT_orientation_status=g['orientation_status'])
   for direction in ['pred_to_GT','GT_to_pred']:
    for metric in ['mean_mm','p95_mm']:row['GT_'+direction+'_'+metric]=s[direction][metric]
   for group,p in projections[key].items():
    row[group+'_frames_N']=len(p['frames']) if p else 0
    for metric in ['foreground_coverage','background_per_foreground','covered_foreground_N','foreground_N','background_outside_N']:row[group+'_'+metric]=p['total'][metric] if p else float('nan')
    if p:perframe.extend([dict(case=case['id'],cell=cell,group=group,**v) for v in p['frames']])
   for group,e in edges[key]['groups'].items():
    for metric,value in e.items():row[group+'_edge_'+metric]=value
   rows.append(row)
  selected=read(f/'registration/SELECTED.json');attempts=read(f/'registration/ATTEMPTS.json');loaded=[r for r in read(f/'SOURCES.json') if r['status']=='ELIGIBLE_LOADED'];byid={r['source_id']:r for r in attempts};badgeo={'NO_RELIABLE_STABLE_CONNECTION','INCONSISTENT_REFERENCE_OFFSETS_IN_CANDIDATE_RAYS','POSTCORRECTION_FIRST_HIT_MISMATCH'}
  geometric=sum(not (set(r['reasons'])&badgeo) for r in attempts)
  for src in loaded:
   attempt=byid.get(src['source_id']);sources.append(dict(case=case['id'],source_id=src['source_id'],label=src['label'] if src['label'] in ['A','B'] else 'REJECTED_C_CANDIDATE',target=src['target_raw'],video=src['video'],parents=src['parents'],native_trusted_area_mm2=src['trusted_area_mm2'],original_face_N=src['trusted_faces_N'],increment_mm=attempt['increment_mm'] if attempt else src['increment_mm'],cumulative_mm=attempt['cumulative_mm'] if attempt else src['old_bias_mm']+src['increment_mm'],marginal_area_mm2=attempt['unique_area_mm2'] if attempt else None,conflict_area_mm2=attempt['conflict_area_mm2'] if attempt else None,adopted=attempt is None,reasons=attempt['reasons'] if attempt else ['FROZEN_AB'],geometric_registration_pass=not bool(set(attempt['reasons'])&badgeo) if attempt else True,selected_2D_frames=[r['frame'] for r in sel['rows'] if r['selected']],selected_max_angle_deg=sel['selected_max_angle_deg']))
  accounting=dict(candidate_geometric_pass_N=geometric,candidate_adopted_N=0,total_geometric_registered_including_frozen_AB_N=2+geometric,actual_selected_N=2,definition='Geometric pass excludes area/conflict adoption gates. Prior REGISTRATION_STATUS.registration_success_N counts full adoption gates, not geometry alone.');save(out/'REGISTRATION_ACCOUNTING.json',accounting)
  table(run/'RESULTS.csv',rows);save(run/'RESULTS.json',rows);table(run/'SOURCE_TABLE.csv',sources);table(run/'PER_FRAME.csv',perframe);print(case['id'],'EVALUATED',flush=True)
 verify(run);save(run/'EVALUATION_COMPLETE.json',dict(UTC=now(),cells_N=len(rows),entities_N=6,FIT_N=80,HOLDOUT_N=20,prediction_freeze_sha256=sha(run/'PREDICTION_FREEZE.json')))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,default=TASK21/'run');main(p.parse_args().run)
