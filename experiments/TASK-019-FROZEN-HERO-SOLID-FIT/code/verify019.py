"""Read back delivered assets; validate frozen predictions without changing them."""
from evaluate019 import require_freeze,table,T8
from run019 import verify_inputs
from solid019 import *
from PIL import Image
import argparse,collections,inspect

def main(run):
 frozen=require_freeze(run);inputs=verify_inputs(run);cfg=read(run/'CONFIG.json');rows=[];sources=[];candidates=[];fitN=heldN=0
 assert len(cfg['cases'])==4 and frozen['physical_entities_N']==4
 for case in cfg['cases']:
  f=run/case['id'];receipt=read(f/'INPUT.json');frames=read(f/'FRAMES.json');fit=[x for x in frames if x['role']=='FIT'];held=[x for x in frames if x['role']=='HOLDOUT'];fitN+=len(fit);heldN+=len(held)
  assert len(fit)==(8 if case['id']=='Ip20_R10_005' else 16) and len(held)==(2 if case['id']=='Ip20_R10_005' else 4)
  assert not {x['original_frame_ID'] for x in fit}&{x['original_frame_ID'] for x in held}
  assert receipt['units']=='mm' and receipt['source_N']==2 and receipt['roundtrip_max_error_mm']<1e-10
  assert (receipt['coordinate_frame']=='VIDEO_LOCAL' and all(s['video'].endswith('_005') for s in receipt['sources'])) if case['configuration']=='005' else ('004' in receipt['coordinate_frame'])
  for s,ch in zip(receipt['sources'],receipt['checks']):
   matches=[x for x in frames if x['case']==s['video'] and int(x['id'].split('_')[-1])==s['target_raw']]
   assert len(matches)==1 and matches[0]['role']=='FIT'
   assert all(s[k]==matches[0][k] for k in ['DXY_frozen','DXY_algorithm'])
   assert not s['parents_HOLDOUT_intersection'] and ch['recovered_vertex_max_error_mm']<1e-9
   parents={tuple(p) for p in read(f/(s['label']+'_SOURCE.json'))['parents']};assert not parents&{(x['case'],int(x['id'].split('_')[-1])) for x in held}
   sources.append(dict({'case':case['id'],**s,**ch},coordinate_frame=receipt['coordinate_frame']))
  for x in frames:
   for k in ['RGB','Mask','curves']:
    if x.get(k):assert sha(x[k])==x[k+'_sha256']
  cam=read(f/'figures/CAMERAS.json');R=np.asarray(cam['rotation_common_to_A']);center=np.asarray(cam['center_in_A_axes_mm']);assert cam['shared_viewport'] and len(cam['views'])==6
  np.testing.assert_allclose(R,np.load(f/'SOURCE_CAMERAS.npz')['C'][0,:3,:3]);assert sha(cam['renderer_source'])==cam['renderer_sha256']
  for name in ['frozen_surface','body_only','final_solid','gt_aligned']:
   path=f/'delivery'/(name+'.ply');m=trimesh.load(path,process=False);assert np.isfinite(m.vertices).all()
   assert np.max(abs(m.vertices@R-center))<cam['field_width_mm']/2
   if name in ['body_only','final_solid']:
    assert m.is_watertight and m.is_winding_consistent and m.volume>0 and len(m.split())==1
    assert self_intersections(dict(V=m.vertices,F=m.faces))==0
    data=dict(np.load(f/'prediction'/('BODY.npz' if name=='body_only' else 'FINAL.npz')));check=mesh_checks(data);assert check['cap_plane_max_mm']<1e-8
    faces=data['F_solid'];used,idx=np.unique(faces,return_inverse=True);np.testing.assert_allclose(m.vertices,data['V'][used],atol=1e-5);np.testing.assert_array_equal(m.faces,idx.reshape(-1,3))
  assert sha(f/'prediction/BODY.npz')==sha(f/'prediction/FINAL.npz')
  if cam['candidate_path']:
   m=trimesh.load(cam['candidate_path'],process=False);assert np.max(abs(m.vertices@R-center))<cam['field_width_mm']/2
  pngs={}
  for name in ['SIX_VIEW_COMPARISON','SECTION','HELDOUT_RGB']:
   path=f/'figures'/(name+'.png')
   with Image.open(path) as im:im.load();assert min(im.size)>500;pngs[name]=list(im.size)
  gt=read(f/'evaluation/GT.json');T=np.asarray(gt['common_pred_to_GT']);inv=np.asarray(gt['common_GT_to_pred']);np.testing.assert_allclose(T@inv,np.eye(4),atol=1e-9);np.testing.assert_allclose(T[:3,:3].T@T[:3,:3],np.eye(3),atol=1e-8)
  assert np.linalg.det(T[:3,:3])>0 and gt['scale']==1 and not gt['mirror'] and not gt['nonrigid']
  identity=gt['GT_identity'];assert sha(identity['mesh_path'])==gt['GT_export_sha256'];assert sha(identity['original_blend']['path'])==gt['original_blend_sha256']
  for state in gt['states'].values():assert np.isnan(state['volume_error']) and np.isnan(state['voxel_IoU'])
  metrics=read(f/'evaluation/HELDOUT.json');fg={x['total']['foreground_N'] for x in metrics.values()};assert len(fg)==1
  r=read(f/'prediction/RESULT.json');assert r['FIT_only'] and r['selected_candidate'] is None
  for c in r['candidates']:
   candidates.append(dict(case=case['id'],region=c['region'],name=c.get('name',''),status=c['status'],reasons=c.get('reasons',[c['error']] if 'error' in c else []),volume_mm3=c.get('check',{}).get('volume_mm3',float('nan')),delta_volume_mm3=c.get('check',{}).get('volume_mm3',float('nan'))-trimesh.load(f/'delivery/body_only.ply',process=False).volume,coverage_gain=c.get('coverage_gain',float('nan')),background_change_per_foreground=c.get('background_change_per_foreground',float('nan')),good_FIT_views_N=c.get('good_FIT_views_N',0)))
  rows.append(dict(case=case['id'],status='PASS_ASSET_INTEGRITY',figures=pngs,scientific_status=r['status'],base_status=r['base_status']))
 assert (fitN,heldN,len(sources))==(56,14,8)
 for entry in read(run/'FIGURE_MANIFEST.json'):
  for p,h in entry['files'].items():assert sha(run/p)==h
 # Imported historical evaluator paths are recorded after prediction freeze, never used in FIT.
 sys.path.insert(0,str(T8/'code'));import gt008
 kernels={}
 for fn in gt008._runtime():
  p=inspect.getsourcefile(fn);kernels[p]=sha(p)
 save(run/'GT_RUNTIME_HASHES.json',kernels);table(run/'SOURCES.csv',sources);table(run/'CANDIDATES.csv',candidates)
 status=subprocess.check_output(['git','status','--porcelain'],cwd='/home/liu/ring_first_3d_workspace',text=True)
 counts=dict(collections.Counter(line[:2] for line in status.splitlines()));assert counts==read(TASK/'evidence/WORKSPACE_START.json')['original_status_counts'],counts
 require_freeze(run)
 report=dict(status='PASS',prediction_frozen_files_N=len(frozen['files']),predictor_code_files_N=len(frozen['code']),input_files_N=len(inputs['files']),source_N=8,FIT_N=fitN,HOLDOUT_N=heldN,cases=rows,original_workspace_status_counts=counts,scientific_acceptance='NOT_APPROVED_FOR_EXPANSION',review='single-agent requirement-by-requirement self-review; not an independent review')
 save(run/'VERIFICATION.json',report);print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,default=TASK/'run');main(p.parse_args().run)
