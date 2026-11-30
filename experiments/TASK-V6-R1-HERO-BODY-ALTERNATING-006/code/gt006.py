"""Use frozen 005 shape evaluator without copying the implementation."""
from bootstrap006 import *
from freeze006 import verify
import gt005 as driver

def main():
 verify()
 oldmanifest=read(FROZEN005/'evidence/GT_MANIFEST.json')
 manifest=dict(oldmanifest,prediction_freeze_sha256=sha(T6/'PREDICTION_FREEZE.json'))
 save(T6/'evidence/GT_MANIFEST.json',manifest)
 # Old driver reports evaluator hash at local code path. Reuse exact source
 # through a symlink, not a second implementation.
 p=T6/'code/gt_shape005.py'
 if not p.exists():p.symlink_to(Path('../../TASK-V6-R1-HERO-BODY-ALTERNATING-PILOT-005/code/gt_shape005.py'))
 driver.main()
 from gt_shape005 import evaluate_shape,shape_metrics
 from freeze005 import table
 cfg=CFG['GT_registration'];entries={x['group']:x for x in manifest['entries']};rows=[]
 for record in read(T6/'FINAL_INPUTS.json'):
  out=Path(record['final']['path']).parent;score=read(out/'GT_SHAPE.json');entry=entries[record['group']]
  if record['refinement_accepted']:
   gt=driver.load_gt(entry);pred=dict(np.load(record['final']['path']));r=evaluate_shape(pred,gt,volume_comparable=entry.get('volume_comparable',False),samples=cfg['surface_samples'],iterations=cfg['iterations'],seed=5005)
   T0=np.asarray(score['states']['P0']['T']);r['fixed_P0']=dict(T=T0,metrics=shape_metrics(pred,gt,T0,samples=cfg['surface_samples'],seed=5005,volume_comparable=entry.get('volume_comparable',False)))
   score['states']['REFINED']=r;score['final_prediction']=record['final'];save(out/'GT_SHAPE.json',score)
   print('GT_REFINED',record['group'],record['configuration'],r['independent']['symmetric_mean_mm'],flush=True)
  finalstate='REFINED'if record['refinement_accepted']else'P2'
  for state in ['P0',finalstate]:
   x=score['states'].get(state);row=dict(group=record['group'],configuration=record['configuration'],state=state,GT_status=score['status'])
   if x:
    m=x['independent'];row.update(mean_mm=m['symmetric_mean_mm'],median_mm=m['symmetric_median_mm'],P95_mm=m['symmetric_p95_mm'],Fscore05=m['thresholds']['0.5']['F_score'],GTcoverage05=m['thresholds']['0.5']['GT_coverage'],fixedP0_mean_mm=x['fixed_P0']['metrics']['symmetric_mean_mm'],fixedP0_P95_mm=x['fixed_P0']['metrics']['symmetric_p95_mm'],volume_status=m['volume']['status'])
   rows.append(row)
 table(T6/'evidence/GT_FINAL.csv',rows);verify()
 save(T6/'evidence/GT_EVALUATION_RECEIPT006.json',dict(prediction_freeze_sha256=sha(T6/'PREDICTION_FREEZE.json'),files=[asset(p)for p in sorted((T6/'runs/results').glob('*/*/GT_SHAPE.json'))],pose_scope='independent rigid scale1 shape evaluation only'))
if __name__=='__main__':main()
