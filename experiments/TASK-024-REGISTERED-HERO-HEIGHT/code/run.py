"""Replay frozen all-source registration; no body/stalk optimizer is called."""
from pathlib import Path
import sys,json,hashlib,copy,time,traceback,argparse,csv
import numpy as np
from height import measure
TASK=Path(__file__).resolve().parents[1];ROOT=TASK.parents[1]
PREV=ROOT/'experiments/TASK-023B-FAST-STAGED-UPDATE'
ALIGN=ROOT.parent/'TASK-V6-R1-BASE-FIRST-003/experiments/TASK-V6-R1-BASE-FIRST-HERO-ALIGNMENT-003'
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def clean(x):
 if isinstance(x,dict):return {k:clean(v) for k,v in x.items()}
 if isinstance(x,(list,tuple)):return [clean(v) for v in x]
 if isinstance(x,np.ndarray):return x.tolist()
 if isinstance(x,np.generic):return x.item()
 return x

def save(p,x):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(clean(x),indent=2,ensure_ascii=False)+'\n')
def checked(p,h):
 assert sha(p)==h,('HASH_MISMATCH',p)
 return Path(p)
def key(item):return item['group']+'__'+item['configuration']
def catalog():
 c=read(PREV/'DEDUPLICATED_CATALOG.json');checked(c['index'],c['sha256']);allrows=read(c['index'])['configs'];joint=[x for x in allrows if x['configuration'].startswith('JOINT')];covered={v for x in joint for v in x['videos']};keep=[x for x in allrows if x in joint or not set(x['videos'])<=covered];assert keep==c['configs'];assert len(keep)==65 and len({x['group'] for x in keep})==39
 return keep

def predict():
 sys.path.insert(0,str(ALIGN/'code'))
 from alignment003 import source_mesh
 from observations_revision import transform_samples
 t=time.time();rows=[]
 for no,item in enumerate(catalog()):
  folder=TASK/'run'/key(item);out=folder/'MEASUREMENT.json'
  if out.exists():rows.append(read(out));continue
  r=read(checked(item['result']['path'],item['result']['sha256']));base=read(checked(item['base']['path'],item['base']['sha256']));checked(item['alignment']['path'],item['alignment']['sha256'])
  receipt=read(Path(item['result']['path']).parent/'COMPLETE.json')
  for a in receipt['files']:checked(a['path'],a['sha256'])
  result=dict(group=item['group'],configuration=item['configuration'],id=key(item),coordinate_frame=r['coordinate_frame'],source_N=r['source_N'],base=base,input=item,status='NOT_EVALUABLE_NO_HERO',height_mm=None,GT_used=False,body_updated=False)
  folder.mkdir(parents=True,exist_ok=True)
  Vs=[];Fs=[];faceids=[];vertexids=[];sourceids=[];sourcev=[];receipts=[];offset=0
  for ip,ih in zip(r['source_indices'],r['source_index_sha256']):
   vi=read(checked(ip,ih));M=np.asarray(r['video_transforms'][vi['case']]);np.testing.assert_allclose(M[:3,:3].T@M[:3,:3],np.eye(3),atol=1e-6);assert np.linalg.det(M[:3,:3])>0
   for original_meta in vi['sources']:
    meta=copy.deepcopy(original_meta);src=meta['source'];meta['source']['T_local_to_common']=M.tolist()
    for asset in [dict(path=src['raw_mesh'],sha256=src['raw_mesh_sha256']),dict(path=src['selection'],sha256=src['selection_sha256']),meta['observations']]:checked(asset['path'],asset['sha256'])
    s=transform_samples(dict(np.load(meta['observations']['path'])),M);s['meta']=meta;b=next(b for b in r['bias'] if b['source_id']==meta['source_id']);m=source_mesh(s,b['b_mm']);used,inv=np.unique(m['F'],return_inverse=True);V=m['V'][used];F=inv.reshape(-1,3);i=len(receipts)
    sr=dict(source_id=meta['source_id'],case=meta['case'],raw_target=meta['raw_target'],parents=[meta['raw_target']]+meta['support'],bias=b,T_local_to_common=M,source=src,observations=meta['observations'],C=s['C'],vertex_N=len(V),face_N=len(F),index_path=ip,index_sha256=ih)
    if base.get('plane') is not None:
     metric=measure(V,F,base['plane']);sr['measurement']=metric;sr['highest_original_vertex_id']=int(used[metric['vertex_id']])
    receipts.append(sr);Vs.append(V);Fs.append(F+offset);vertexids.append(used);faceids.append(m['ids']);sourceids.append(np.full(len(F),i,np.int32));sourcev.append(np.full(len(V),i,np.int32));offset+=len(V)
  assert len(receipts)==r['source_N'],(len(receipts),r['source_N'])
  if Vs:
   V=np.concatenate(Vs);F=np.concatenate(Fs);sv=np.concatenate(sourcev)
   np.savez_compressed(folder/'REGISTERED_HERO.npz',V=V,F=F,original_face_id=np.concatenate(faceids),original_vertex_id=np.concatenate(vertexids),face_source_id=np.concatenate(sourceids),vertex_source_id=sv)
   result['registered_mesh']=dict(path=str(folder/'REGISTERED_HERO.npz'),sha256=sha(folder/'REGISTERED_HERO.npz'))
   if base.get('plane') is not None and base.get('working_direction_supported'):
    result.update(measure(V,F,base['plane']));result['highest_source_index']=int(sv[result['vertex_id']]);result['highest_source_id']=receipts[result['highest_source_index']]['source_id'];result['status']='SUPPORTED_BASE' if base.get('original_002_status')=='RELIABLE' else 'WEAK_BASE_DIAGNOSTIC'
   else:result['status']='NOT_EVALUABLE_BASE'
  save(folder/'SOURCES.json',receipts);result['source_receipt_sha256']=sha(folder/'SOURCES.json');save(out,result);rows.append(result)
  print(no+1,key(item),result['status'],result['height_mm'],flush=True)
 save(TASK/'PREDICTION_FREEZE.json',dict(created_unix=time.time(),elapsed_seconds=time.time()-t,configuration_N=len(rows),group_N=39,source_N=sum(r['source_N'] for r in rows),GT_geometry_read=False,files=[dict(path=str(TASK/'run'/r['id']/'MEASUREMENT.json'),sha256=sha(TASK/'run'/r['id']/'MEASUREMENT.json')) for r in rows],policy='all frozen trusted HERO sources; replay 003 registration; no new optimization; group maximum independent of GT'))

def export_gt(mapping):
 cached=mapping.get('cache');existing=PREV/'gt_exports'/mapping['group']/'CACHE.json'
 if existing.exists():cached=read(existing)
 if cached:
  original=cached.get('original_blend',{})
  original_hash=cached.get('original_blend_sha256') or (original.get('sha256') if isinstance(original,dict) else None)
  candidates={c['sha256'] for c in mapping['blend_candidates']}
  if candidates and original_hash not in candidates:cached=None
 if cached:
  checked(cached['mesh_path'],cached['sha256']);return cached
 sys.path.insert(0,str(PREV/'code'));import gt_export
 gt_export.TASK=TASK
 return gt_export.ensure_gt(mapping)

def writecsv(path,rows):
 with Path(path).open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)

def evaluate():
 freeze=read(TASK/'PREDICTION_FREEZE.json');assert len(freeze['files'])==65
 measurements=[read(checked(f['path'],f['sha256'])) for f in freeze['files']]
 for r in measurements:
  checked(TASK/'run'/r['id']/'SOURCES.json',r['source_receipt_sha256'])
  if r.get('registered_mesh'):checked(r['registered_mesh']['path'],r['registered_mesh']['sha256'])
 selection=read(TASK/'SELECTED_HEIGHTS.json')
 for a in read(TASK/'HEIGHT_SELECTION_FREEZE.json')['files']:checked(a['path'],a['sha256'])
 mapping=read(PREV/'GT_IDENTITY_MAP.json');gts={};cachebyhash={}
 for m in mapping:
  try:
   cache=export_gt(m);z=np.load(cache['mesh_path']);V=z['V'];F=z['F'] if 'F' in z else z['F_solid'];used=np.unique(F);height=float(np.ptp(V[used,2]));assert height>0
   gts[m['group']]=dict(status='ORIGINAL_BLENDER_MM',height_mm=height,z_min_mm=float(V[used,2].min()),z_max_mm=float(V[used,2].max()),mesh=cache,identity=m)
  except Exception as exc:
   gts[m['group']]=dict(status='NOT_EVALUABLE_GT',height_mm=None,error=repr(exc),identity=m);traceback.print_exc()
  print('GT',m['group'],gts[m['group']]['height_mm'],flush=True)
 save(TASK/'GT_HEIGHTS.json',gts)
 def entry(r):
  gt=gts[r['group']];selected=selection[r['id']];h=selected['height_mm'];g=gt['height_mm'];err=h-g if h is not None and g is not None else None
  return dict(group=r['group'],display_group=gt['identity']['DXY_row']['display_group'],configuration=r['configuration'],height_mm=h,retained_min_height_mm=selected['retained_min_height_mm'],retained_max_height_mm=selected['retained_max_height_mm'],raw_span_mm=selected['raw_span_mm'],below_base_point_N=selected['below_base_point_N'],retained_below_base_point_N=selected['retained_below_base_point_N'],raw_max_height_mm=selected['raw_max_height_mm'],p99_height_mm=selected['p99_height_mm'],distribution_gap_mm=selected['distribution_gap_mm'],point_N=selected['point_N'],removed_point_N=selected['removed_point_N'],removed_fraction=selected['removed_fraction'],height_method=selected['height_method'],GT_height_mm=g,error_mm=err,absolute_error_mm=abs(err) if err is not None else None,relative_error_percent=100*err/g if err is not None else None,status=r['status'],GT_status=gt['status'],source_N=r['source_N'],highest_source_id=r.get('highest_source_id',''),base_original_status=r['base'].get('original_002_status','UNOBSERVABLE'),configuration_count=1,available_configuration_count=int(h is not None))
 configs=[entry(r) for r in measurements];groups=[]
 for g in sorted(gts):
  rr=[r for r in configs if r['group']==g];valid=[r for r in rr if r['height_mm'] is not None];best=copy.deepcopy(max(valid,key=lambda r:r['height_mm']) if valid else rr[0]);best.update(configuration_count=len(rr),available_configuration_count=len(valid))
  if not valid:best['configuration']='NONE'
  groups.append(best)
 writecsv(TASK/'CONFIGURATION_HEIGHT_COMPARISON.csv',configs);writecsv(TASK/'GROUP_HEIGHT_COMPARISON.csv',groups)
 def stats(rows):
  rr=[r for r in rows if r['error_mm'] is not None];e=np.array([r['error_mm'] for r in rr]);p=np.array([r['relative_error_percent'] for r in rr]);return dict(N=len(rr),mean_error_mm=float(e.mean()) if len(e) else None,MAE_mm=float(abs(e).mean()) if len(e) else None,median_absolute_error_mm=float(np.median(abs(e))) if len(e) else None,RMSE_mm=float(np.sqrt(np.mean(e**2))) if len(e) else None,MAPE_percent=float(abs(p).mean()) if len(e) else None,median_absolute_percentage_error_percent=float(np.median(abs(p))) if len(e) else None,mean_signed_percentage_error_percent=float(p.mean()) if len(e) else None,median_signed_percentage_error_percent=float(np.median(p)) if len(e) else None)
 save(TASK/'SUMMARY.json',dict(group_N=len(groups),configuration_N=len(configs),group_status_counts={s:sum(r['status']==s for r in groups) for s in sorted({r['status'] for r in groups})},all_available_group_diagnostic=stats(groups),supported_base_group_only=stats([r for r in groups if r['status']=='SUPPORTED_BASE']),all_available_config_diagnostic=stats(configs),height_rule='Full retained height span along the base normal: maximum minus minimum including points on both sides; same >0.3 mm gap / <=1% sparse-cluster exclusion; independent of base offset',GT_rule='original Blender evaluated world coordinates converted to mm; max(Z)-min(Z); no registration, scaling, or nominal-height substitution',group_rule='maximum available final configuration height, using only frozen HERO heights; no unqualified cross-video 3D merge',filtered_configuration_N=sum(x['removed_point_N']>0 for x in selection.values()),excluded_point_N=sum(x['removed_point_N'] for x in selection.values()),height_changed_configuration_N=sum(x['height_mm'] is not None and x['height_mm']!=x['raw_span_mm'] for x in selection.values())))

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('stage',choices=['predict','evaluate']);a=p.parse_args();globals()[a.stage]()
