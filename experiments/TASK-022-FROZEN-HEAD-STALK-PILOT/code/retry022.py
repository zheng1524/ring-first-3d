"""One user-authorized residual-only retry; original attempt remains immutable."""
from common022 import *
from fit019 import load_fit,projection_metrics
from connections019 import propose
from residual022 import *
from evidence022 import tube_classes,frame_evidence,native_evidence,join_measurements
from run022 import gates
import argparse
RETRY=TASK22/'retry'

def capture(run):
 verify_prediction(TASK22/'run');assert not run.exists();run.mkdir(parents=True)
 old=read(TASK22/'run/INPUT_FREEZE.json')
 for p,h in old['files'].items():
  src=TASK22/'run'/p;assert sha(src)==h;dest=run/p;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest)
 shutil.copy2(TASK22/'run/INPUT_FREEZE.json',run/'INPUT_FREEZE.json');save(run/'RETRY_AUTHORIZATION.json',dict(UTC=now(),prior_freeze_sha256=sha(TASK22/'run/PREDICTION_FREEZE.json'),reason='User: stop giant-cylinder round; correct to unexplained HERO residual and incremental benefit, retry once',HOLDOUT_previously_read=True,GT_previously_read=True,independent_blind_test=False,PLAN_sha256=sha(RETRY/'PLAN.md')))

def main(run):
 if not run.exists():capture(run)
 check_freeze(run,'INPUT_FREEZE.json');assert not (run/'PREDICTION_FREEZE.json').exists();cfg=read(run/'CONFIG.json');allframes=sum([read(run/c['id']/'FRAMES.json') for c in CASES],[]);checkpoint=guard(allframes,run,'PREDICTION');statuses=[]
 try:
  for case in CASES:
   f=run/case['id'];dest=f/'prediction';dest.mkdir(exist_ok=True);(f/'delivery').mkdir(exist_ok=True);body=dict(np.load(f/'HEAD.npz'));surface=dict(np.load(f/'AB_SURFACE.npz'));features=dict(np.load(f/'FEATURES.npz'));model=read(f/'HEAD_FIT.json');base=read(f/'BASE.json');views=load_fit(f,cfg)['views'];save(dest/'HEAD_FIT_PROJECTION.json',projection_metrics(body,views));groups,distance,mask,seeds=residual_regions(features,body,cfg);save(dest/'WALL_GROUPS.json',dict(groups=groups,explained_samples_excluded_N=int((~mask).sum()),unexplained_N=int(mask.sum()),seed_N=int(seeds.sum()),rule='3D head-unexplained >.15 mm; >=8 strong >.30 mm seeds; excess-integral rank'))
   allmask=residual_faces(surface,features,np.flatnonzero(mask),body);np.savez_compressed(dest/'ALL_RESIDUAL.npz',mask=allmask,original_face_id=surface['original_face_id'],face_source=surface['face_source'],distance_mm=signed_distance(body,surface['V'][surface['F']].mean(1)));export(f/'delivery/partial_unexplained_HERO.ply',dict(V=surface['V'],F=surface['F'][allmask]),np.tile([45,154,198,255],(int(allmask.sum()),1)))
   sources=[dict(s,native_path=str(f/(s['label']+'_NATIVE.npz'))) for s in read(f/'SOURCES.json')];trustedmask=original_wall_faces(surface,features,np.flatnonzero(features['head']&features['reliable_inward']));trusted=dict(V=surface['V'],F=surface['F'][trustedmask]);headarea=float(features['area_weight'][features['head']].sum());candidates=[];budget=0
   for j,g in enumerate(groups):
    wallmask=residual_faces(surface,features,g['ids'],body);wall=dict(V=surface['V'],F=surface['F'][wallmask]);name='CANDIDATE_%02d'%j;cd=dest/name;cd.mkdir(exist_ok=True);export(cd/'observed_wall.ply',wall,np.tile([45,154,198,255],(len(wall['F']),1)));np.savez_compressed(cd/'WALL_MAPPING.npz',mask=wallmask,original_face_id=surface['original_face_id'][wallmask],face_source=surface['face_source'][wallmask]);save(cd/'REGION.json',g)
    if g['status']!='PROPOSABLE' or budget>=2:
     save(cd/'PARTIAL_ONLY.json',dict(reason=g['status'] if g['status']!='PROPOSABLE' else 'FIXED_BUDGET',no_fitting=True,no_forced_connection=True));continue
    budget+=1;print(case['id'],name,'ONE_RESIDUAL_COARSE_ESTIMATE','area',g['area_mm2'],'seed',g['seed_N'],flush=True)
    if (cd/'PROPOSAL.json').exists():tube=dict(np.load(cd/'TUBE.npz'));p=read(cd/'PROPOSAL.json')
    else:tube,p=propose(features,g,body,model,base,ordered_normal_sections=True);np.savez_compressed(cd/'TUBE.npz',**tube);save(cd/'PROPOSAL.json',p)
    kind=tube_classes(tube,wall,p);np.savez_compressed(cd/'TUBE_CLASSES.npz',kind=kind);palette=np.array([[91,155,136,255],[45,154,198,255],[192,134,204,255],[231,163,54,255]],np.uint8);export(cd/'tube.ply',tube,palette[kind]);narrow=float(2*np.array(p['semiaxes_mm'])[1:].max())<p['observed_axial_extent_mm'];geom=dict(tube=mesh_checks(tube),tube_intersection=intersection_audit(tube),narrow=narrow,valid=False);join=None;combined=None
    if narrow and geom['tube_intersection']['intersections']==0 and p['root_status']!='NO_AXIS_HEAD_INTERSECTION' and p['monotonic_axial'] and p['max_curvature_times_radius']<.8:
     try:
      union=dict(np.load(cd/'UNCUT_UNION.npz')) if (cd/'UNCUT_UNION.npz').exists() else exact_union(body,tube,f/'boolean'/name);np.savez_compressed(cd/'UNCUT_UNION.npz',**union);join=join_measurements(union,tube,body);save(cd/'JOIN.json',join);combined=clip_boolean(union['V'],union['F_solid'],np.array(base['plane'])) if base['status']=='SUPPORTED_LOCAL_BACKGROUND' else union;geom.update(union=mesh_checks(combined),union_intersection=intersection_audit(combined));ck=geom['union'];geom['valid']=bool(ck['watertight'] and ck['winding_consistent'] and ck['components_N']==1 and ck['volume_mm3']>0 and geom['union_intersection']['intersections']==0 and len(join['intersection_edges'])>0);np.savez_compressed(cd/'COMBINED.npz',**combined);export(cd/'combined.ply',combined)
     except Exception as exc:geom['union_error']=repr(exc);save(cd/'UNION_FAILURE.json',dict(error=repr(exc),trace=traceback.format_exc()))
    save(cd/'GEOMETRY.json',geom);vis=frame_evidence(tube,body,views,kind,sources,trusted);save(cd/'FIT_VISIBILITY.json',vis);table(cd/'FIT_VISIBILITY.csv',vis);native=native_evidence(f,tube,body,surface,features,wallmask,kind,views,cd);increment=native_increment(cd);decision=gates(p,geom,native,vis,float(trimesh.Trimesh(wall['V'],wall['F'],process=False).area),headarea)
    if not narrow:decision['reasons'].append('NOT_A_NARROW_LOCAL_TUBE')
    if increment['new_explained_area_mm2']<.3 or increment['weighted_truncated_depth_gain_mm3']<=0:decision['reasons'].append('NO_SUFFICIENT_INCREMENTAL_NATIVE_EXPLANATION')
    decision['accepted']=not decision['reasons'];projection=projection_metrics(combined,views) if combined is not None else None
    if projection is not None:save(cd/'COMBINED_FIT_PROJECTION.json',projection)
    row=dict(case=case['id'],name=name,wall_area_mm2=float(trimesh.Trimesh(wall['V'],wall['F'],process=False).area),wall_source_area_mm2={s['label']:float(trimesh.Trimesh(surface['V'],surface['F'][wallmask&(surface['face_source']==i)],process=False).area) for i,s in enumerate(sources)},proposal=p,geometry=geom,native=native,increment=increment,decision=decision,join=join,region=g,source_independence=read(f/'INPUT.json')['source_independence']);save(cd/'RESULT.json',row);candidates.append(row);checkpoint();print(case['id'],name,'new_native_area',increment['new_explained_area_mm2'],'width',2*np.array(p['semiaxes_mm'])[1:].max(),'reasons',decision['reasons'],flush=True)
   accepted=[r for r in candidates if r['decision']['accepted']];best=max(accepted or candidates,key=lambda r:(r['increment']['new_explained_area_mm2'],r['increment']['weighted_truncated_depth_gain_mm3'])) if candidates else None;adopted=bool(accepted);formal=dict(np.load(dest/best['name']/'COMBINED.npz')) if adopted else body;np.savez_compressed(dest/'FINAL.npz',**formal);export(f/'delivery/formal_result.ply',formal,np.tile([91,155,136,255],(len(formal['F_solid']),1)));export(f/'delivery/head_only.ply',body,np.tile([91,155,136,255],(len(body['F_solid']),1)));export(f/'delivery/frozen_HERO.ply',surface,COLORS[surface['face_source']])
   if best:
    for src,name in [('tube.ply','best_candidate_tube.ply'),('observed_wall.ply','measured_wall.ply'),('combined.ply','best_candidate_combined.ply')]:
     if (dest/best['name']/src).exists():shutil.copy2(dest/best['name']/src,f/'delivery'/name)
   result=dict(case=case['id'],status='HEAD_PLUS_STALK' if adopted else 'HEAD_ONLY_PARTIAL_WALL_PRESERVED',adopted=adopted,best_candidate=best['name'] if best else None,candidate_N=budget,candidates=candidates,FIT_N=len(views),GT_used=False,HOLDOUT_used=False,prior_test_exposure_disclosed=True,HEAD_sha256=sha(f/'HEAD.npz'),AB_sha256=sha(f/'AB_SURFACE.npz'));save(dest/'RESULT.json',result);statuses.append(dict(case=case['id'],status=result['status'],best_candidate=result['best_candidate'],candidate_N=budget));checkpoint()
  save(run/'STATUS.json',statuses);checkpoint();check_freeze(run,'INPUT_FREEZE.json');verify_prediction(TASK22/'run');code=[TASK22/'code'/n for n in ['common022.py','residual022.py','retry022.py','evidence022.py','run022.py']]+[ROOT/'experiments/TASK-019-FROZEN-HERO-SOLID-FIT/code'/n for n in ['solid019.py','connections019.py']];freeze(run,'PREDICTION_FREEZE.json',dict(GT_read=False,HOLDOUT_decoded=False,prior_round_GT_HOLDOUT_seen=True,independent_blind_test=False,code={str(p.relative_to(ROOT)):sha(p) for p in code},cases_N=2,FIT_N=24,HOLDOUT_N=6));print('CORRECTED_RETRY_FROZEN',flush=True)
 finally:
  if not (run/'PREDICTION_FREEZE.json').exists():checkpoint()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,default=RETRY/'run');main(p.parse_args().run)
