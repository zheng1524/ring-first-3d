"""Extend a frozen sweep's proximal ring to a fixed head; preserve measured segment."""
from common022 import *
from evidence022 import frame_evidence,native_evidence,join_measurements,original_wall_faces
from residual022 import native_increment
from fit019 import load_fit,projection_metrics
from run022 import gates
import argparse
STAGE=TASK22/'connected_prior'

def extend_to_head(body,tube,old_kind,embed=.15):
 V=tube['V'];F=tube['F_solid'];C=tube['centerline'];r=tube['semiaxes'];samples=len(C);angles=(len(V)-2)//samples;assert samples*angles+2==len(V);ring=V[:angles];u=ring[0]-C[0];v=ring[angles//4]-C[0];tangent=np.cross(u,v);tangent/=np.linalg.norm(tangent)
 if tangent@(C[1]-C[0])<0:tangent=-tangent
 direction=-tangent;ray=np.r_[C[0],direction][None].astype(np.float32);hit=float(scene(body['V'],body['F_solid']).cast_rays(o3d.core.Tensor(ray),nthreads=2)['t_hit'].numpy()[0])
 if not np.isfinite(hit):raise ValueError('LOCAL_TANGENT_MISSES_HEAD_NO_FORCED_SIDEWAYS_MOVE')
 length=hit+embed;n=max(2,int(np.ceil(length/.3)));s=np.linspace(length,0,n+1)[:-1];newcenters=C[0]+s[:,None]*direction;newrings=ring[None]+s[:,None,None]*direction;offset=len(V);rootcap=offset+n*angles;newV=np.r_[V,newrings.reshape(-1,3),newcenters[:1]];oldcap=samples*angles;keep=~np.any(F==oldcap,axis=1);faces=[F[keep]];added=[]
 for k in range(n):
  start=offset+k*angles;end=offset+(k+1)*angles if k+1<n else 0
  for j in range(angles):
   a=start+j;b=start+(j+1)%angles;c=end+(j+1)%angles;d=end+j;added.extend([[a,b,c],[a,c,d]])
 for j in range(angles):added.append([rootcap,offset+(j+1)%angles,offset+j])
 newF=np.r_[F[keep],np.array(added,int)];kind=np.r_[old_kind[keep],np.full(len(added),3,int)];mesh=dict(V=newV,F=newF,F_solid=newF,inferred_base_faces=np.zeros(len(newF),bool),centerline=np.r_[newcenters,C],semiaxes=np.r_[np.tile(r[0],(n,1)),r]);np.testing.assert_array_equal(mesh['V'][:len(V)],V);receipt=dict(direction=direction,centerline_ray_hit_mm=hit,embed_mm=embed,extension_length_mm=length,old_vertices_preserved_N=len(V),old_nonproximalcap_faces_preserved_N=int(keep.sum()),removed_proximalcap_faces_N=int((~keep).sum()),new_connection_faces_N=len(added),new_rings_N=n,section_changed=False,old_sidewall_changed=False,connection_is_user_prior=True,root_center_mm=newcenters[0]);return mesh,kind,receipt

def main(run):
 previous=TASK22/'approved_parts/run';verify_prediction(previous)
 if not run.exists():
  run.mkdir(parents=True)
  for p,h in read(TASK22/'run/INPUT_FREEZE.json')['files'].items():
   src=TASK22/'run'/p;assert sha(src)==h;dst=run/p;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
  shutil.copy2(TASK22/'run/INPUT_FREEZE.json',run/'INPUT_FREEZE.json');save(run/'USER_PRIOR.json',dict(UTC=now(),text='新增柱体必须和主体相连接。如果不连接，延长至相交即可。',prior_freeze_sha256=sha(previous/'PREDICTION_FREEZE.json'),plan_sha256=sha(STAGE/'PLAN.md'),new_parameter_fits_N=0,prior_HOLDOUT_GT_exposure=True))
 assert not (run/'PREDICTION_FREEZE.json').exists();check_freeze(run,'INPUT_FREEZE.json');cfg=read(run/'CONFIG.json');checkpoint=guard(sum([read(run/c['id']/'FRAMES.json') for c in CASES],[]),run,'PREDICTION');statuses=[]
 try:
  for case in CASES:
   f=run/case['id'];dest=f/'prediction';cd=dest/'APPROVED_PART';cd.mkdir(parents=True,exist_ok=True);(f/'delivery').mkdir(exist_ok=True);old=previous/case['id']/'prediction/APPROVED_PART';prior=read(old/'RESULT.json');body=dict(np.load(f/'HEAD.npz'));S=dict(np.load(f/'AB_SURFACE.npz'));X=dict(np.load(f/'FEATURES.npz'));base=read(f/'BASE.json');views=load_fit(f,cfg)['views'];p=read(old/'PROPOSAL.json');tube=dict(np.load(old/'TUBE.npz'));kind=np.load(old/'TUBE_CLASSES.npz')['kind'];wallmask=np.load(old/'WALL_MAPPING.npz')['mask'];shutil.copy2(old/'WALL_MAPPING.npz',cd/'WALL_MAPPING.npz');shutil.copy2(old/'observed_wall.ply',cd/'observed_wall.ply');extension=dict(status='ALREADY_CONNECTED_NO_CHANGE',extension_length_mm=0.,connection_is_user_prior=False)
   if not prior['geometry']['valid']:
    if (cd/'EXTENSION.json').exists():tube=dict(np.load(cd/'TUBE.npz'));kind=np.load(cd/'TUBE_CLASSES.npz')['kind'];extension=read(cd/'EXTENSION.json');p=read(cd/'PROPOSAL.json')
    else:
     tube,kind,extension=extend_to_head(body,tube,kind);p['control_mm']=np.r_[tube['centerline'][:1],np.array(p['control_mm'])];p['semiaxes_mm']=np.r_[tube['semiaxes'][:1],np.array(p['semiaxes_mm'])];p['connection_constructed']=True;p['connection_display']='USER_PRIOR_EXTENSION_TO_TRUE_HEAD_INTERSECTION';p['connection_prior']=True;p['sampled_segment_centerline_length_mm']=float(np.linalg.norm(np.diff(tube['centerline'],axis=0),axis=1).sum());p['root_bridge_length_mm']=extension['centerline_ray_hit_mm']
   np.savez_compressed(cd/'TUBE.npz',**tube);np.savez_compressed(cd/'TUBE_CLASSES.npz',kind=kind);save(cd/'EXTENSION.json',extension);save(cd/'PROPOSAL.json',p);tc=mesh_checks(tube);ti=intersection_audit(tube);assert tc['watertight'] and tc['winding_consistent'] and tc['components_N']==1 and ti['intersections']==0,(case['id'],'invalid extended column',tc,ti)
   if prior['geometry']['valid']:combined=dict(np.load(old/'COMBINED.npz'));uncut=dict(np.load(old/'UNCUT_UNION.npz'))
   elif (cd/'UNCUT_UNION.npz').exists():uncut=dict(np.load(cd/'UNCUT_UNION.npz'));combined=uncut
   else:uncut=exact_union(body,tube,f/'boolean'/'CONNECTED_PRIOR');combined=clip_boolean(uncut['V'],uncut['F_solid'],np.array(base['plane'])) if base['status']=='SUPPORTED_LOCAL_BACKGROUND' else uncut
   np.savez_compressed(cd/'UNCUT_UNION.npz',**uncut);np.savez_compressed(cd/'COMBINED.npz',**combined);join=join_measurements(uncut,tube,body);save(cd/'JOIN.json',join);ck=mesh_checks(combined);ci=intersection_audit(combined);assert ck['watertight'] and ck['winding_consistent'] and ck['components_N']==1 and ci['intersections']==0 and len(join['intersection_edges'])>0,(case['id'],'invalid connected union',ck,ci);geometry=dict(tube=tc,tube_intersection=ti,union=ck,union_intersection=ci,valid=True,connection_constructed=True);save(cd/'GEOMETRY.json',geometry);palette=np.array([[91,155,136,255],[36,119,213,255],[192,134,204,255],[231,163,54,255]],np.uint8);export(cd/'tube.ply',tube,palette[kind]);export(cd/'combined.ply',combined);save(dest/'HEAD_FIT_PROJECTION.json',projection_metrics(body,views));sources=[dict(s,native_path=str(f/(s['label']+'_NATIVE.npz'))) for s in read(f/'SOURCES.json')];trustedmask=original_wall_faces(S,X,np.flatnonzero(X['head']&X['reliable_inward']));vis=frame_evidence(tube,body,views,kind,sources,dict(V=S['V'],F=S['F'][trustedmask]));save(cd/'FIT_VISIBILITY.json',vis);table(cd/'FIT_VISIBILITY.csv',vis);native=native_evidence(f,tube,body,S,X,wallmask,kind,views,cd);increment=native_increment(cd);decision=gates(p,geometry,native,vis,prior['wall_area_mm2'],float(X['area_weight'][X['head']].sum()));dataonly=decision.copy();decision=dict(accepted=True,basis='USER_CONNECTEDNESS_PRIOR_WITH_VALID_SOLID',data_only_acceptance=dataonly['accepted'],data_only_reasons=dataonly['reasons'],reasons=dataonly['reasons'],support_FIT_N=dataonly['support_FIT_N'],contradiction_FIT_N=dataonly['contradiction_FIT_N'],support_angle_span_deg=dataonly['support_angle_span_deg'],nonparent_root_support_FIT_N=dataonly['nonparent_root_support_FIT_N']);save(cd/'HEAD_PLUS_COLUMN_FIT_PROJECTION.json',projection_metrics(combined,views));np.savez_compressed(cd/'DIAGNOSTIC_HEAD_PLUS_COLUMN.npz',**combined);np.savez_compressed(dest/'FINAL.npz',**combined)
   for name,m in [('connected_prior_result.ply',combined),('formal_result.ply',combined),('original_HERO.ply',S)]:export(f/'delivery'/name,m)
   shutil.copy2(cd/'tube.ply',f/'delivery/column_with_inferred_connection.ply');shutil.copy2(cd/'observed_wall.ply',f/'delivery/approved_measured_wall.ply');row=dict(prior,proposal=p,geometry=geometry,native=native,increment=increment,decision=decision,join=join,extension=extension);save(cd/'RESULT.json',row);result=dict(case=case['id'],status='CONNECTED_BY_USER_PRIOR',adopted=True,data_only_acceptance=dataonly['accepted'],connection_prior=True,best_candidate='APPROVED_PART',candidate_N=1,candidates=[row],FIT_N=len(views),GT_used=False,HOLDOUT_used=False,new_fits_N=0);save(dest/'RESULT.json',result);statuses.append(dict(case=case['id'],status=result['status'],extension_length_mm=extension['extension_length_mm'],data_only_reasons=dataonly['reasons']));checkpoint();print(statuses[-1],flush=True)
  save(run/'STATUS.json',statuses);checkpoint();verify_prediction(previous);check_freeze(run,'INPUT_FREEZE.json');code=[TASK22/'code'/n for n in ['common022.py','connect_prior022.py','evidence022.py','residual022.py','run022.py']]+[ROOT/'experiments/TASK-019-FROZEN-HERO-SOLID-FIT/code'/n for n in ['solid019.py','connections019.py']];freeze(run,'PREDICTION_FREEZE.json',dict(GT_read=False,HOLDOUT_decoded=False,prior_HOLDOUT_GT_seen=True,independent_blind_test=False,user_connection_prior=True,new_parameter_fits_N=0,cases_N=2,code={str(p.relative_to(ROOT)):sha(p) for p in code}));print('CONNECTED_PRIOR_FROZEN',flush=True)
 finally:
  if not (run/'PREDICTION_FREEZE.json').exists():checkpoint()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,default=STAGE/'run');main(p.parse_args().run)
