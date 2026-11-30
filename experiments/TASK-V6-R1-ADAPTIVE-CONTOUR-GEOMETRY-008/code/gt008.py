"""Post-freeze008 GT identity and shape evaluation, reusing frozen005 kernels.

Import is file-free. Mainline predictions, cameras and observations are never
written. Do not execute this driver before the parent confirms prediction freeze.
GT-native-mm geometry stays fixed across states and viewports; only the existing
scale-one rigid evaluator may align a frozen prediction for shape scoring.
"""
from pathlib import Path
import argparse,csv,datetime,hashlib,json,re,shutil,sys
import numpy as np

TASK=Path(__file__).resolve().parents[1]

def sha(path):
 h=hashlib.sha256()
 with Path(path).open('rb')as stream:
  for block in iter(lambda:stream.read(8*1024*1024),b''):h.update(block)
 return h.hexdigest()

def read(path):return json.loads(Path(path).read_text())
def clean(x):
 if isinstance(x,dict):return {str(k):clean(v)for k,v in x.items()}
 if isinstance(x,(list,tuple)):return [clean(v)for v in x]
 if isinstance(x,np.ndarray):return x.tolist()
 if isinstance(x,np.generic):return x.item()
 return x

def save(path,value):
 p=Path(path);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(clean(value),ensure_ascii=False,indent=2,allow_nan=False)+'\n')

def asset(path,expected=None):
 p=Path(path).resolve();h=sha(p)
 if expected is not None:assert h==expected,'ASSET_HASH_CHANGED:'+str(p)
 return dict(path=str(p),sha256=h,bytes=p.stat().st_size)

def verify_freeze(task=TASK):
 """No GT metadata is touched until this succeeds, including every frozen hash."""
 task=Path(task);freeze=read(task/'PREDICTION_FREEZE.json');assert freeze['GT_accessed']is False,'PREDICTION_NOT_GT_BLIND'
 for row in freeze['files']:asset(row['path'],row['sha256'])
 return freeze

def physical_identity(group):
 """User-declared identity rule for evaluation only: Ring/refY are conditions.
 This never selects scientific algorithms, hyperparameters or geometry rights.
 """
 return re.sub(r'_closed_R(?:5|10)_(?:single|double)_refY(?:_\d+)?$','',group)

def _backup_original(entry,task=TASK,max_bytes=128*1024*1024):
 source=entry['original_blend'];ident=asset(source['path'],source['sha256']);p=Path(ident['path'])
 assert p.suffix.lower()=='.blend','ORIGINAL_AUTHOR_BLEND_REQUIRED'
 if ident['bytes']>max_bytes:return dict(status='ORIGINAL_PRESERVED_LARGE_FILE_NOT_DUPLICATED',original=ident,max_backup_bytes=max_bytes)
 target=Path(task)/'evidence/gt_original008/source_blends'/ident['sha256']/(p.name)
 target.parent.mkdir(parents=True,exist_ok=True)
 if not target.exists():shutil.copy2(p,target)
 backup=asset(target,ident['sha256']);return dict(status='CONTENT_ADDRESSED_LOCAL_BACKUP',original=ident,backup=backup)

def prepare_manifest(audit_path,task=TASK):
 freeze=verify_freeze(task);task=Path(task);out=task/'evidence/GT_MANIFEST.json';assert not out.exists(),'IMMUTABLE_MANIFEST_ALREADY_EXISTS'
 audit=read(audit_path);entries=audit['entries']if isinstance(audit,dict)else audit
 cases=read(task/'CASES.json');groups={c['group']for c in cases['cases']};bygroup={e['group']:dict(e)for e in entries};assert groups==set(bygroup),'ALL_PHYSICAL_GROUPS_REQUIRE_EXPLICIT_GT_STATUS'
 identities={};prepared=[]
 for group in sorted(groups):
  entry=bygroup[group];entry['physical_identity']=physical_identity(group)
  if entry['status'].startswith('VERIFIED'):
   for key in ('mesh_path','sha256','unit_factor_to_mm','original_blend','DXY_evidence','unit_evidence'):assert entry.get(key),'MISSING_GT_IDENTITY_EVIDENCE:'+key
   assert float(entry['unit_factor_to_mm'])>0 and np.isfinite(entry['unit_factor_to_mm'])
   asset(entry['mesh_path'],entry['sha256'])
   if entry.get('material_face_ids_path'):asset(entry['material_face_ids_path'],entry['material_face_ids_sha256'])
   for evidence in entry['DXY_evidence']:asset(evidence['path'],evidence['sha256'])
   entry['original_protection']=_backup_original(entry,task);blendhash=entry['original_blend']['sha256'];pid=entry['physical_identity']
   assert pid not in identities or identities[pid]==blendhash,'SAME_NAMED_CROSS_RING_ORIGINAL_MODEL_MISMATCH'
   identities[pid]=blendhash
   # Unknown author cap labels never become an implicitly comparable solid.
   entry['volume_comparable']=bool(entry.get('volume_comparable',False)and entry.get('cap_semantics_verified',False))
  else:
   assert entry['status']=='NO_VERIFIED_3D_GT'and entry.get('missing_assets'),'EXPLICIT_MISSING_ORIGINAL_ASSET_REQUIRED'
  prepared.append(entry)
 result=dict(schema='008_DXY_verified_original_Blender_GT',prediction_freeze_sha256=sha(task/'PREDICTION_FREEZE.json'),UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),prediction_selection_used_GT=False,entries=prepared,identity_audit=asset(audit_path),same_named_cross_ring_identity='Ring size and single/double refY do not create a new physical specimen; authoritative DXY linkage and original file hashes required',physical_group_denominator=len(groups))
 save(out,result);verify_freeze(task);return result

def local_geometry(pred,gt,T):
 """Shared GT-native center XZ/YZ actual triangle-plane intersections and height.
 Height is native-Z extent, explicitly not an inferred anatomical stalk length.
 """
 import trimesh
 M=np.asarray(T);V=np.asarray(pred['V'])@M[:3,:3].T+M[:3,3];F=np.asarray(pred['F']);G=np.asarray(gt['V']);H=np.asarray(gt.get('F_material',gt['F']));used=np.unique(H);pu=np.unique(F);origin=(G[used].min(0)+G[used].max(0))/2
 p=trimesh.Trimesh(V,F,process=False);g=trimesh.Trimesh(G,H,process=False);sections={}
 for name,normal in [('XZ',np.array([0.,1.,0.])),('YZ',np.array([1.,0.,0.]))]:
  ps=trimesh.intersections.mesh_plane(p,normal,origin);gs=trimesh.intersections.mesh_plane(g,normal,origin)
  sections[name]=dict(origin_GT_native_mm=origin,normal_GT_native=normal,prediction_segments_mm=ps,GT_segments_mm=gs,prediction_segment_N=len(ps),GT_segment_N=len(gs),prediction_section_Z_extent_mm=float(np.ptp(ps[:,:,2]))if len(ps)else None,GT_section_Z_extent_mm=float(np.ptp(gs[:,:,2]))if len(gs)else None,status='EVALUABLE'if len(ps)and len(gs)else'NOT_EVALUABLE_MISSING_SECTION')
 return dict(prediction_height_GT_native_Z_mm=float(np.ptp(V[pu,2])),GT_height_native_Z_mm=float(np.ptp(G[used,2])),height_scope='Referenced material vertices projected on original Blender native Z; no anatomical-axis inference',sections=sections)

def _runtime():
 # These imported scientific kernels read no GT. bootstrap redirects historical
 # adapters to008 output paths without modifying their protected source files.
 import bootstrap008
 from gt_shape005 import evaluate_shape,shape_metrics
 from gt005 import load_gt
 return evaluate_shape,shape_metrics,load_gt

def metric_row(info,state):
 out=dict(group=info['group'],physical_identity=physical_identity(info['group']),configuration=info['configuration'],state=state,prediction_status=info['prediction_status'],GT_status=info['status']);score=info['states'].get(state)
 if score is None:return out
 for label,metrics in [('independent',score['independent']),('fixed_P0',score['fixed_P0']['metrics'])]:
  for direction in ('pred_to_GT','GT_to_pred'):
   for metric in ('mean_mm','p95_mm'):out[label+'_'+direction+'_'+metric]=metrics[direction][metric]
  for key in ('symmetric_mean_mm','symmetric_median_mm','symmetric_p95_mm'):out[label+'_'+key]=metrics[key]
  for threshold in ('0.25','0.5','1.0'):
   for key in ('GT_coverage','prediction_precision','F_score'):out[label+'_'+key+'_'+threshold+'mm']=metrics['thresholds'][threshold][key]
  out[label+'_volume_status']=metrics['volume']['status']
 out['height_independent_mm']=score['local_geometry']['independent']['prediction_height_GT_native_Z_mm'];out['height_fixed_P0_mm']=score['local_geometry']['fixed_P0']['prediction_height_GT_native_Z_mm'];out['GT_height_native_mm']=score['local_geometry']['independent']['GT_height_native_Z_mm']
 return out

def evaluate(group_filter=None,task=TASK):
 task=Path(task);freeze=verify_freeze(task);freeze_sha=sha(task/'PREDICTION_FREEZE.json');frozen={str(Path(x['path']).resolve()):x['sha256']for x in freeze['files']};manifest=read(task/'evidence/GT_MANIFEST.json');assert manifest['prediction_freeze_sha256']==freeze_sha
 entries={e['group']:e for e in manifest['entries']};cfg=read(task/'config.json')['GT_registration'];assert cfg['surface_samples']==6000 and cfg['iterations']==60 and cfg['initial_rotations']==24,'FROZEN005_EVALUATION_BUDGET_CHANGED'
 evaluate_shape,shape_metrics,load_gt=_runtime();memo={};outputs=[]
 for rp in sorted((task/'runs/results').glob('*/*/RESULT.json')):
  result=read(rp);group=result['group'];folder=rp.parent
  if group_filter and group_filter!=group:continue
  entry=entries[group];path=folder/'GT_SHAPE.json'
  if entry['status'].startswith('VERIFIED'):
   asset(entry['mesh_path'],entry['sha256']);asset(entry['original_blend']['path'],entry['original_blend']['sha256'])
   if entry.get('material_face_ids_path'):asset(entry['material_face_ids_path'],entry['material_face_ids_sha256'])
  for state in ('P0','P2'):
   p=folder/(state+'.npz');assert str(p.resolve())in frozen,'UNFROZEN_PREDICTION:'+str(p);asset(p,frozen[str(p.resolve())])
  if path.exists():
   prior=read(path);assert prior['prediction_freeze_sha256']==freeze_sha and prior['GT_identity']==entry,'STALE_GT_RESULT';outputs.append(path);continue
  info=dict(group=group,configuration=folder.name,prediction_status=result['status'],prediction_freeze_sha256=freeze_sha,GT_identity=entry,driver_sha256=sha(__file__),evaluator_sha256=sha(task.parent/'TASK-V6-R1-HERO-BODY-ALTERNATING-PILOT-005/code/gt_shape005.py'),prediction_changed=False,pose_scope='Independent per-state SE(3), fixed scale1; fixed P0 alignment also reported; not deployment/video/Ring pose accuracy',states={})
  if not entry['status'].startswith('VERIFIED'):
   info['status']='NO_VERIFIED_3D_GT';save(path,info);outputs.append(path);continue
  gt=load_gt(entry);GT_F=np.asarray(gt.get('F_material',gt['F']));gtout=folder/'GT_ALIGNED.npz';np.savez_compressed(gtout,GT_V_mm=np.asarray(gt['V']),GT_F_material=GT_F,coordinate_frame=np.asarray('ORIGINAL_BLENDER_NATIVE_MM'),unit_scale=np.asarray(1.),GT_mesh_sha256=np.asarray(entry['sha256']))
  T0=None
  for state in ('P0','P2'):
   pred=dict(np.load(folder/(state+'.npz')));digest=hashlib.sha256(np.ascontiguousarray(pred['V']).tobytes()+np.ascontiguousarray(pred['F']).tobytes()+entry['sha256'].encode()).hexdigest()
   if digest not in memo:memo[digest]=evaluate_shape(pred,gt,volume_comparable=entry.get('volume_comparable',False),samples=6000,iterations=60,seed=5005)
   score=dict(memo[digest])
   if state=='P0':T0=np.asarray(score['T'])
   score['fixed_P0']=dict(T=T0,metrics=shape_metrics(pred,gt,T0,samples=6000,seed=5005,volume_comparable=entry.get('volume_comparable',False)))
   score['local_geometry']=dict(independent=local_geometry(pred,gt,score['T']),fixed_P0=local_geometry(pred,gt,T0));info['states'][state]=score
   print('GT008',group,folder.name,state,score['independent']['symmetric_mean_mm'],flush=True)
  info['status']='EVALUATED_ALIGNED_SHAPE';info['GT_native_mesh']=asset(gtout);info['gt_export']=info['GT_native_mesh'];save(path,info);outputs.append(path)
 verify_freeze(task)
 # Disjoint group workers own only per-configuration outputs. A single default
 # invocation aggregates their cached results after every worker has exited.
 if group_filter:return outputs
 rows=[]
 for p in sorted((task/'runs/results').glob('*/*/GT_SHAPE.json')):
  info=read(p);assert info['prediction_freeze_sha256']==freeze_sha
  rows.extend(metric_row(info,s)for s in ('P0','P2'))
 table=task/'evidence/GT_SHAPE008.csv';keys=sorted(set().union(*(x.keys()for x in rows)))if rows else []
 with table.open('w')as f:
  writer=csv.DictWriter(f,keys);writer.writeheader();writer.writerows(rows)
 save(task/'evidence/GT_EVALUATION_RECEIPT008.json',dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),prediction_freeze_sha256=freeze_sha,manifest=asset(task/'evidence/GT_MANIFEST.json'),files=[asset(p)for p in outputs],prediction_files_reverified=len(freeze['files']),volume_rule='NOT_EVALUABLE_CAP_SEMANTICS unless explicit comparable cap evidence',prediction_selection_used_GT=False))

def same_p0(current,reference):
 fields=('V','F','F_solid','b');mismatch=[];hashes={}
 for key in fields:
  if key not in current or key not in reference:mismatch.append(key);continue
  a=np.asarray(current[key]);b=np.asarray(reference[key]);equal=a.dtype==b.dtype and a.shape==b.shape and np.array_equal(a,b)
  if not equal:mismatch.append(key)
  hashes[key]=dict(current_sha256=hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest(),reference_sha256=hashlib.sha256(np.ascontiguousarray(b).tobytes()).hexdigest(),dtype=str(a.dtype),shape=list(a.shape),identical=bool(equal))
 return dict(identical=not mismatch,mismatched_fields=mismatch,fields=hashes)

def compare007(group_filter=None,task=TASK,reference=None):
 """All current MAIN configurations versus frozen007, using008 GT identity.
 Read-only historical predictions; every output stays under008. Even the old
 missing-GT conclusions are ignored: the newly audited original model controls.
 """
 task=Path(task);freeze=verify_freeze(task)
 reference=Path(reference)if reference else Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-R1-GROWTH-007/experiments/TASK-V6-R1-CONTOUR-SPARSE-HERO-GROWTH-007')
 oldfreeze=verify_freeze(reference);freeze_sha=sha(task/'PREDICTION_FREEZE.json');oldfreeze_sha=sha(reference/'PREDICTION_FREEZE.json')
 frozen={str(Path(x['path']).resolve()):x['sha256']for x in freeze['files']};oldfrozen={str(Path(x['path']).resolve()):x['sha256']for x in oldfreeze['files']}
 manifest=read(task/'evidence/GT_MANIFEST.json');assert manifest['prediction_freeze_sha256']==freeze_sha
 entries={e['group']:e for e in manifest['entries']};cfg=read(task/'config.json')['GT_registration'];assert(cfg['surface_samples'],cfg['iterations'],cfg['initial_rotations'])==(6000,60,24)
 evaluate_shape,shape_metrics,load_gt=_runtime();records=[];rows=[];memo={}
 for rp in sorted((task/'runs/results').glob('*/*/RESULT.json')):
  result=read(rp)
  if result.get('mode','MAIN')!='MAIN':continue
  group=result['group'];configuration=rp.parent.name
  if group_filter and group_filter!=group:continue
  current=rp.parent;old=reference/'runs/results'/group/configuration;record=dict(group=group,configuration=configuration,physical_identity=physical_identity(group),reference_directory=str(old),prediction_freeze_sha256=freeze_sha,reference_freeze_sha256=oldfreeze_sha,reference_read_only=True,states={})
  required=[(current/(name+'.npz'),frozen)for name in ('P0','P2')]+[(old/(name+'.npz'),oldfrozen)for name in ('P0','P2')]
  missing=[str(p)for p,index in required if not p.exists()or str(p.resolve())not in index]
  if missing:
   record.update(status='NOT_EVALUABLE_MISSING_FROZEN_REFERENCE',missing_assets=missing);records.append(record);rows.append(dict(group=group,configuration=configuration,status=record['status']));continue
  record['prediction_assets']=[asset(p,index[str(p.resolve())])for p,index in required]
  p0=dict(np.load(current/'P0.npz'));oldp0=dict(np.load(old/'P0.npz'));identity=same_p0(p0,oldp0);record['same_P0']=identity
  if not identity['identical']:
   record['status']='NOT_EVALUABLE_DIFFERENT_P0';records.append(record);rows.append(dict(group=group,configuration=configuration,status=record['status']));continue
  entry=entries[group];record['GT_identity']=entry
  if not entry['status'].startswith('VERIFIED'):
   record.update(status='NO_VERIFIED_3D_GT',missing_assets=entry.get('missing_assets',[]));records.append(record);rows.append(dict(group=group,configuration=configuration,status=record['status']));continue
  current_score=read(current/'GT_SHAPE.json');assert current_score['prediction_freeze_sha256']==freeze_sha and current_score['GT_identity']==entry,'CURRENT_SCORE_GT_OR_FREEZE_MISMATCH'
  gt=load_gt(entry);T0=np.asarray(current_score['states']['P0']['T']);record['current008_states']=current_score['states'];record['states']['P0']=current_score['states']['P0']
  pred=dict(np.load(old/'P2.npz'));digest=hashlib.sha256(np.ascontiguousarray(pred['V']).tobytes()+np.ascontiguousarray(pred['F']).tobytes()+entry['sha256'].encode()).hexdigest()
  if np.array_equal(pred['V'],p0['V'])and np.array_equal(pred['F'],p0['F']):score=dict(current_score['states']['P0'],identical_mesh_reused=True)
  else:
   if digest not in memo:memo[digest]=evaluate_shape(pred,gt,volume_comparable=entry.get('volume_comparable',False),samples=6000,iterations=60,seed=5005)
   score=dict(memo[digest])
  score['fixed_P0']=dict(T=T0,metrics=shape_metrics(pred,gt,T0,samples=6000,seed=5005,volume_comparable=entry.get('volume_comparable',False)));score['local_geometry']=dict(independent=local_geometry(pred,gt,score['T']),fixed_P0=local_geometry(pred,gt,T0));record['states']['P2']=score
  record.update(status='EVALUATED_SAME_P0_READONLY007',prediction_status=read(old/'RESULT.json')['status'],scope='Original007 P2 re-evaluated against008 audited original Blender; independent SE3 scale1 and shared008 P0 alignment; GT does not select any prediction')
  for method,states in [('READONLY007',record['states']),('CURRENT008',current_score['states'])]:
   info=dict(record,states=states)
   for state in ('P0','P2'):row=metric_row(info,state);row['method']=method;rows.append(row)
  records.append(record);print('COMPARE007_GT',group,configuration,score['independent']['symmetric_mean_mm'],flush=True)
 verify_freeze(task);verify_freeze(reference)
 output=task/'evidence/compare007_groups'/(group_filter+'.json')if group_filter else task/'evidence/COMPARE007_GT.json'
 save(output,dict(prediction_freeze_sha256=freeze_sha,reference_freeze_sha256=oldfreeze_sha,reference_directory=str(reference),GT_manifest=asset(task/'evidence/GT_MANIFEST.json'),records=records,configuration_denominator=len(records),same_start_configuration_N=sum(r.get('same_P0',{}).get('identical',False)for r in records),evaluated_configuration_N=sum(r['status']=='EVALUATED_SAME_P0_READONLY007'for r in records),reference_modified=False))
 keys=sorted(set().union(*(x.keys()for x in rows)))if rows else []
 with output.with_suffix('.csv').open('w')as f:
  writer=csv.DictWriter(f,keys);writer.writeheader();writer.writerows(rows)
 return records

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--prepare-manifest');parser.add_argument('--group');parser.add_argument('--compare007',action='store_true');parser.add_argument('--reference007');args=parser.parse_args()
 if args.prepare_manifest:prepare_manifest(args.prepare_manifest)
 elif args.compare007:compare007(args.group,reference=args.reference007)
 else:evaluate(args.group)

if __name__=='__main__':main()
