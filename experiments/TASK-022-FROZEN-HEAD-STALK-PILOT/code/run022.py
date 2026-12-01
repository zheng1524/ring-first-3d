"""One bounded FIT-only batch per lesion; immutable heads and original HERO."""
from common022 import *
from fit019 import load_fit,projection_metrics
from connections019 import wall_clusters,propose
from evidence022 import *
import argparse

def old_geometry_audit(out):
 rows=[]
 for case in CASES:
  f=T19/'run'/case['id']/'prediction'
  for p in sorted(f.glob('CANDIDATE_*_PROPOSAL.json')):
   r=read(p);controls=np.array(r['control_mm']);axis=np.array(r['axis']);name=p.name.replace('_PROPOSAL.json','');row=dict(case=case['id'],candidate=name,proposal_sha256=sha(p),control_axial_steps_mm=np.diff(controls@axis),root_bridge_mm=r['root_bridge_length_mm'],base_extension_mm=r['base_extension_mm'])
   for suffix in ['_TUBE.npz','_UNCUT_UNION.npz','.npz']:
    q=f/(name+suffix)
    if q.exists():
     m=dict(np.load(q));row[suffix]=dict(sha256=sha(q),geometry=mesh_checks(m),intersection=intersection_audit(m))
   rows.append(row)
 save(out/'LEGACY_GEOMETRY_AUDIT.json',rows)

def gates(proposal,geometry,native,frames,wall_area,head_area):
 reasons=[]
 if not geometry['valid']:reasons.append('GEOMETRY_FAILURE')
 if not proposal['monotonic_axial'] or proposal['max_curvature_times_radius']>=.8:reasons.append('CURVATURE_SECTION_INCOMPATIBLE')
 if proposal['root_status']=='NO_AXIS_HEAD_INTERSECTION':reasons.append('NO_GEOMETRIC_HEAD_CONNECTION')
 if proposal['root_bridge_length_mm']>max(.5,.25*proposal['observed_axial_extent_mm']):reasons.append('UNOBSERVED_ROOT_GAP')
 if native['supported_wall_area_mm2']<.3 or native['supported_fraction']<.5:reasons.append('INSUFFICIENT_NATIVE_WALL_SUPPORT')
 if not (native['depth_abs_median_mm']<=.3 and native['depth_abs_P95_mm']<=.6 and native['normal_abs_median']>=.7):reasons.append('NATIVE_DEPTH_OR_NORMAL_CONTRADICTION')
 if native['head_depth_front_area_mm2']>max(.05,.01*head_area):reasons.append('OCCLUDES_TRUSTED_HEAD_IN_FRONT')
 good=[r for r in frames if r['support_frame']];directions=np.array([r['camera_center_mm'] for r in good]);spread=0.
 if len(good)>=2:
  q=directions-np.array(proposal['head_center_mm']);q/=np.linalg.norm(q,axis=1,keepdims=True);spread=float(np.degrees(np.arccos(np.clip(q@q.T,-1,1))).max())
 if len(good)<2 or spread<7.5:reasons.append('INSUFFICIENT_COMPLEMENTARY_VISIBLE_SUPPORT')
 if sum(r['background_N'] for r in frames)> .01*sum(r['known_foreground_N'] for r in frames):reasons.append('FIT_BACKGROUND_CONTRADICTION')
 root_views=[r for r in frames if not r['is_HERO_parent'] and r['min_HERO_angle_deg']>=7.5 and r['root_visible_foreground_N']>=8 and r['root_background_N']<=max(2,.05*r['root_visible_foreground_N'])]
 if native['root_supported_area_mm2']<.05 or not root_views:reasons.append('ROOT_FRONT_BACK_UNDETERMINED')
 return dict(accepted=not reasons,reasons=reasons,support_FIT_N=len(good),support_angle_span_deg=spread,nonparent_root_support_FIT_N=len(root_views),contradiction_FIT_N=sum(r['contradiction_frame'] for r in frames))

def main(run):
 check_freeze(run,'INPUT_FREEZE.json');assert not (run/'PREDICTION_FREEZE.json').exists();cfg=read(run/'CONFIG.json');allframes=sum([read(run/c['id']/'FRAMES.json') for c in CASES],[]);checkpoint=guard(allframes,run,'PREDICTION');statuses=[]
 try:
  
  if not (run/'LEGACY_GEOMETRY_AUDIT.json').exists():old_geometry_audit(run)
  checkpoint()
  for case in CASES:
   folder=run/case['id'];dest=folder/'prediction';dest.mkdir(exist_ok=True);body=dict(np.load(folder/'HEAD.npz'));features=dict(np.load(folder/'FEATURES.npz'));surface=dict(np.load(folder/'AB_SURFACE.npz'));base=read(folder/'BASE.json');model=read(folder/'HEAD_FIT.json');views=load_fit(folder,cfg)['views'];baseline=projection_metrics(body,views);save(dest/'HEAD_FIT_PROJECTION.json',baseline)
   curv=features['curvature'];cylinder=(curv[:,0]<-.02)&(abs(curv[:,1])<.35*abs(curv[:,0]))&(features['local_noise_mm']<.12);mask=(~features['head']|cylinder)&~features['source_conflict'];groups,dist=wall_clusters(features,body,cfg,candidate_mask=mask)
   for g in groups:
    g['normal_axial_abs_mean']=float(np.mean(abs(features['normal'][g['ids']]@g['axis'])));g['status']='PROPOSABLE' if g['status']=='PROPOSABLE' and g['normal_axial_abs_mean']<=.6 else 'NOT_NARROW_CONTINUOUS_SIDEWALL';g['ranking']=g['area_mm2']*min(g['aspect'],4)
   groups.sort(key=lambda g:-g['ranking']);save(dest/'WALL_GROUPS.json',dict(groups=groups,mask_rule='nonhead proxy OR near-cylinder on full frozen HERO; no outside-head prerequisite; source normal conflicts excluded',inside_head_candidate_samples_N=int((mask&(dist<0)).sum()),cylinder_samples_N=int(cylinder.sum()),candidate_samples_N=int(mask.sum())))
   candidates=[];sources=[dict(s,native_path=str(folder/(s['label']+'_NATIVE.npz'))) for s in read(folder/'SOURCES.json')];head_area=float(features['area_weight'][features['head']].sum());trustedmask=original_wall_faces(surface,features,np.flatnonzero(features['head']&features['reliable_inward']));trusted_mesh=dict(V=surface['V'],F=surface['F'][trustedmask]);budget=0
   for j,g in enumerate(groups):
    if g['status']!='PROPOSABLE' or budget>=2:continue
    budget+=1;name='CANDIDATE_%02d'%j;cd=dest/name;cd.mkdir(exist_ok=True);wallmask=original_wall_faces(surface,features,g['ids']);wall=dict(V=surface['V'],F=surface['F'][wallmask]);wallarea=float(trimesh.Trimesh(wall['V'],wall['F'],process=False).area);export(cd/'observed_wall.ply',wall,COLORS[surface['face_source'][wallmask]]);np.savez_compressed(cd/'WALL_MAPPING.npz',mask=wallmask,original_face_id=surface['original_face_id'][wallmask],face_source=surface['face_source'][wallmask],original_vertex_id=surface['original_vertex_id'])
    print(case['id'],name,'ONE_COARSE_ESTIMATE','wall',wallarea,'samples',len(g['ids']),flush=True)
    try:
     
     if (cd/'PROPOSAL.json').exists():tube=dict(np.load(cd/'TUBE.npz'));proposal=read(cd/'PROPOSAL.json')
     else:
      tube,proposal=propose(features,g,body,model,base,ordered_normal_sections=True);np.savez_compressed(cd/'TUBE.npz',**tube);save(cd/'PROPOSAL.json',proposal)
     kind=tube_classes(tube,wall,proposal);np.savez_compressed(cd/'TUBE_CLASSES.npz',kind=kind);palette=np.array([[91,155,136,255],[45,154,198,255],[192,134,204,255],[231,163,54,255]],np.uint8);export(cd/'tube.ply',tube,palette[kind]);geom=dict(tube=mesh_checks(tube),tube_intersection=intersection_audit(tube),valid=False);union=None;join=None
     if geom['tube_intersection']['intersections']==0 and proposal['root_status']!='NO_AXIS_HEAD_INTERSECTION' and proposal['monotonic_axial'] and proposal['max_curvature_times_radius']<.8:
      try:
       union=dict(np.load(cd/'UNCUT_UNION.npz')) if (cd/'UNCUT_UNION.npz').exists() else exact_union(body,tube,folder/'boolean'/name);np.savez_compressed(cd/'UNCUT_UNION.npz',**union);join=join_measurements(union,tube,body);save(cd/'JOIN.json',join)
       finalcandidate=clip_boolean(union['V'],union['F_solid'],np.array(base['plane'])) if base['status']=='SUPPORTED_LOCAL_BACKGROUND' else union
       geom.update(union=mesh_checks(finalcandidate),union_intersection=intersection_audit(finalcandidate));ck=geom['union'];geom['valid']=bool(ck['watertight'] and ck['winding_consistent'] and ck['components_N']==1 and ck['volume_mm3']>0 and geom['union_intersection']['intersections']==0 and len(join['intersection_edges'])>0);np.savez_compressed(cd/'COMBINED.npz',**finalcandidate);export(cd/'combined.ply',finalcandidate)
      except Exception as exc:geom['union_error']=repr(exc);save(cd/'UNION_FAILURE.json',dict(error=repr(exc),trace=traceback.format_exc()))
     save(cd/'GEOMETRY.json',geom);frames=frame_evidence(tube,body,views,kind,sources,trusted_mesh);save(cd/'FIT_VISIBILITY.json',frames);native=native_evidence(folder,tube,body,surface,features,wallmask,kind,views,cd);decision=gates(proposal,geom,native,frames,wallarea,head_area);projection=projection_metrics(finalcandidate,views) if union is not None and (cd/'COMBINED.npz').exists() else None
     if projection is not None:save(cd/'COMBINED_FIT_PROJECTION.json',projection)
     row=dict(case=case['id'],name=name,wall_area_mm2=wallarea,wall_source_area_mm2={s['label']:float(trimesh.Trimesh(surface['V'],surface['F'][wallmask&(surface['face_source']==i)],process=False).area) for i,s in enumerate(sources)},proposal=proposal,geometry=geom,native=native,decision=decision,join=join,source_independence=read(folder/'INPUT.json')['source_independence']);save(cd/'RESULT.json',row);candidates.append(row);print(case['id'],name,'ACCEPTED' if decision['accepted'] else 'CANDIDATE_ONLY',decision['reasons'],'depth',native['depth_abs_median_mm'],flush=True);checkpoint()
    except Exception as exc:
     r=dict(case=case['id'],name=name,status='FAILED_CANDIDATE',error=repr(exc),trace=traceback.format_exc(),wall_area_mm2=wallarea);save(cd/'FAILED.json',r);candidates.append(r);print(case['id'],name,'FAILED',repr(exc),flush=True);checkpoint()
   assert not any(r.get('status')=='FAILED_CANDIDATE' for r in candidates),'Unexpected adapter failure: resume cached estimate after repair, do not freeze'
   numeric=[r for r in candidates if 'decision' in r];accepted=[r for r in numeric if r['decision']['accepted']];rank=lambda r:(r['geometry']['valid'],r['native']['supported_wall_area_mm2'],-sum(x['background_N'] for x in read(dest/r['name']/'FIT_VISIBILITY.json')));best=max(accepted or numeric,key=rank) if numeric else None;adopted=best is not None and best['decision']['accepted'];formal=dict(np.load(dest/best['name']/'COMBINED.npz')) if adopted else body;np.savez_compressed(dest/'FINAL.npz',**formal);export(folder/'delivery/formal_result.ply',formal,np.tile([91,155,136,255],(len(formal['F_solid']),1)))
   if best:
    cd=dest/best['name'];shutil.copy2(cd/'tube.ply',folder/'delivery/best_candidate_tube.ply');shutil.copy2(cd/'observed_wall.ply',folder/'delivery/measured_wall.ply')
    if (cd/'combined.ply').exists():shutil.copy2(cd/'combined.ply',folder/'delivery/best_candidate_combined.ply')
   result=dict(case=case['id'],status='HEAD_PLUS_STALK' if adopted else 'HEAD_ONLY_CONNECTION_UNPROVEN',adopted=adopted,best_candidate=best['name'] if best else None,candidate_N=budget,candidates=candidates,HEAD_sha256=sha(folder/'HEAD.npz'),AB_sha256=sha(folder/'AB_SURFACE.npz'),final_sha256=sha(dest/'FINAL.npz'),FIT_N=len(views),GT_used=False);save(dest/'RESULT.json',result);statuses.append(dict(case=case['id'],status=result['status'],best_candidate=result['best_candidate'],candidate_N=budget));checkpoint();print(statuses[-1],flush=True)
  save(run/'STATUS.json',statuses);checkpoint();check_freeze(run,'INPUT_FREEZE.json');code=list((TASK22/'code').glob('*.py'))+[ROOT/'experiments/TASK-019-FROZEN-HERO-SOLID-FIT/code'/x for x in ['solid019.py','connections019.py']];freeze(run,'PREDICTION_FREEZE.json',dict(GT_read=False,HOLDOUT_decoded=False,cases_N=2,FIT_N=24,HOLDOUT_N=6,code={str(p.relative_to(ROOT)):sha(p) for p in code},stopped_after_two=True));print('TWO_PREDICTIONS_FROZEN',flush=True)
 finally:
  if not (run/'PREDICTION_FREEZE.json').exists():checkpoint()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,default=TASK22/'run');main(p.parse_args().run)
