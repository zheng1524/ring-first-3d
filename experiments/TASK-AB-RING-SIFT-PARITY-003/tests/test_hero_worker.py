import sys
from pathlib import Path
import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'code'))
from hero_worker import camera_input, cleaning_cad, sha

def fixture():
    own=np.repeat(np.eye(4)[None],5,axis=0)
    own[:,0,3]=np.arange(5)*2.
    ring=own.copy();ring[:,1,3]=30
    return dict(c2w_mm=own.tolist(),c2w_ring_original=ring.tolist(),reference=0,sources=[1,2,3],ledger=[{}]*5)

def test_sift_camera_used_without_frozen_ring_replacement():
    job=fixture()
    actual=camera_input(job)
    np.testing.assert_array_equal(actual,np.array(job['c2w_mm']))
    assert not np.array_equal(actual,np.array(job['c2w_ring_original']))

def test_ring_replay_is_explicit_smoke_only():
    job=fixture()
    np.testing.assert_array_equal(camera_input(job,smoke=True),np.array(job['c2w_ring_original']))

def test_missing_support_never_replaced_by_ring_camera():
    job=fixture();job['c2w_mm'][2][0][0]=None
    with pytest.raises(ValueError,match='FOUR_FRAME_CAMERA'):
        camera_input(job)

def test_source_order_and_distinct_three_supports_required():
    job=fixture();job['sources']=[1,1,3]
    with pytest.raises(ValueError,match='FOUR_DISTINCT'):
        camera_input(job)

def test_transformed_cad_is_only_used_with_verified_hash(tmp_path):
    default=tmp_path/'A.npz';default.write_bytes(b'A')
    other=tmp_path/'B_in_A.npz';other.write_bytes(b'B fixed in A gauge')
    assert cleaning_cad({},default)==default
    job=dict(cleaning_CAD_path=str(other),cleaning_CAD_sha256=sha(other))
    assert cleaning_cad(job,default)==other
    other.write_bytes(b'drift')
    with pytest.raises(ValueError,match='CLEANING_CAD_HASH_DRIFT'):
        cleaning_cad(job,default)
