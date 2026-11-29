"""Post-freeze driver. Reads only independently verified per-polyp GT assets."""
from context005 import *
from gt_shape005 import evaluate_shape,shape_metrics
from freeze005 import table
import argparse,datetime

def verify_freeze():
 freeze=read(T5/'PREDICTION_FREEZE.json')
 for a in freeze['files']:asset(a['path'],a['sha256'])
 assert freeze['GT_accessed'] is False
 return freeze

def load_gt(entry):
 p=Path(entry['mesh_path']);asset(p,entry['sha256'])
 if p.suffix=='.npz':g=dict(np.load(p));g=dict(V=g['V'],F=g['F'])
 else:
  m=trimesh.load(p,process=False);assert isinstance(m,trimesh.Trimesh);g=dict(V=np.asarray(m.vertices),F=np.asarray(m.faces))
 g['V']=np.asarray(g['V'])*float(entry['unit_factor_to_mm']);assert np.isfinite(g['V']).all()
 if entry.get('material_face_ids_path'):
  a=entry['material_face_ids_path'];g['F_material']=g['F'][np.load(a)]
 return g

def main():
 pa=argparse.ArgumentParser();pa.add_argument('--group');args=pa.parse_args();freeze=verify_freeze();manifest=read(T5/'evidence/GT_MANIFEST.json');assert manifest['prediction_freeze_sha256']==sha(T5/'PREDICTION_FREEZE.json');entries={e['group']:e for e in manifest['entries']};cfg=read(T5/'config.json')['GT_registration'];memo={}
 for result in sorted((T5/'runs/results').glob('*/*/RESULT.json')):
  r=read(result);group=r['group'];folder=result.parent
  if args.group and group!=args.group:continue
  out=folder/'GT_SHAPE.json'
  if out.exists():continue
  entry=entries[group];info=dict(group=group,configuration=folder.name,prediction_status=r['status'],prediction_freeze_sha256=sha(T5/'PREDICTION_FREEZE.json'),GT_identity=entry,driver_sha256=sha(__file__),evaluator_sha256=sha(T5/'code/gt_shape005.py'),states={},prediction_changed=False,pose_scope='independent per-state scale-one shape alignment only; not video/Ring absolute pose')
  if not entry['status'].startswith('VERIFIED'):
   info['status']='NO_VERIFIED_3D_GT';save(out,info);continue
  gt=load_gt(entry);T0=None
  for state in ['P0','P1','P2']:
   pred=dict(np.load(folder/(state+'.npz')));digest=hashlib.sha256(np.ascontiguousarray(pred['V']).tobytes()+np.ascontiguousarray(pred['F']).tobytes()+entry['sha256'].encode()).hexdigest();cache=memo.get(digest)
   if cache is None:
    score=evaluate_shape(pred,gt,volume_comparable=entry.get('volume_comparable',False),samples=cfg['surface_samples'],iterations=cfg['iterations'],seed=5005);memo[digest]=score
   else:score=dict(cache,identical_mesh_cache=True)
   if state=='P0':T0=np.asarray(score['T'])
   score=dict(score,fixed_P0=dict(T=T0,metrics=shape_metrics(pred,gt,T0,samples=cfg['surface_samples'],seed=5005,volume_comparable=entry.get('volume_comparable',False))))
   info['states'][state]=score;print('GT',group,folder.name,state,round(score['independent']['symmetric_mean_mm'],5),flush=True)
  info['status']='EVALUATED_ALIGNED_SHAPE';save(out,info)
 verify_freeze();rows=[]
 for p in sorted((T5/'runs/results').glob('*/*/GT_SHAPE.json')):
  r=read(p)
  for state in ['P0','P1','P2']:
   x=r['states'].get(state);row=dict(group=r['group'],configuration=r['configuration'],state=state,prediction_status=r['prediction_status'],GT_status=r['status'])
   if x:
    a=x['independent'];b=x['fixed_P0']['metrics'];row.update(symmetric_median_mm=a['symmetric_median_mm'],symmetric_mean_mm=a['symmetric_mean_mm'],symmetric_P95_mm=a['symmetric_p95_mm'],pred_to_GT_P95_mm=a['pred_to_GT']['p95_mm'],GT_to_pred_P95_mm=a['GT_to_pred']['p95_mm'],Fscore_05mm=a['thresholds']['0.5']['F_score'],GT_coverage_05mm=a['thresholds']['0.5']['GT_coverage'],fixedP0_mean_mm=b['symmetric_mean_mm'],fixedP0_P95_mm=b['symmetric_p95_mm'],volume_status=a['volume']['status'],volume_ratio=a['volume'].get('volume_ratio'),IoU_32cube=a['volume'].get('IoU_32cube'))
   rows.append(row)
 table(T5/'evidence/GT_SHAPE.csv',rows)
 save(T5/'evidence/GT_EVALUATION_RECEIPT.json',dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),prediction_files_reverified=len(freeze['files']),prediction_freeze_sha256=sha(T5/'PREDICTION_FREEZE.json'),files=[asset(p)for p in sorted((T5/'runs/results').glob('*/*/GT_SHAPE.json'))]))
if __name__=='__main__':main()
