import context015
import numpy as np
import projection_gate

def test_degenerate_one_pixel_contour_is_explicitly_empty():
    labels=np.zeros((8,8),int);labels[3,3]=1
    p,n,k=projection_gate.target_boundary(labels)
    assert p.shape==(0,2) and n.shape==(0,2) and k.shape==(0,)

def test_inward_and_long_targets_reach_actual_historical_controls():
    from context015 import oldfolder,read
    import hypotheses015
    from model012 import generate_candidate
    from pathlib import Path
    old=oldfolder(2);src=read(old/'SOURCE.json');p1=dict(np.load(Path(src['source_folder'])/'P1.npz'))
    root=read(old/'REGIONS.json')['regions'][1]
    root=dict(root,direction=(-np.asarray(root['direction'])).tolist(),scale_length_limit_mm=25.)
    p=dict(length_mm=9.,yaw_deg=0.,pitch_deg=0.,bend_mm=0.,axes_mm=[[.3,.3]]*3)
    _,receipt,model=generate_candidate(p1,root,p)
    control=np.asarray(receipt['control_mm']);delta=control[-1]-control[0]
    assert np.allclose(delta,9*np.asarray(root['direction']))
