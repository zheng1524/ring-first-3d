"""Reuse strict 018/015 entry and native 003 mesh loader for every eligible source."""
from common021 import *
import argparse,collections
sys.path.insert(0,str(ROOT/'experiments/TASK-018-REAL-HERO-STITCH-PILOT/qa'))
import capture018,strict_sources018,predict018

def main(run):
 assert not run.exists();run.mkdir(parents=True);up=run/'upstream';up.mkdir();cfg=read(T18/'config.json');cfg['cases']=CASES;save(run/'CONFIG018.json',cfg);save(run/'CONFIG020.json',read(T19/'config.json'));save(run/'CASES.json',CASES)
 strict,boundary=strict_sources018.strict_bootstrap(up)
 from alignment003 import source_mesh
 rows=[]
 for case in CASES:
  name=case['id'];dest=run/name;dest.mkdir();pooldir=dest/'pool';pooldir.mkdir()
  try:
   result=strict.c.prepare(case['index'],write=False);item,data,fit,p0,p1,receipt,ev,anchors=result
   if (T18/'run'/name).exists():
    src=T18/'run'/name
   else:
    original=strict.c.prepare;strict.c.prepare=lambda i,**kw: result if i==case['index'] else original(i,**kw)
    capture018.capture(case,up,cfg,strict);strict.c.prepare=original;predict018.process(case,up,cfg);src=up/name
   save(dest/'UPSTREAM_REFERENCE.json',dict(path=str(src),receipt=receipt,GT_read=False))
   for file in ['FRAMES.json','A_SOURCE.json','B_SOURCE.json','SELECTION.json','CAD_INDEX.json']:
    shutil.copy2(src/file,dest/file)
   cad=read(src/'CAD_INDEX.json')
   for file in cad.values():shutil.copy2(src/file,dest/file)
   original=dict(np.load(src/'prediction/STITCH_FIRST_surface.npz'));est=read(src/'prediction/ESTIMATES.json')['routes']['STITCH_FIRST'];surface=dict(original,V=undo_translation(original['V'],est['shared_translation_mm']));np.savez_compressed(dest/'AB_SURFACE.npz',**surface)
   frames=read(dest/'FRAMES.json');fitids={(f['case'],int(f['id'].split('_')[-1])) for f in frames if f['role']=='FIT'};held={(f['case'],int(f['id'].split('_')[-1])) for f in frames if f['role']=='HOLDOUT'};bias={r['source_id']:r for r in data['record']['bias']};selected=read(dest/'SELECTION.json')['source_ids'];catalog=[];hashes={}
   oldcatalog={r['source_id']:r for r in read(src/'AVAILABLE_SOURCES.json')}
   for s in fit['sources']:
    meta=s['meta'];sid=meta['source_id'];par={(meta['case'],int(i)) for i in [meta['raw_target'],*meta['support']]};target=(meta['case'],int(meta['raw_target']));eligible=target in fitids and not par&held
    row=dict(source_id=sid,video=meta['case'],target_raw=meta['raw_target'],parents=sorted(par),eligible=eligible,parents_HOLDOUT_intersection=sorted(par&held),DXY_frozen=oldcatalog[sid]['DXY_frozen'],DXY_algorithm=oldcatalog[sid]['DXY_algorithm'])
    if eligible:
     try:
      srcmeta=meta['source'];old=float(bias[sid]['b_mm'])
      for field,key in [('raw_mesh','raw_mesh_sha256'),('selection','selection_sha256'),('native_depth','native_sha256')]:assert sha(srcmeta[field])==srcmeta[key];hashes[srcmeta[field]]=srcmeta[key]
      m0=source_mesh(s,old);m=geo.compact(m0['V'],m0['F'],m0['ids']);m.update(C=s['C'],K=s['K']);m['stable']=geo.stable_faces(m,p1,cfg)
      label=chr(65+selected.index(sid)) if sid in selected else 'POOL'
      if sid in selected:
       stored=dict(np.load(src/(label+'.npz')))
       np.testing.assert_array_equal(m['original_face_id'],stored['original_face_id']);np.testing.assert_array_equal(m['original_vertex_id'],stored['original_vertex_id']);np.testing.assert_allclose(m['V'],stored['V'],atol=1e-9,rtol=0)
       d=float(est['increment_axial_mm'][selected.index(sid)]);m['V']=geo.apply_axial(m['V'],m['C'],d)
       chosen=surface['vertex_source']==selected.index(sid);order=np.argsort(m['original_vertex_id']);ix=order[np.searchsorted(m['original_vertex_id'][order],surface['original_vertex_id'][chosen])];error=float(abs(m['V'][ix]-surface['V'][chosen]).max());assert error<1e-9
       row.update(label=label,increment_mm=d,AB_vertex_error_mm=error)
      else:row.update(label='POOL',increment_mm=0.)
      obs=meta['observations'];assert sha(obs['path'])==obs['sha256'];hashes[obs['path']]=obs['sha256'];raw=dict(np.load(obs['path']));M=np.asarray(srcmeta['T_local_to_common']);m['background']=raw['bg_X']@M[:3,:3].T+M[:3,3]
      fn=f'SOURCE_{len(catalog):03d}.npz';np.savez_compressed(pooldir/fn,**m)
      row.update(status='ELIGIBLE_LOADED',file='pool/'+fn,sha256=sha(pooldir/fn),old_bias_mm=old,trusted_area_mm2=geo.area(m),trusted_faces_N=len(m['F']),stable_faces_N=int(m['stable'].sum()),coordinate_frame=receipt['coordinate_frame'],meta=meta)
     except Exception as e:row.update(status='ASSET_OR_GEOMETRY_ERROR',error=repr(e),trace=traceback.format_exc())
    else:row.update(status='PARENT_HOLDOUT' if par&held else 'TARGET_NOT_FIT')
    catalog.append(row)
   save(dest/'SOURCES.json',catalog);save(dest/'INPUT_HASHES.json',hashes);row=dict(case=name,status='CAPTURED',available_N=len(catalog),eligible_N=sum(r['eligible'] for r in catalog),loaded_N=sum(r['status']=='ELIGIBLE_LOADED' for r in catalog),FIT_N=sum(f['role']=='FIT' for f in frames),HOLDOUT_N=sum(f['role']=='HOLDOUT' for f in frames));rows.append(row);print(row,flush=True)
  except Exception as e:
   row=dict(case=name,status='CAPTURE_FAILED',error=repr(e),trace=traceback.format_exc());rows.append(row);save(dest/'FAILED.json',row);print(row,flush=True)
 save(run/'CAPTURE_STATUS.json',rows);save(run/'STRICT_BOUNDARY.json',boundary)
 frozen(run,'INPUT_FREEZE.json',list(run.rglob('*')),dict(GT_read=False,HOLDOUT_decoded=False,source_entry='018 strict_sources018.strict_bootstrap -> 015 prepare -> 003 source_mesh; P1 used only in historical 018 stable filtering'))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,default=TASK21/'run');main(p.parse_args().run)
