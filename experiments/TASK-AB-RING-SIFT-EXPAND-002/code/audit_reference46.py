"""Reconstruct the task's 46-key archived-target check; no new selection by outcome.

The mentioned CSV attachments were not present locally. This is an explicitly
labeled reconstruction from frozen case FRAMES and original B-video identity.
"""
import argparse,csv,hashlib,json
import numpy as np
from pathlib import Path
TASK=Path(__file__).resolve().parents[1]
ROOT=TASK.parents[1]
OLD_MANIFEST=ROOT/'experiments/TASK-AB-RING-HERO-001/provenance/FROZEN_INPUTS.json'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def save(p,x):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,indent=2,ensure_ascii=False,allow_nan=False)+'\n')

def reconstruct_keys():
 pairs_path=TASK/'provenance/PAIRS.json';guard=read(TASK/'provenance/FROZEN_COMPLETE.json')
 assert sha(pairs_path)==guard['artifacts']['PAIRS.json'],'FROZEN_PAIRS_DRIFT'
 pairs=read(pairs_path);by={}
 for p in pairs:
  k=(p['A_source_id'],p['B_video'],int(p['B_raw']))
  assert k not in by,'DUPLICATE_DIRECTED_PAIR_KEY';by[k]=p
 rows=[];sources={str(OLD_MANIFEST):sha(OLD_MANIFEST)}
 for case in read(OLD_MANIFEST)['cases']:
  frames_path=Path(case['folder'])/'FRAMES.json';digest=sha(frames_path)
  assert digest==case['hashes'][str(frames_path)],'ARCHIVED_FRAMES_DRIFT';sources[str(frames_path)]=digest
  for f in read(frames_path):
   raw=int(f['id'].rsplit('_',1)[1]);video=f['case']
   if video!=case['B']['video']:continue
   if video==case['A']['video'] and raw==case['A']['target_raw']:continue
   key=(case['A']['source_id'],video,raw);p=by[key]
   rows.append(dict(case=case['case'],pair_id=p['pair_id'],graph_id=p['graph_id'],A_source_id=key[0],A_video=p['A_video'],A_raw=p['A_raw'],B_video=video,B_raw=raw,historical_pair=bool(p['historical_pair']),source_frames=str(frames_path)))
 assert len(rows)==46,'RECONSTRUCTED_REFERENCE_DENOMINATOR_NOT_46'
 assert sum(r['historical_pair'] for r in rows)==5
 return dict(status='RECONSTRUCTED_ARCHIVED_SUBSET_NOT_CSV_BYTE_COMPARISON',rule='For each original case, archived FRAMES restricted to original B video, excluding original A itself; source identity and pair keys verified against full frozen manifest.',CSV_files_available=False,task_expected=dict(pairs=46,metric=24,new_B=41,new_B_metric=22),source_hashes=sources,pairs_manifest_sha256=sha(pairs_path),rows=rows)

def main():
 p=argparse.ArgumentParser();p.add_argument('--freeze-only',action='store_true');a=p.parse_args();target=TASK/'provenance/REFERENCE46_RECONSTRUCTED.json';manifest=reconstruct_keys()
 if a.freeze_only:
  save(target,manifest);print('REFERENCE46_KEYS_FROZEN',len(manifest['rows']));return
 assert read(target)==manifest,'RECONSTRUCTED_REFERENCE_KEYS_DRIFT'
 pose_path=TASK/'metrics/PAIR_POSES.json';poses={r['pair_id']:r for r in read(pose_path)};rows=[]
 for row in manifest['rows']:
  pose=poses[row['pair_id']];rows.append(dict(row,registered_pair=pose['registered_pair'],geometric_pair=pose['geometric_pair'],scale_valid=pose['scale_valid'],reason=pose['reason']))
 counts=dict(pairs=len(rows),metric=sum(r['scale_valid'] for r in rows),new_B=sum(not r['historical_pair'] for r in rows),new_B_metric=sum(r['scale_valid'] and not r['historical_pair'] for r in rows))
 result=dict(status=manifest['status'],counts=counts,expected=manifest['task_expected'],aggregate_matches_task=counts==manifest['task_expected'],key_comparison_to_supplied_CSV='NOT_EVALUABLE_ATTACHMENT_NOT_PRESENT',reference_manifest_sha256=sha(target),pair_poses_sha256=sha(pose_path),by_case={c:dict(pairs=sum(r['case']==c for r in rows),metric=sum(r['case']==c and r['scale_valid'] for r in rows)) for c in sorted({r['case'] for r in rows})},rows=rows)
 save(TASK/'metrics/REFERENCE46_AUDIT.json',result)
 with (TASK/'metrics/REFERENCE46_AUDIT.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
 graph_regression=[]
 for row in manifest['rows']:
  if not row['historical_pair']:continue
  case=row['case'];current=poses[row['pair_id']];baseline_dir=TASK/'local_results/regression001/local_results/poses'/case
  baseline=read(baseline_dir/'RESULT.json');new_dir=TASK/'local_results/graphs'/row['graph_id']
  x=np.load(baseline_dir/'RAW_UNSCALED.npz');y=np.load(new_dir/'RAW_UNSCALED.npz')
  checks=dict(status=current['metric_pose_status']==baseline['status'],reason=current['reason']==baseline['reason'],metric_pose=current['B_c2w_in_A_mm']==baseline['B_c2w_in_A_mm'],raw_arrays_exact=all(np.array_equal(x[k],y[k],equal_nan=True) for k in x.files))
  graph_regression.append(dict(case=case,graph_id=row['graph_id'],checks=checks,all_exact=all(checks.values())))
 save(TASK/'metrics/BATCH_ORIGINAL5_GRAPH_REGRESSION.json',graph_regression)
 assert len(graph_regression)==5 and all(r['all_exact'] for r in graph_regression),'BATCH_ORIGINAL_FIVE_GRAPH_REGRESSION_FAILED'
 print('REFERENCE46',counts,'aggregate_match',result['aggregate_matches_task'],'original5_graphs_exact',len(graph_regression))
if __name__=='__main__':main()
