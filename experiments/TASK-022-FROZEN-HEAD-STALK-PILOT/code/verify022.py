"""Read-only experiment checks; no fitting or new heldout scoring."""
from common022 import *
from PIL import Image
import collections

def main():
 stages=[TASK22/'run',TASK22/'retry/run',TASK22/'approved_parts/run',TASK22/'connected_prior/run'];receipts=[]
 for r in stages:
  fr=verify_prediction(r);check_freeze(r,'INPUT_FREEZE.json');receipts.append(dict(stage=str(r.relative_to(TASK22)),prediction_hash=sha(r/'PREDICTION_FREEZE.json'),files_checked=len(fr['files'])))
 run=stages[-1];rows=[]
 for case in CASES:
  f=run/case['id'];old=TASK22/'run'/case['id'];parent=TASK22/'approved_parts/run'/case['id'];res=read(f/'prediction/RESULT.json');r=res['candidates'][0];H=dict(np.load(f/'HEAD.npz'));S=dict(np.load(f/'AB_SURFACE.npz'));M=dict(np.load(TASK22/'parts_review'/case['id']/'PARTS_MAPPING.npz'));np.testing.assert_array_equal(S['original_face_id'],M['original_face_id']);np.testing.assert_array_equal(S['face_source'],M['face_source']);np.testing.assert_array_equal(np.load(f/'prediction/APPROVED_PART/WALL_MAPPING.npz')['mask'],M['face_class']==1)
  for name in ['HEAD.npz','AB_SURFACE.npz','AB_CAMERAS.npz','FRAMES.json','BASE.json']:assert sha(f/name)==sha(old/name),(case['id'],name)
  mesh=dict(np.load(f/'prediction/FINAL.npz'));check=mesh_checks(mesh);inter=intersection_audit(mesh);assert check['watertight'] and check['winding_consistent'] and check['components_N']==1 and inter['intersections']==0
  frames=read(f/'FRAMES.json');assert sum(x['role']=='FIT' for x in frames)==(16 if case['index']==2 else 8);assert sum(x['role']=='HOLDOUT' for x in frames)==(4 if case['index']==2 else 2)
  t=dict(np.load(f/'prediction/APPROVED_PART/TUBE.npz'));previous=dict(np.load(parent/'prediction/APPROVED_PART/TUBE.npz'));e=r['extension'];np.testing.assert_array_equal(t['V'][:len(previous['V'])],previous['V'])
  if e['extension_length_mm']>0:
   oldcap=len(previous['centerline'])*32;keep=~np.any(previous['F_solid']==oldcap,axis=1);np.testing.assert_array_equal(t['F_solid'][:keep.sum()],previous['F_solid'][keep]);assert e['old_sidewall_changed'] is False
  else:
   np.testing.assert_array_equal(t['F_solid'],previous['F_solid']);prior=dict(np.load(parent/'prediction/APPROVED_PART/COMBINED.npz'));np.testing.assert_array_equal(mesh['V'],prior['V']);np.testing.assert_array_equal(mesh['F_solid'],prior['F_solid'])
  for source in ['A','B']:
   d=np.load(f/('prediction/APPROVED_PART/'+source+'_NATIVE.npz'));np.testing.assert_array_equal(d['native_pixel_id'],d['uv'][:,1]*640+d['uv'][:,0]);assert len(d['uv'])==len(d['original_face_id'])
  for p in (f/'delivery').glob('*.ply'):
   m=trimesh.load(p,process=False);assert np.isfinite(m.vertices).all() and len(m.faces)>0
  rows.append(dict(case=case['id'],final_geometry=check,intersection=inter,head_and_HERO_unchanged=True,approved_original_faces_unchanged=True,old_column_vertices_unchanged=True,old_column_noncap_faces_unchanged=True,extension_length_mm=e['extension_length_mm'],FIT_N=sum(x['role']=='FIT' for x in frames),HOLDOUT_N=sum(x['role']=='HOLDOUT' for x in frames)))
 for rec in read(TASK22/'connected_prior/figures/MANIFEST.json'):
  p=TASK22/rec['path'];assert sha(p)==rec['sha256']
  with Image.open(p) as im:im.load();assert min(im.size)>500
 assert read(run/'EVALUATION_COMPLETE.json')['cases_N']==2
 status=subprocess.check_output(['git','status','--porcelain'],cwd='/home/liu/ring_first_3d_workspace',text=True);counts=dict(collections.Counter(s[:2] for s in status.splitlines()));result=dict(UTC=now(),status='PASS',frozen_stages=receipts,cases=rows,FIT_total_N=24,HOLDOUT_total_N=6,new_connection_parameter_fits_N=0,original_workspace_status_counts=counts,original_workspace_expected_counts={' D':840,' M':18,'??':688},original_workspace_counts_match=counts=={' D':840,' M':18,'??':688});path=TASK22/'connected_prior/VERIFICATION.json'
 if path.exists():
  previous=read(path);assert {k:v for k,v in previous.items() if k!='UTC'}==clean({k:v for k,v in result.items() if k!='UTC'});result=previous
 else:save(path,result)
 print(json.dumps(clean(result),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
