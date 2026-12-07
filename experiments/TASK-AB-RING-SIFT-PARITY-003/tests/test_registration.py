from pathlib import Path
import importlib.util
import sys
import numpy as np
CODE=Path(__file__).resolve().parents[1]/'code'
sys.path.insert(0,str(CODE))
spec=importlib.util.spec_from_file_location('parity_registration',CODE/'registration.py')
reg=importlib.util.module_from_spec(spec);spec.loader.exec_module(reg)

def test_cross_video_cad_is_in_anchor_world_not_source_local():
    A=np.eye(4);A[0,3]=12;B=np.eye(4);B[1,3]=5
    V=reg.transform_cad(np.array([[1.,2.,3.]]),A,B)
    np.testing.assert_allclose(V,[[-11.,7.,3.]])

def test_same_global_gauge_for_all_source_ledgers():
    C=np.repeat(np.eye(4)[None],3,axis=0);C[0,0,3]=11;C[1,0,3]=12;C[2,0,3]=13
    mapped=reg.ledger_cameras('b',[{'raw_frame':4},{'raw_frame':6}],{('b',4):1,('b',6):2},C)
    np.testing.assert_array_equal(mapped,C[[1,2]])
    assert mapped[0,0,3]==12  # never re-zero each source reference

def test_missing_camera_preserved_as_nan():
    C=np.eye(4)[None]
    out=reg.ledger_cameras('v',[{'raw_frame':1}],{},C)
    assert np.isnan(out).all()
