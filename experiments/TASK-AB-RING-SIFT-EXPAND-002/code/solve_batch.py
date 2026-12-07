"""Batch/path adapter around immutable TASK-001 RGB-only SfM functions.

The only scientific boundary added here is applying the existing conditional
A-video scale rule separately for each preregistered target B.
"""
from __future__ import annotations
import argparse
import concurrent.futures
import hashlib
import importlib.util
import json
import subprocess
import sys
import time
import traceback
from pathlib import Path
import numpy as np

TASK=Path(__file__).resolve().parents[1]
ROOT=TASK.parents[1]
FROZEN=ROOT/'experiments/TASK-AB-RING-HERO-001/code/sift_pose.py'
FROZEN_SHA='bc36c8e1ec0dadee38e7e3b4dcd8b31101a3416c69bc8f39e526193f02c711e4'
OLD=Path('/home/liu/ring_first_3d_ab_ring_hero_001/experiments/TASK-AB-RING-HERO-001')
CASES=['Ip20_R10_005','IIa14_R5','Is48_R5','Ip62_R5','Ip56_R10_004']


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text())
def canonical_sha(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def records(path,key):
 value=read(path)
 return value if isinstance(value,list) else value[key]


def load_frozen():
 assert sha(FROZEN)==FROZEN_SHA,'FROZEN_001_ADAPTER_DRIFT'
 spec=importlib.util.spec_from_file_location('task001_sift_pose',FROZEN)
 module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 expected=read(ROOT/'experiments/TASK-AB-RING-HERO-001/provenance/POSE_CONFIG.json')
 assert module.sha(module.existing_rgb.__file__)==expected['native_rgb_sha256'],'FROZEN_SIFT_FEATURES_DRIFT'
 assert all(module.CONFIG[k]==v for k,v in expected.items() if k in module.CONFIG),'FROZEN_CONFIG_DRIFT'
 module.cv2.setNumThreads(2)
 return module


def save(path,value):
 # Reuse historical canonical JSON conversion, including NA serialization.
 module=load_frozen();module.save(path,value)


def pair_pose(pair,graph,C,checks):
 """Existing 001 gates and single A-side scale, with per-B fixed endpoints."""
 module=load_frozen();a,b=int(pair['A_index']),int(pair['B_index']);frames=graph['frames']
 a_video=frames[a]['video'];candidates=[i for i,f in enumerate(frames) if f['video']==a_video and i!=b]
 anchors=[candidates[0],candidates[-1]] if len(candidates)>=2 else []
 poses=[frames[i].get('ring_local_c2w') for i in anchors]
 baseline=None if len(anchors)!=2 or any(p is None for p in poses) else float(np.linalg.norm(np.asarray(poses[0])[:3,3]-np.asarray(poses[1])[:3,3]))
 registered=bool(checks[a]['registered'] and checks[b]['registered']);geometric=bool(checks[a]['valid'] and checks[b]['valid'])
 metric=None;scale=None;reason=None
 if not geometric:reason='A_OR_B_FAILED_HELD_RGB_GEOMETRY_GATE'
 elif baseline is None:reason='NO_FROZEN_A_ONLY_SCALE_ANCHOR'
 elif not all(checks[i]['valid'] for i in anchors):reason='FIXED_A_SCALE_ANCHOR_UNSOLVED_OR_INVALID'
 else:
  try:metric,scale=module.metric_scale(C,a,anchors,baseline)
  except ValueError as error:reason=str(error)
 return dict(pair_id=pair['pair_id'],graph_id=graph['graph_id'],A_index=a,B_index=b,
  registered_A=bool(checks[a]['registered']),registered_B=bool(checks[b]['registered']),registered_pair=registered,
  geometric_A=bool(checks[a]['valid']),geometric_B=bool(checks[b]['valid']),geometric_pair=geometric,
  scale_valid=metric is not None,metric_pose_status='SUCCESS_BORROWED_A_SIDE_SCALE' if metric is not None else 'NOT_EVALUABLE',
  reason=reason,scale_anchor_indices=anchors,scale_anchor_frames=[dict(video=frames[i]['video'],raw_frame=frames[i]['raw_frame']) for i in anchors],
  scale_baseline_mm=baseline,scale_mm_per_unit=scale,B_c2w_in_A_mm=None if metric is None else metric[b],
  render_status='NOT_RUN',interpretation='frozen A HERO / RGB pose only / borrowed A-side scale')


def same_value(actual,expected):
 return load_frozen().clean(actual)==load_frozen().clean(expected)


def regression():
 """Run unchanged original five after freezing their unchanged inventories."""
 module=load_frozen();module.TASK=TASK/'local_results/regression001'
 module.save(module.TASK/'provenance/POSE_CONFIG.json',dict(module.CONFIG,adapter_sha256=FROZEN_SHA,native_rgb_sha256=sha(module.existing_rgb.__file__)))
 for case in CASES:module.run(case,True)
 freeze={case:sha(module.TASK/'provenance'/('POSE_INPUTS_'+case+'.json')) for case in CASES}
 module.save(TASK/'provenance/REGRESSION001_FREEZE.json',dict(inputs=freeze,adapter_sha256=FROZEN_SHA,config=module.CONFIG))
 rows=[]
 for case in CASES:
  result=module.run(case);old=read(OLD/'local_results/poses'/case/'RESULT.json')
  same={key:same_value(result[key],old[key]) for key in ['status','reason','frames_attempted','frames_registered','frames_validated','frame_checks','scale_mm_per_unit','B_c2w_in_A_mm']}
  before=np.load(OLD/'local_results/poses'/case/'RAW_UNSCALED.npz');after=np.load(module.TASK/'local_results/poses'/case/'RAW_UNSCALED.npz')
  same['raw_arrays_exact']=all(np.array_equal(before[k],after[k],equal_nan=True) for k in before.files)
  row=dict(case=case,checks=same,all_exact=all(same.values()),status=result['status'],reason=result['reason'],frames_registered=result['frames_registered'],frames_validated=result['frames_validated'])
  rows.append(row);module.save(TASK/'metrics/POSE_REGRESSION001.json',rows)
  print('REGRESSION',case,row['all_exact'],result['status'],flush=True)
 assert all(r['all_exact'] for r in rows),'ORIGINAL_FIVE_NUMERICAL_REGRESSION_FAILED'
 return rows


def sanitized_graph(graph):
 """Solver receives the frozen RGB/K/graph contract, never Ring camera fields."""
 return dict(case=graph['graph_id'],frames=[{k:f[k] for k in ['video','raw_frame','id','RGB_path','RGB_sha256','K']} for f in graph['frames']],candidate_edges=graph['candidate_edges'])


def graph_output(graph_id):return TASK/'local_results/graphs'/graph_id


def solve_graph(graph,graphs_sha,pairs_sha,resume=False):
 module=load_frozen();out=graph_output(graph['graph_id']);out.mkdir(parents=True,exist_ok=True)
 identity=dict(graph_id=graph['graph_id'],input_status=graph.get('status'),input_reason=graph.get('reason'),graph_sha256=canonical_sha(graph),graphs_file_sha256=graphs_sha,pairs_file_sha256=pairs_sha,frozen_solver_sha256=FROZEN_SHA,config_sha256=canonical_sha(module.CONFIG))
 receipt=out/'RESULT.json'
 if resume and receipt.exists():
  result=read(receipt)
  assert all(result.get(k)==v for k,v in identity.items()),'RESUME_IDENTITY_DRIFT'
  for name,digest in result.get('output_hashes',{}).items():assert sha(out/name)==digest,('RESUME_OUTPUT_DRIFT',name)
  return result
 started=time.time();module.save(out/'INPUT.json',graph)
 try:
  for source,digest in graph.get('hashes',{}).items():assert sha(source)==digest,('GRAPH_SOURCE_DRIFT',source)
  inv=sanitized_graph(graph)
  if not inv['frames']:raise FileNotFoundError('NO_ORIGINAL_LOCALIZATION_FRAMES')
  for f in inv['frames']:
   assert sha(f['RGB_path'])==f['RGB_sha256'],('RGB_DRIFT',f['RGB_path'])
  K=np.asarray(inv['frames'][0]['K']);assert all(np.array_equal(K,np.asarray(f['K'])) for f in inv['frames']),'FIXED_K_DRIFT'
  xy,seed,edges,features=module.matching(inv,out)
  C,points,solver=module.reconstruct(xy,seed,K)
  checks=module.diagnostics(xy,C,points,K);components=module.graph_components(inv,edges)
  np.savez_compressed(out/'RAW_UNSCALED.npz',c2w=C,points=np.array(list(points.values())).reshape(-1,3),point_track_ids=list(points))
  module.save(out/'FRAME_CHECKS.json',checks)
  cross=[e for e in edges if e['kind']=='cross_video']
  result=dict(identity,status='EXECUTED',solver_status=solver['status'],solver=solver,frames_attempted=len(C),frames_registered=int(np.isfinite(C[:,0,0]).sum()),frames_geometric=sum(r['valid'] for r in checks),components=components,cross_video_candidates=len(cross),cross_video_F_inliers=sum(e['F_inliers'] for e in cross),cross_video_training_seed_edges=sum(e['training_seed_status']=='PASS' for e in cross),registered_frame_indices=np.flatnonzero(np.isfinite(C[:,0,0])).tolist(),geometric_frame_indices=[i for i,r in enumerate(checks) if r['valid']],raw_unscaled='RAW_UNSCALED.npz',frame_checks='FRAME_CHECKS.json',reason=None)
  if inv['candidate_edges']:module.match_figure(inv,edges,features,out)
  result['output_hashes']={name:sha(out/name) for name in ['RAW_UNSCALED.npz','FRAME_CHECKS.json','EDGES.json','MATCHES.npz','TRACKS.npz']}
 except Exception as error:
  result=dict(identity,status='MISSING_INPUT' if isinstance(error,FileNotFoundError) else 'ENGINEERING_FAILURE',solver_status='NOT_RUN_OR_FAILED',frames_attempted=len(graph.get('frames',[])),frames_registered=0,frames_geometric=0,components=[],reason=repr(error),traceback=traceback.format_exc(),output_hashes={})
 result['elapsed_seconds']=time.time()-started;module.save(receipt,result)
 print('GRAPH',graph['graph_id'],result['status'],result['frames_registered'],result['frames_geometric'],flush=True)
 return result


def solve_worker(arguments):return solve_graph(*arguments)


def evaluate_pairs(graphs,pairs,graphs_sha,pairs_sha):
 module=load_frozen();by={g['graph_id']:g for g in graphs};cache={};rows=[]
 for pair in pairs:
  graph=by[pair['graph_id']];gid=graph['graph_id']
  if gid not in cache:
   out=graph_output(gid);r=read(out/'RESULT.json')
   assert r['graphs_file_sha256']==graphs_sha and r['pairs_file_sha256']==pairs_sha and r['frozen_solver_sha256']==FROZEN_SHA,'PAIR_SOLVER_IDENTITY_DRIFT'
   cache[gid]=(r,np.load(out/'RAW_UNSCALED.npz')['c2w'] if r['status']=='EXECUTED' else None,read(out/'FRAME_CHECKS.json') if r['status']=='EXECUTED' else None)
  result,C,checks=cache[gid]
  if result['status']=='EXECUTED':row=pair_pose(pair,graph,C,checks)
  else:row=dict(pair_id=pair['pair_id'],graph_id=gid,registered_A=False,registered_B=False,registered_pair=False,geometric_A=False,geometric_B=False,geometric_pair=False,scale_valid=False,metric_pose_status='NOT_EVALUABLE',reason=result['reason'],failure_stage=result['status'],B_c2w_in_A_mm=None,render_status='NOT_RUN')
  if pair.get('cross_video') and graph.get('status')!='READY' and not any(e['kind']=='cross_video' for e in graph['candidate_edges']):
   row.update(solver_reason=row.get('reason'),reason='INPUT_MISSING_CROSS_CANDIDATES',failure_stage='MISSING_INPUT',scale_valid=False,metric_pose_status='NOT_EVALUABLE',B_c2w_in_A_mm=None)
  row.update(graph_result_sha256=sha(graph_output(gid)/'RESULT.json'),frozen_solver_sha256=FROZEN_SHA,pairs_file_sha256=pairs_sha,graphs_file_sha256=graphs_sha)
  rows.append(row)
 module.save(TASK/'metrics/PAIR_POSES.json',rows)
 return rows


def batch(graphs_path,pairs_path,expected_graphs_sha,expected_pairs_sha,workers=1,resume=False):
 graphs_path=graphs_path or TASK/'provenance/GRAPHS.json';pairs_path=pairs_path or TASK/'provenance/PAIRS.json'
 receipt=read(TASK/'provenance/FROZEN_COMPLETE.json')
 assert receipt['frozen_before_new_SIFT'], 'PAIR_FREEZE_REQUIRED'
 expected_graphs_sha=expected_graphs_sha or receipt['artifacts'][graphs_path.name]
 expected_pairs_sha=expected_pairs_sha or receipt['artifacts'][pairs_path.name]
 assert expected_graphs_sha and expected_pairs_sha,'EXPLICIT_FROZEN_MANIFEST_HASHES_REQUIRED'
 assert sha(graphs_path)==expected_graphs_sha,'FROZEN_GRAPHS_DRIFT'
 assert sha(pairs_path)==expected_pairs_sha,'FROZEN_PAIRS_DRIFT'
 graphs=records(graphs_path,'graphs');pairs=records(pairs_path,'pairs')
 save(TASK/'provenance/SOLVER_INPUT_RECEIPT.json',dict(graphs=str(graphs_path),graphs_sha256=expected_graphs_sha,pairs=str(pairs_path),pairs_sha256=expected_pairs_sha,adapter_sha256=sha(__file__),frozen_solver_sha256=FROZEN_SHA,config=load_frozen().CONFIG))
 args=[(g,expected_graphs_sha,expected_pairs_sha,resume) for g in graphs]
 if workers==1:results=[solve_worker(a) for a in args]
 else:
  with concurrent.futures.ProcessPoolExecutor(max_workers=workers) as pool:results=list(pool.map(solve_worker,args))
 save(TASK/'metrics/GRAPH_RESULTS.json',results)
 rows=evaluate_pairs(graphs,pairs,expected_graphs_sha,expected_pairs_sha)
 print('PAIR_POSES',len(rows),'METRIC',sum(r['scale_valid'] for r in rows),flush=True)
 return results,rows


def main():
 parser=argparse.ArgumentParser();parser.add_argument('--regression',action='store_true');parser.add_argument('--graphs',type=Path);parser.add_argument('--pairs',type=Path);parser.add_argument('--graphs-sha256');parser.add_argument('--pairs-sha256');parser.add_argument('--workers',type=int,default=1);parser.add_argument('--resume',action='store_true');args=parser.parse_args()
 if args.regression:regression()
 else:batch(args.graphs,args.pairs,args.graphs_sha256,args.pairs_sha256,args.workers,args.resume)
if __name__=='__main__':main()
