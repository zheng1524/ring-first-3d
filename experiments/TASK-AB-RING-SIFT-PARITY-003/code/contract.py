import numpy as np

def to_ring_gauge(scaled_A_local_cameras,ring_anchor_pose):
    return np.asarray(ring_anchor_pose)@np.asarray(scaled_A_local_cameras)

def required_parent_indices(video,raw_frames,mapping,accepted):
    keys=[(video,int(i)) for i in raw_frames]
    if not all(k in mapping for k in keys):return None,'PARENT_NOT_IN_FROZEN_SIFT_GRAPH'
    indices=[mapping[k] for k in keys]
    if not all(accepted[i] for i in indices):return None,'PARENT_FAILED_SIFT_GEOMETRY_GATE'
    return indices,None

def cad_to_A(vertices,ring_A_common_pose,target_local_to_common):
    transform=np.linalg.inv(ring_A_common_pose)@target_local_to_common
    return np.asarray(vertices)@transform[:3,:3].T+transform[:3,3]
