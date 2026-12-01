"""Fresh verification of the paired ablation and actual review assets."""
from pilot020 import *
from PIL import Image
import collections

def main(run):
 baseline=verify_baseline();freeze=verify_frozen(run);assert freeze['new_fit_calls_N']==4
 for p,h in read(run/'INPUT_HASHES.json').items():assert sha(p)==h
 archive=read(TASK20/'evidence/GT_AUDIT_RECEIPT.json');assert sha(archive['archive'])==archive['sha256']
 for p,h in archive['files'].items():assert sha(TASK20/'evidence/GT_pose_audit'/p)==h
 frames=read(run/'PER_FRAME.json');assert len(frames)==140
 for arm in ['OLD','NEW']:
  for split,N in [('FIT',56),('HOLDOUT',14)]:
   f=[r for r in frames if r['arm']==arm and r['split']==split];assert len(f)==N and len({r['frame'] for r in f})==N
 for case in CASES:
  folder=run/case;src=OLDTASK/'run'/case;start=read(folder/'FIT_STARTED.json');assert start['fit_invocations']==1 and start['starts']==2 and start['max_nfev_per_start']==65
  actual=read(folder/'prediction/FIT.json');old=read(src/'prediction/BODY_FIT.json');np.testing.assert_array_equal(actual['initial_parameters'],old['initial_parameters']);np.testing.assert_array_equal(actual['Q0'],old['Q0']);assert len(actual['starts'])==2 and all(r['nfev']<=65 for r in actual['starts'])
  surface=dict(np.load(src/'FROZEN_SURFACE.npz'));release=dict(np.load(folder/'evaluation/RELEASED_FACES.npz'));np.testing.assert_array_equal(surface['original_face_id'],release['original_face_id']);np.testing.assert_array_equal(surface['face_source'],release['face_source'])
  rr=read(folder/'evaluation/RELEASE.json');assert abs((release['released_fraction']*release['face_area_mm2']).sum()-rr['released_area_mm2'])<1e-8
  a,b=read(folder/'evaluation/SUMMARY.json');assert a['arm']=='OLD' and b['arm']=='NEW';assert abs((a['HERO_coverage']-b['HERO_coverage'])*a['HERO_total_area_mm2']-rr['released_area_mm2']+rr['newly_gained_area_mm2'])<1e-7
  assert len([r for r in frames if r['case']==case])==(20 if case=='Ip20_R10_005' else 40)
  for split in ['FIT','HOLDOUT']:
   x=[r for r in frames if r['case']==case and r['split']==split and r['arm']=='OLD'];y=[r for r in frames if r['case']==case and r['split']==split and r['arm']=='NEW']
   for one,two in zip(x,y):assert one['frame']==two['frame'] and one['foreground_N']==two['foreground_N'] and one['known_background_N']==two['known_background_N']
  m=dict(np.load(folder/'prediction/HEAD.npz'));mesh=trimesh.load(folder/'delivery/new_head.ply',process=False);assert mesh.is_watertight and mesh.is_winding_consistent and mesh.volume>0 and len(mesh.split())==1;assert self_intersections(dict(V=mesh.vertices,F=mesh.faces))==0
  ids,F=np.unique(m['F_solid'],return_inverse=True);np.testing.assert_allclose(mesh.vertices,m['V'][ids],atol=1e-5,rtol=0);np.testing.assert_array_equal(mesh.faces,F.reshape(-1,3))
  if case in ['IIa45_R10','Is48_R5']:
   z=dict(np.load(src/'prediction/BODY.npz'));np.testing.assert_array_equal(m['V'],z['V']);np.testing.assert_array_equal(m['F_solid'],z['F_solid'])
  if case=='Ip20_R10_005':assert not m['inferred_base_faces'].any() and b['bottom_gap_mm']>12
  gt=read(folder/'evaluation/GT.json')
  if case=='Ip103_R5':assert gt['status']=='ORIENTATION_UNDETERMINED' and np.isnan(b['GT_pred_to_GT_mean_mm']) and not (folder/'delivery/gt_same_side.ply').exists()
  else:
   T=np.asarray(gt['transform_original_GT_to_scene']);np.testing.assert_allclose(T,np.asarray(read(TASK20/'evidence/GT_pose_audit/transforms.json')[case]['original_GT_mm_to_prediction']),atol=0,rtol=0);np.testing.assert_allclose(T@np.asarray(gt['transform_scene_to_original_GT']),np.eye(4),atol=1e-8);assert gt['scale']==1 and not gt['mirror'] and gt['no_translation_to_new_bottom'];assert sha(folder/'delivery/gt_same_side.ply')==gt['GT_scene_ply_sha256']
 cameras=read(run.parent/'figures/CAMERAS.json');assert sha(cameras['renderer'])==cameras['renderer_sha256']
 for c in cameras['cases']:
  R=np.array(c['rotation_common_to_A']);center=np.array(c['center_A_mm']);assert c['shared_viewport'];np.testing.assert_allclose(R,np.load(OLDTASK/'run'/c['case']/'SOURCE_CAMERAS.npz')['C'][0,:3,:3])
  for name in ['hero_released_faces','old_head','new_head','gt_same_side']:
   path=run/c['case']/'delivery'/(name+'.ply')
   if path.exists():m=trimesh.load(path,process=False);assert abs(m.vertices@R-center).max()<c['width_mm']/2
 for name,h in read(run.parent/'figures/MANIFEST.json').items():
  path=run.parent/'figures'/name;assert sha(path)==h
  with Image.open(path) as im:im.load();assert min(im.size)>1000
 real=read(run.parent/'figures/IP20_REAL_FRAME.json');assert real['frame']['role']=='HOLDOUT' and real['GT_projected'] is False and sha(real['frame']['RGB'])==real['RGB_sha256']
 assert real['OLD']['background_outside_N']-real['NEW']['background_outside_N']==real['removed_background_N']-real['added_background_N']
 status=subprocess.check_output(['git','status','--porcelain'],cwd='/home/liu/ring_first_3d_workspace',text=True);counts=dict(collections.Counter(s[:2] for s in status.splitlines()));assert counts==read(TASK20/'evidence/WORKSPACE_START.json')['original_status_counts']
 verify_frozen(run);save(run/'VERIFICATION.json',dict(status='PASS',new_fit_calls_N=4,old_fit_calls_N=0,entities_N=4,configurations_N=4,sources_N=8,FIT_N=56,HOLDOUT_N=14,paired_frame_rows_N=140,GT_fixed_pose_evaluable_N=3,GT_orientation_undetermined_N=1,prediction_files_checked_N=len(freeze['files']),baseline_frozen_files_checked_N=len(baseline['files']),one_factor_source_diff=True,source_identity_and_original_face_mapping=True,all_new_heads_closed_oriented_connected_nonselfintersecting=True,GT_not_repositioned_to_new_bottom=True,original_workspace_status_counts=counts,scope='four cases only; no further experiment or tube fit'))
 print(read(run/'VERIFICATION.json'),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,default=TASK20/'run');main(p.parse_args().run)
