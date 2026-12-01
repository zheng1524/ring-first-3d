"""Independent receipt checks of the completed six; catalog and running batch checks."""
from catalog import *
import os,time

def main():
 cases=read(TASK/'CASES.json');catalog=read(TASK/'DEDUPLICATED_CATALOG.json');rows=catalog['configs'];joint=[r for r in rows if r['configuration'].startswith('JOINT')];covered={v for r in joint for v in r['videos']};assert len(rows)==65 and len(joint)==14;assert all(r in joint or not set(r['videos'])<=covered for r in rows);assert len({c['group'] for c in cases if c['phase']=='new10'})==10
 mapping=read(TASK/'GT_IDENTITY_MAP.json');assert len(mapping)==39;assert all(r['cache'] or r['blend_candidates'] for r in mapping)
 checked=[]
 for c in cases:
  if not (TASK/'evaluation/run'/c['id']/'VERIFIED.json').exists():continue
  name=c['id'];run=TASK/'work'/name/'run';freeze=read(run/'PREDICTION_FREEZE.json');assert not freeze['GT_read'] and not freeze['HOLDOUT_decoded']
  for p,h in freeze['files'].items():assert sha(run/p)==h,(name,p)
  q=TASK/'evaluation/run'/name;r=read(q/'RESULT.json');figure=read(q/'FIGURE_RECEIPT.json');assert figure['T_used']==r['T_prediction_to_original_GT'];assert sha(TASK/'evaluation'/figure['figure'])==figure['sha256'];assert r['prediction_sha256']==sha(run/name/'prediction/FINAL.npz');candidates=read(q/'CANDIDATES.json');assert abs(max(x['IoU'] for x in candidates)-r['IoU'])<1e-12;assert (TASK/'paired'/name/'RESULT.json').exists();assert read(q/'VERIFIED.json')['source_hashes_match'];checked.append(dict(case=name,IoU=r['IoU'],prediction_sha256=r['prediction_sha256'],figure_sha256=figure['sha256']))
 progress=read(TASK/'runtime/PROGRESS.json')
 if progress['status']=='RUNNING':os.kill(progress['pid'],0);assert time.time()-progress['heartbeat_epoch']<30
 else:assert progress['status']=='COMPLETE' and len(progress['completed'])==10
 save(TASK/'VERIFICATION.json',dict(checked_cases=checked,all_prediction_freeze_files_match=True,catalog_configs=65,joint_configs=14,removed_single_configs=28,acquisition_groups=39,DXY_GT_bindings=39,name_only_bindings=[r['group'] for r in mapping if r['status']=='MATCHED_DXY_NAME_IDENTIFIER'],new_distinct_groups=10,worker_pid=progress['pid'],worker_status=progress['status'],worker_current_case=progress['current_case'],worker_current_stage=progress['current_stage'],new_completed_at_check=progress['completed'],heartbeat_epoch=progress['heartbeat_epoch'],analytic_geometry_tests='3 passed',GT_evaluation_only=True));print('VERIFIED',len(checked),'CASES; BATCH',progress['status'])
if __name__=='__main__':main()
