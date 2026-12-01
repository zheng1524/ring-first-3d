"""Delivery contracts and independent replay of hashes/denominators; no refits."""
from common021 import *
from evaluate021 import verify
from PIL import Image
import argparse,collections

def main(run):
 verify(run);check_freeze(run,'SURFACE_FREEZE.json');check_freeze(run,'INPUT_FREEZE.json');rows=read(run/'RESULTS.json');assert len(rows)==24;fitN=heldN=0;calls=0;source_stats=[];checks=[]
 for j,c in enumerate(CASES):
  f=run/c['id'];frames=read(f/'FRAMES.json');fitN+=sum(v['role']=='FIT' for v in frames);heldN+=sum(v['role']=='HOLDOUT' for v in frames);cells=read(f/'heads/CELLS.json');sel=read(f/'registration/SELECTED.json');assert len(sel)==2;A=dict(np.load(f/'AB_SURFACE.npz'));M=dict(np.load(f/'MULTI_SURFACE.npz'))
  for key in ['V','F','face_source','vertex_source','original_face_id','original_vertex_id']:np.testing.assert_array_equal(A[key],M[key])
  for path,h in read(f/'INPUT_HASHES.json').items():assert sha(path)==h
  held_ids={(v['case'],int(v['id'].split('_')[-1])) for v in frames if v['role']=='HOLDOUT'};fit_ids={(v['case'],int(v['id'].split('_')[-1])) for v in frames if v['role']=='FIT'}
  for s in read(f/'SOURCES.json'):
   if s['status']=='ELIGIBLE_LOADED':assert (s['video'],s['target_raw']) in fit_ids and not (set(map(tuple,s['parents']))&held_ids)
  for trial in read(f/'registration/ATTEMPTS.json'):assert abs(trial['increment_mm'])<=.150000001 and abs(trial['cumulative_mm'])<=.400000001
  if j<4:
   old=dict(np.load(T20/'run'/c['id']/'prediction/HEAD.npz'));base=dict(np.load(f/'heads/AB_BASE/HEAD.npz'))
   for key in old:np.testing.assert_array_equal(old[key],base[key])
  else:calls+=1
  if cells['AB_2D']!='AB_BASE':calls+=1
  for key in dict.fromkeys(cells.values()):
   m=dict(np.load(f/'heads'/key/'HEAD.npz'));check=mesh_checks(m);assert check['watertight'] and check['components_N']==1 and check['finite'] and check['volume_mm3']>0;rec=read(f/'heads'/key/'FIT.json');assert len(rec['starts'])==2 and all(r['nfev']<=65 for r in rec['starts']);ply=trimesh.load(f/'heads'/key/'head.ply',process=False);assert len(ply.faces)==len(m['F_solid'])
  common=[r for r in rows if r['case']==c['id']];assert len(common)==4
  for r in common:
   a=next(s for s in common if s['cell']==r['actual_result']);assert r['AB_head_area_mm2']==a['AB_head_area_mm2'];assert r['HOLDOUT_foreground_N']==a['HOLDOUT_foreground_N'];assert r['volume_mm3']==a['volume_mm3'];assert r['GT_symmetric_mean_mm']==a['GT_symmetric_mean_mm'];assert r['FIT_SELECTED_frames_N']+r['FIT_REST_frames_N']==r['FIT_frames_N'];assert r['CD_unique_head_mm2']==0 and r['CD_unique_external_mm2']==0
  ft=dict(np.load(f/'heads/AB_FEATURES.npz'));weights=ft['area_weight'];sf=trimesh.Trimesh(A['V'],A['F'],process=False).area_faces
  for i,s in enumerate(sel):
   own=ft['owner']==i;source_stats.append(dict(case=c['id'],label=s['label'],source_id=s['source_id'],merged_faces_N=int((A['face_source']==i).sum()),merged_area_mm2=float(sf[A['face_source']==i].sum()),sample_N=int(own.sum()),head_sample_N=int((own&ft['head']).sum()),retained_external_sample_N=int((own&~ft['head']).sum()),reliable_head_N=int((own&ft['head']&ft['reliable_inward']).sum()),head_sample_area_mm2=float(weights[own&ft['head']].sum()),external_sample_area_mm2=float(weights[own&~ft['head']].sum()),CD='NO_ADOPTED_C_D'))
  g=read(f/'evaluation/GT.json')
  for s in g['states'].values():
   T=np.array(s['independent_best']['T']);np.testing.assert_allclose(T[:3,:3].T@T[:3,:3],np.eye(3),atol=1e-8);assert abs(np.linalg.det(T[:3,:3])-1)<1e-8;assert s['independent_best']['alignment']['seed']==5005;assert s['independent_best']['alignment']['samples_per_surface']==6000
  checks.append(dict(case=c['id'],AB_identity='exact geometry and original face/vertex lineage arrays; legacy face_region remains in AB_SURFACE only, not emitted by unchanged merge kernel',head_meshes_valid=True,cells_N=4,GT_rigid_scale_one=True,common_denominators=True))
 assert (fitN,heldN,calls)==(80,20,7),(fitN,heldN,calls)
 # The special heldout raw685 is retained and never selected for source or arcs.
 ip=run/'Ip20_R10_005';frames=read(ip/'FRAMES.json');assert any(f['role']=='HOLDOUT' and f['id']=='raw_000685' for f in frames)
 table(run/'SOURCE_FIT_ACCOUNTING.csv',source_stats);save(run/'SOURCE_FIT_ACCOUNTING.json',source_stats)
 figures=run.parent/'figures';images=[]
 for p in figures.glob('*.png'):
  with Image.open(p) as im:im.verify()
  images.append(dict(path=str(p.relative_to(run.parent)),sha256=sha(p),bytes=p.stat().st_size))
 assert len(images)>=3
 original=Path('/home/liu/ring_first_3d_workspace');status=subprocess.check_output(['git','status','--porcelain'],cwd=original,text=True);counts=dict(collections.Counter(s[:2] for s in status.splitlines()))
 if run.resolve()==(TASK21/'run').resolve():assert counts=={' D':840,' M':18,'??':688},counts
 result=dict(status='PASS',UTC=now(),entities_N=6,cells_N=24,actual_new_fit_or_update_calls_N=calls,baseline_new_N=2,extra2D_updates_N=5,missing2D_cases=['Is48_R5'],FIT_N=fitN,HOLDOUT_N=heldN,source_eligible_N=sum(r['eligible_N'] for r in read(run/'CAPTURE_STATUS.json')),adopted_C_D_N=0,checks=checks,images=images,original_dirty_worktree_status_counts_unchanged=counts,limitations=['No real C/D accepted; actual multi-source head path unexercised, synthetic merge contract only.','DXY head-arc gate is a geometric proxy; RGB review found possible stalk-tip leakage in Ip20.','Is48 has insufficient true-P arc input; no update, not a failed optimization.']);save(run/'VERIFICATION.json',result);print(clean(result),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,default=TASK21/'run');main(p.parse_args().run)
