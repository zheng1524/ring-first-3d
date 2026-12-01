"""One recovery path; only selected FIT parents; no P0/P1 or heldout/GT decode."""
from solid019 import *
import argparse,datetime
UPSTREAM=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-018/experiments/TASK-018-REAL-HERO-STITCH-PILOT/run')

def install_guard(frames):
 blocked={str(Path(f[k]).resolve()) for f in frames if f['role']=='HOLDOUT' for k in ['RGB','Mask','curves'] if f.get(k)}
 accesses=[]
 def hook(event,args):
  if event!='open' or not isinstance(args[0],(str,bytes,Path)):return
  path=Path(args[0]).resolve();s=str(path);lo=s.lower();name=path.name.lower()
  data=path.suffix.lower() in ['.npz','.npy','.ply','.obj','.blend','.json','.png','.jpg']
  prohibited=(s in blocked or (data and (name in ['p0.npz','p1.npz','body_p1.ply'] or 'body_first' in name or name.startswith('raw_surface') or '/postfreeze/' in lo or '/evaluation/' in lo or '/gt/' in lo or 'gt_' in name or '_gt' in name or path.suffix=='.blend')))
  if prohibited:raise PermissionError('TASK019_PREDICTION_READ_FORBIDDEN:'+s)
  if data:accesses.append(s)
 sys.addaudithook(hook);return accesses,blocked

def main(out):
 out=out.resolve();out.mkdir(parents=True,exist_ok=False);cfg=read(TASK/'config.json');frames=[]
 for c in cfg['cases']:frames.extend(read(UPSTREAM/c['id']/'FRAMES.json'))
 seen,blocked=install_guard(frames);pf=read(UPSTREAM/'PREDICTION_FREEZE.json');inf=read(UPSTREAM/'INPUT_FREEZE.json');allhash={}
 for c in cfg['cases']:
  src=UPSTREAM/c['id'];dst=out/c['id'];dst.mkdir();files={}
  def checked(name,kind='input'):
   p=src/name;h=(pf if kind=='prediction' else inf)['files'][str(p.relative_to(UPSTREAM))];assert sha(p)==h
   files[str(p)]=h;return p
  original=dict(np.load(checked('prediction/STITCH_FIRST_surface.npz','prediction')))
  est=read(checked('prediction/ESTIMATES.json','prediction'))['routes']['STITCH_FIRST'];t=np.asarray(est['shared_translation_mm'])
  surface=dict(original,V=undo_translation(original['V'],t));np.savez_compressed(dst/'FROZEN_SURFACE.npz',**surface)
  localframes=read(checked('FRAMES.json'));save(dst/'FRAMES.json',localframes)
  selection=read(checked('SELECTION.json'));save(dst/'SELECTION.json',selection)
  held={(f['case'],int(f['id'].split('_')[-1])) for f in localframes if f['role']=='HOLDOUT'}
  checks=[];background=[];cameras=[];provenance=[]
  for i,label in enumerate(['A','B']):
   m=dict(np.load(checked(label+'.npz')));receipt=read(checked(label+'_SOURCE.json'));meta=receipt['meta']
   assert not {tuple(p) for p in receipt['parents']}&held
   inc=est['increment_axial_mm'][i];C=m['C'];V=m['V'];q=(V-C[:3,3])@C[:3,:3];q*=((q[:,2]-inc)/q[:,2])[:,None];corrected=q@C[:3,:3].T+C[:3,3]
   if i==0:assert abs(inc)<1e-12;np.testing.assert_allclose(corrected,V,atol=1e-10)
   chosen=surface['vertex_source']==i;order=np.argsort(m['original_vertex_id']);ids=order[np.searchsorted(m['original_vertex_id'][order],surface['original_vertex_id'][chosen])]
   np.testing.assert_array_equal(m['original_vertex_id'][ids],surface['original_vertex_id'][chosen]);error=float(np.max(abs(surface['V'][chosen]-corrected[ids])))
   assert error<1e-9
   faceids=set(m['original_face_id'].tolist());assert set(surface['original_face_id'][surface['face_source']==i].tolist())<=faceids
   checks.append(dict(label=label,increment_axial_mm=inc,existing_003_mm=receipt['old_bias_mm'],recovered_vertex_max_error_mm=error,original_face_IDs_preserved=True))
   obs=meta['observations'];assert sha(obs['path'])==obs['sha256'];files[obs['path']]=obs['sha256'];data=dict(np.load(obs['path']));M=np.asarray(meta['source']['T_local_to_common'])
   np.testing.assert_allclose(C,M@data['C'],atol=1e-6)
   bg=data['bg_X']@M[:3,:3].T+M[:3,3];background.append(bg);cameras.append(C)
   np.savez_compressed(dst/(label+'_BACKGROUND.npz'),P=bg,distance_px=data['bg_distance_px'],native_pixel_id=data['bg_pixel_id'])
   save(dst/(label+'_SOURCE.json'),receipt);provenance.append(dict(label=label,source_id=meta['source_id'],video=meta['case'],target_raw=meta['raw_target'],support_raw=meta['support'],DXY_frozen=False,DXY_algorithm=True,parents_HOLDOUT_intersection=[]))
  np.savez_compressed(dst/'SOURCE_CAMERAS.npz',C=np.array(cameras))
  cad=read(checked('CAD_INDEX.json'));save(dst/'CAD_INDEX.json',cad)
  for name in cad.values():p=checked(name);z=dict(np.load(p));np.savez_compressed(dst/name,**z)
  save(dst/'INPUT.json',dict(case=c,coordinate_frame=read(src/'SOURCE.json')['coordinate_frame'],units='mm',recovery='STITCH_FIRST_surface.npz V minus shared_translation exactly once',removed_translation_mm=t,roundtrip_max_error_mm=float(np.max(abs(surface['V']+t-original['V']))),sources=provenance,checks=checks,source_N=2,C_D='OPTIONAL_NOT_EXPANDED_INITIAL_AB_PILOT',historical_P1_dependency='018 selection of stable pair support used P1 normals/depth; current initialization/loss/pose/model selection never loads P0/P1',upstream_source_background='native background transformed once to approved common frame; no polyp axial bias is applied to background',GT_read=False))
  save(dst/'INPUT_HASHES.json',files);allhash.update(files)
  d=dst/'delivery';d.mkdir();colors=np.array([[46,164,214,255],[239,139,46,255]],np.uint8)[surface['face_source']]
  export(d/'frozen_surface.ply',surface,colors);np.savez_compressed(d/'SOURCE_MAPPING.npz',**{k:v for k,v in surface.items() if k not in ['V','F']})
  print(c['id'],'RECOVERED',len(surface['F']),'faces',checks,flush=True)
 save(out/'CONFIG.json',cfg)
 save(out/'INPUT_IO.json',dict(accessed=sorted(set(seen)),blocked_HOLDOUT_paths_N=len(blocked),GT_read=False,P0_P1_read=False))
 save(out/'INPUT_FREEZE.json',dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),files={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file()},original_files=allhash,upstream_prediction_freeze_sha256=sha(UPSTREAM/'PREDICTION_FREEZE.json'),base_commit='227a4c3dbe7c753466ab9851993b0c177e8c3c67'))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=TASK/'run');main(p.parse_args().out)
