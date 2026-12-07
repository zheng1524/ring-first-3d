import importlib.util
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parents[1]/'code/inventory.py'
spec=importlib.util.spec_from_file_location('inventory',P)
i=importlib.util.module_from_spec(spec);spec.loader.exec_module(i)
def test_pick_A_uses_time_not_raw_midpoint_and_stable_tie():
 frames=[dict(raw_frame=0,time_sec=0),dict(raw_frame=10,time_sec=9),dict(raw_frame=20,time_sec=10)]
 sources=[dict(target=0,source_id='z',usable=True),dict(target=10,source_id='b',usable=True),dict(target=10,source_id='a',usable=True)]
 assert i.pick_A(sources,frames)['source_id']=='a'
def test_invalid_camera_cannot_be_historically_available():
 C=np.eye(4);assert i.valid_camera(C)
 C[0,0]=2;assert not i.valid_camera(C)
 C=np.eye(4);C[2,3]=np.nan;assert not i.valid_camera(C)
def test_parents_are_video_qualified():
 a={('a',1),('a',2)}
 assert i.parent_flags(a,'b',1,None)==dict(B_in_A_parents=False,independent_B=True,B_source_parent_overlap=None,parent_disjoint=None)
 assert i.parent_flags(a,'a',1,{('a',2)})['parent_disjoint'] is False
def test_freeze_retains_all39_and_every_pair_before_validation():
 import json
 root=P.parents[1]/'provenance'
 if not (root/'FROZEN_COMPLETE.json').exists():return
 groups=i.read(root/'GROUPS.json');videos=i.read(root/'VIDEOS.json');pairs=i.read(root/'PAIRS.json')
 assert len(groups)==39 and len(videos)==79
 assert len({v['raw_sha256'] for v in videos})==79
 original=i.read(root/'FROZEN_PREVALIDATION_PAIR_KEYS.json')
 assert [[r[k] for k in ['pair_id','source_id','A_video','A_raw','B_video','B_raw']] for r in pairs]==original
 assert sum(p['historical_pair'] for p in pairs)==5
 assert all(not (p['A_video']==p['B_video'] and p['A_raw']==p['B_raw']) for p in pairs)
 assert len({p['pair_id'] for p in pairs})==len(pairs)
def test_original001_graphs_and_inputs_are_exact():
 root=P.parents[1]/'provenance'
 if not (root/'FROZEN_COMPLETE.json').exists():return
 graphs={g['graph_id']:g for g in i.read(root/'GRAPHS.json')}
 for pair in i.read(root/'PAIRS.json'):
  if not pair['historical_pair']:continue
  old=i.read(i.OLD/'provenance'/('POSE_INPUTS_'+pair['pair_id']+'.json'));new=graphs[pair['graph_id']]
  assert [[f[k] for k in ['video','raw_frame','id','RGB_path','RGB_sha256','K']] for f in old['frames']]==[[f[k] for k in ['video','raw_frame','id','RGB_path','RGB_sha256','K']] for f in new['frames']]
  assert old['candidate_edges']==new['candidate_edges']
  assert (old['A'],old['B'])==(pair['A_index'],pair['B_index'])
  for p in i.read(root/'PAIRS.json'):
   if p['old_case']==pair['pair_id'] and p['B_video'] in {f['video'] for f in old['frames']}:assert p['graph_id']==pair['graph_id']
