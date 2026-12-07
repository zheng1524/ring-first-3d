import importlib.util
from pathlib import Path
import numpy as np

def module():
 p=Path(__file__).parents[1]/'code/solve_batch.py'
 assert p.exists(), 'batch solver adapter is not implemented'
 s=importlib.util.spec_from_file_location('solve_batch',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def fixture():
 frames=[]
 for raw,x in [(0,0.),(10,2.),(20,5.),(30,8.)]:
  C=np.eye(4);C[0,3]=x;frames.append(dict(video='A_video',raw_frame=raw,ring_local_c2w=C.tolist()))
 C=np.repeat(np.eye(4)[None],4,axis=0);C[:,0,3]=[0.,1.,2.5,4.]
 return dict(graph_id='video__A_video',frames=frames),C,[dict(registered=True,valid=True) for _ in frames]

def test_target_B_excluded_from_scale_without_reselecting_other_anchors():
 m=module();g,C,checks=fixture();p=dict(pair_id='p',graph_id=g['graph_id'],A_index=0,B_index=3)
 d=m.pair_pose(p,g,C,checks)
 assert d['scale_anchor_indices']==[0,2]
 assert d['scale_mm_per_unit']==2.
 assert d['metric_pose_status']=='SUCCESS_BORROWED_A_SIDE_SCALE'
 np.testing.assert_allclose(d['B_c2w_in_A_mm'],g['frames'][3]['ring_local_c2w'])

def test_invalid_fixed_anchor_retains_registered_geometric_stages():
 m=module();g,C,checks=fixture();checks[2]['valid']=False
 d=m.pair_pose(dict(pair_id='p',graph_id=g['graph_id'],A_index=0,B_index=3),g,C,checks)
 assert d['registered_pair'] and d['geometric_pair']
 assert not d['scale_valid']
 assert d['reason']=='FIXED_A_SCALE_ANCHOR_UNSOLVED_OR_INVALID'
 assert d['B_c2w_in_A_mm'] is None

def test_B_video_frozen_pose_cannot_change_scale():
 m=module();g,C,checks=fixture();g['frames'][3]['video']='B_video'
 p=dict(pair_id='p',graph_id=g['graph_id'],A_index=0,B_index=3)
 first=m.pair_pose(p,g,C,checks)
 g['frames'][3]['ring_local_c2w']=np.full((4,4),999.).tolist()
 second=m.pair_pose(p,g,C,checks)
 assert first['scale_mm_per_unit']==second['scale_mm_per_unit']==2.
 np.testing.assert_allclose(first['B_c2w_in_A_mm'],second['B_c2w_in_A_mm'])

def test_missing_geometric_pose_does_not_become_zero_metric_pose():
 m=module();g,C,checks=fixture();checks[3]=dict(registered=False,valid=False);C[3]=np.nan
 d=m.pair_pose(dict(pair_id='p',graph_id=g['graph_id'],A_index=0,B_index=3),g,C,checks)
 assert not d['registered_pair'] and not d['geometric_pair']
 assert d['reason']=='A_OR_B_FAILED_HELD_RGB_GEOMETRY_GATE'
 assert d['B_c2w_in_A_mm'] is None

def test_regression_comparison_normalizes_live_arrays():
 m=module()
 assert hasattr(m,'same_value'), 'JSON/numpy boundary comparator missing'
 assert m.same_value(np.eye(4),np.eye(4).tolist())
 assert not m.same_value(np.eye(4),np.zeros((4,4)).tolist())

def test_batch_refuses_manifest_drift_before_numerical_work(tmp_path):
 m=module();g=tmp_path/'GRAPHS.json';p=tmp_path/'PAIRS.json';g.write_text('[]');p.write_text('[]')
 import pytest
 with pytest.raises(AssertionError,match='FROZEN_GRAPHS_DRIFT'):
  m.batch(g,p,'wrong-digest','wrong-digest')

def test_solver_contract_does_not_pass_ring_or_masks():
 m=module();g,C,checks=fixture()
 for i,f in enumerate(g['frames']):
  f.update(id=str(i),RGB_path='/local/rgb.png',RGB_sha256='digest',K=np.eye(3).tolist(),Mask_path='/secret/mask.png',ring_common_c2w=np.eye(4).tolist())
 g['candidate_edges']=[]
 inv=m.sanitized_graph(g)
 assert all(set(f)=={'video','raw_frame','id','RGB_path','RGB_sha256','K'} for f in inv['frames'])
