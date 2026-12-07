import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'code'))
from contract import to_ring_gauge,required_parent_indices,cad_to_A

def test_one_global_gauge_keeps_all_relative_poses():
    C=np.repeat(np.eye(4)[None],3,axis=0);C[1,0,3]=2;C[2,1,3]=3
    anchor=np.eye(4);anchor[:3,3]=[7,8,9]
    placed=to_ring_gauge(C,anchor)
    np.testing.assert_allclose(np.linalg.inv(placed[1])@placed[2],np.linalg.inv(C[1])@C[2])
    np.testing.assert_allclose(placed[0],anchor)

def test_missing_support_cannot_fallback_to_ring():
    mapping={('v',i):i for i in range(4)}
    ids,reason=required_parent_indices('v',[0,2,3,9],mapping,[True]*4)
    assert ids is None and reason=='PARENT_NOT_IN_FROZEN_SIFT_GRAPH'
    ids,reason=required_parent_indices('v',[0,1,2,3],mapping,[True,False,True,True])
    assert ids is None and reason=='PARENT_FAILED_SIFT_GEOMETRY_GATE'

def test_cad_placement_has_no_method_or_B_estimate_argument():
    A=np.eye(4);A[0,3]=10;B=np.eye(4);B[1,3]=3
    np.testing.assert_allclose(cad_to_A(np.array([[1.,2.,3.]]),A,B),[[-9.,5.,3.]])
