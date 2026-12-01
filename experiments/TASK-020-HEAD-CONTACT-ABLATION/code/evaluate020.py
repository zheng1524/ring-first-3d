"""Frozen paired evaluation with supplied same-side GT pose, no realignment."""
from pilot020 import *
from evaluate019 import material_metrics,held_views,table,T8
from scipy.spatial import cKDTree

def released(surface,features,old,new,cfg,dst):
 V,F=surface['V'],surface['F'];tri=V[F];area=trimesh.Trimesh(V,F,process=False).area_faces;bary=np.array([[2/3,1/6,1/6],[1/6,2/3,1/6],[1/6,1/6,2/3]])
 P=np.einsum('ki,fij->fkj',bary,tri).reshape(-1,3);weights=np.repeat(area/3,3);owner=np.repeat(surface['face_source'],3)
 oldin=signed_distance(old,P)<=cfg['contain_tolerance_mm'];newin=signed_distance(new,P)<=cfg['contain_tolerance_mm'];release=oldin&~newin;gain=~oldin&newin
 near=np.zeros(len(P),int)
 for source in np.unique(owner):
  ids=np.flatnonzero(features['owner']==source);sel=owner==source;_,j=cKDTree(features['P'][ids]).query(P[sel]);near[sel]=ids[j]
 head=features['head'][near];reliable=features['reliable_inward'][near]
 fractions=release.reshape(-1,3).mean(1);mask=fractions>0;colors=np.array([[46,164,214,255],[239,139,46,255]],np.uint8)[surface['face_source']];colors[mask]=[215,54,102,255]
 export(dst/'delivery/hero_released_faces.ply',surface,colors)
 np.savez_compressed(dst/'evaluation/RELEASED_FACES.npz',face_source=surface['face_source'],original_face_id=surface['original_face_id'],original_vertex_id=surface['original_vertex_id'],released_fraction=fractions,face_area_mm2=area,old_inside=oldin.reshape(-1,3),new_inside=newin.reshape(-1,3),head_proxy=head.reshape(-1,3),reliable_inward_proxy=reliable.reshape(-1,3))
 info=dict(tolerance_mm=cfg['contain_tolerance_mm'],released_area_mm2=float(weights[release].sum()),newly_gained_area_mm2=float(weights[gain].sum()),released_head_proxy_area_mm2=float(weights[release&head].sum()),released_nonhead_proxy_area_mm2=float(weights[release&~head].sum()),released_reliable_head_proxy_area_mm2=float(weights[release&head&reliable].sum()),head_proxy_area_mm2=float(weights[head].sum()),old_head_proxy_coverage=float(weights[head&oldin].sum()/weights[head].sum()),new_head_proxy_coverage=float(weights[head&newin].sum()/weights[head].sum()),display_highlighted_whole_face_area_mm2=float(area[mask].sum()),display_highlighted_faces_N=int(mask.sum()),classification='Nearest frozen 019 same-source head/reliable sample at each original quadrature point; geometric proxy, not anatomical stalk/head annotation. Magenta shows whole original faces with any released quadrature point; quantitative area uses released fractions, not whole highlighted face area.',possible_wall_rule='Released points outside frozen broad-head proxy may include stalk wall or uncertain fragments; points within proxy are head coverage loss; neither is a semantic proof.')
 save(dst/'evaluation/RELEASE.json',info);return info

def gt_pair(case,dst,old,new):
 audit=TASK20/'evidence/GT_pose_audit';trans=read(audit/'transforms.json')
 if case not in trans:
  info=dict(status='ORIENTATION_UNDETERMINED',reason='Ip103: no reliable planar GT base in supplied audit; no GT placement or distances asserted',OLD=None,NEW=None);save(dst/'evaluation/GT.json',info);return info
 source=OLDTASK/'run'/case;entry=trans[case]
 assert sha(source/'delivery/body_only.ply')==entry['body_sha256'];assert sha(source/'delivery/gt_aligned.ply')==entry['input_aligned_gt_sha256']
 T=np.asarray(entry['original_GT_mm_to_prediction']);inverse=np.linalg.inv(T);np.testing.assert_allclose(T[:3,:3].T@T[:3,:3],np.eye(3),atol=1e-9);assert abs(np.linalg.det(T[:3,:3])-1)<1e-9
 identity=read(source/'evaluation/GT.json')['GT_identity'];assert sha(identity['mesh_path'])==identity['sha256'];assert sha(identity['original_blend']['path'])==identity['original_blend']['sha256']
 sys.path.insert(0,str(T8/'code'));import gt008
 _,shape_metrics,load_gt=gt008._runtime();gt=load_gt(identity)
 aligned=trimesh.load(audit/(case+'_gt_same_side.ply'),process=False);expected=gt['V']@T[:3,:3].T+T[:3,3];np.testing.assert_allclose(aligned.vertices,expected,atol=1e-5,rtol=0);np.testing.assert_array_equal(aligned.faces,gt['F'])
 shutil.copy2(audit/(case+'_gt_same_side.ply'),dst/'delivery/gt_same_side.ply')
 info=dict(status='FIXED_SUPPLIED_SAME_SIDE_POSE',transform_original_GT_to_scene=T,transform_scene_to_original_GT=inverse,scale=1.,mirror=False,GT_identity=identity,pose_source=entry,pose_archive_sha256=read(TASK20/'evidence/GT_AUDIT_RECEIPT.json')['sha256'],GT_scene_ply_sha256=sha(dst/'delivery/gt_same_side.ply'),no_translation_to_new_bottom=True,domain='same 019 convention: predicted material F excluding inferred cap versus all original GT F (no author cap semantics); original GT fixed for OLD and NEW',volume_comparison='NOT_EVALUABLE_CAP_SEMANTICS',pose_limit='base normal and centroid matched by supplied audit; residual yaw and absolute endoscopic pose remain uncertain')
 for key,m in [('OLD',old),('NEW',new)]:
  metric=shape_metrics(m,gt,inverse,samples=6000,seed=5005,volume_comparable=False);cap=m['inferred_base_faces'];cap_result=dict(status='NO_INFERRED_CAP',area_mm2=0.,mean_mm=float('nan'),P95_mm=float('nan'))
  if cap.any():
   P,_,_=sample_mesh(m['V'],m['F_solid'][cap],2000,1902);P=P@inverse[:3,:3].T+inverse[:3,3];d=scene(gt['V'],gt['F']).compute_distance(o3d.core.Tensor(P.astype(np.float32)),nthreads=2).numpy();cap_result=dict(status='INFERRED_CAP_NOT_TISSUE',area_mm2=float(trimesh.Trimesh(m['V'],m['F_solid'][cap],process=False).area),mean_mm=float(d.mean()),P95_mm=float(np.percentile(d,95)))
  info[key]=dict(material=metric,inferred_cap=cap_result)
 save(dst/'evaluation/GT.json',info);return info

def main(run):
 verify_frozen(run);cfg=read(run/'CONFIG.json');rows=[];frame_rows=[];release_rows=[]
 for c in cfg['cases']:
  case=c['id'];src=OLDTASK/'run'/case;dst=run/case;out=dst/'evaluation';out.mkdir(exist_ok=False)
  old=dict(np.load(src/'prediction/BODY.npz'));new=dict(np.load(dst/'prediction/HEAD.npz'));surface=dict(np.load(src/'FROZEN_SURFACE.npz'));features=dict(np.load(src/'prediction/FEATURES.npz'));plane=np.asarray(read(src/'prediction/BASE.json')['plane'])
  hold=held_views(src);held={key:projection_metrics(m,hold) for key,m in [('OLD',old),('NEW',new)]};save(out/'HOLDOUT.json',held);fit=read(dst/'FIT_PROJECTION.json')
  rel=released(surface,features,old,new,cfg,dst);release_rows.append(dict(case=case,**rel));gt=gt_pair(case,dst,old,new)
  local=[]
  for key,m in [('OLD',old),('NEW',new)]:
   metric=material_metrics(surface,m,features,cfg,plane);save(out/(key+'_MATERIAL.json'),metric)
   gap=max(0,float((m['V']@plane[:3]+plane[3]).min()))
   row=dict(case=case,arm=key,volume_mm3=metric['volume_mm3'],bottom_gap_mm=gap,HERO_total_area_mm2=metric['total_input_area_mm2'],HERO_coverage=metric['covered_fraction'],HERO_outside_mm2=metric['outside_area_mm2'],head_proxy_coverage=rel['old_head_proxy_coverage' if key=='OLD' else 'new_head_proxy_coverage'],inward_occupancy=metric['inward_occupancy_fraction'],GT_status=gt['status'])
   for split,values in [('FIT',fit),('HOLDOUT',held)]:
    total=values[key]['total'];row.update({split+'_'+k:total[k] for k in ['foreground_N','covered_foreground_N','foreground_coverage','background_outside_N','ring_occluded_N','unknown_visible_N']})
    for f in values[key]['frames']:frame_rows.append(dict(case=case,arm=key,split=split,**f))
   if gt[key]:
    mgt=gt[key]['material'];row.update(GT_pred_to_GT_mean_mm=mgt['pred_to_GT']['mean_mm'],GT_pred_to_GT_P95_mm=mgt['pred_to_GT']['p95_mm'],GT_to_pred_mean_mm=mgt['GT_to_pred']['mean_mm'],GT_to_pred_P95_mm=mgt['GT_to_pred']['p95_mm'])
   else:row.update({k:float('nan') for k in ['GT_pred_to_GT_mean_mm','GT_pred_to_GT_P95_mm','GT_to_pred_mean_mm','GT_to_pred_P95_mm']})
   local.append(row);rows.append(row)
  assert fit['OLD']['total']['foreground_N']==fit['NEW']['total']['foreground_N'] and held['OLD']['total']['foreground_N']==held['NEW']['total']['foreground_N']
  save(out/'SUMMARY.json',local);print(case,'EVALUATED',[(r['arm'],r['volume_mm3'],r['HERO_coverage'],r['HOLDOUT_background_outside_N']) for r in local],flush=True)
 save(run/'SUMMARY.json',rows);table(run/'SUMMARY.csv',rows);table(run/'PER_FRAME.csv',frame_rows);save(run/'PER_FRAME.json',frame_rows);table(run/'RELEASED_AREA.csv',release_rows);save(run/'RELEASED_AREA.json',release_rows)
 assert len(frame_rows)==140;verify_frozen(run);print('PAIRED_EVALUATION_READY',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,default=TASK20/'run');main(p.parse_args().run)
