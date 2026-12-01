import numpy as np
from contracts014 import geodesic_distances, balanced_mean, window_changes, depth_turn

def test_nearby_disconnected_thin_wall_not_merged():
    V=np.array([[0,0,0],[1,0,0],[0,1,0],[0,0,.01],[1,0,.01],[0,1,.01]],float)
    d=geodesic_distances(V,np.array([[0,1,2],[3,4,5]]),0)
    assert np.isfinite(d[:3]).all() and np.isinf(d[3:]).all()

def test_adjacent_vertices_can_share_region():
    V=np.array([[0,0,0],[1,0,0],[0,1,0],[1,1,0]],float)
    d=geodesic_distances(V,np.array([[0,1,2],[1,2,3]]),0)
    assert d[3]<=2.01

def test_duplicate_direction_has_no_extra_mass():
    rows=[dict(video='a',bin=0,x=1),dict(video='a',bin=0,x=1),dict(video='a',bin=1,x=3),dict(video='b',bin=0,x=8)]
    assert balanced_mean(rows,'x')==5
    rows[0]['x']=float('nan')
    assert np.isnan(balanced_mean(rows,'x'))

def test_window_records_fill_spill_neighbor_harm_and_ignores_unknown():
    b=np.array([[0,1,0],[1,0,0]],bool);c=np.array([[1,0,1],[1,1,0]],bool)
    target=np.array([[1,1,0],[1,0,0]],bool);known=np.array([[1,1,1],[1,0,1]],bool)
    roi=np.array([[1,0,1],[0,0,0]],bool)
    r=window_changes(b,c,target,known,roi)
    assert r['filled_polyp_px']==1 and r['new_background_px']==1 and r['neighbor_lost_polyp_px']==1

def test_depth_turn_is_bounded_and_no_evidence_falls_back():
    d=np.array([1.,0,0]);z=np.array([0.,0,1.])
    assert np.array_equal(depth_turn(d,[],20),d)
    out=depth_turn(d,[dict(axis=z,error=1.,weight=1.)],20)
    angle=np.degrees(np.arccos(np.clip(out@d,-1,1)))
    assert 0<angle<=20.00001 and out[2]>0
