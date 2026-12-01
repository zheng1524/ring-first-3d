"""015 coordinate, first-hit, fixed-observation and spatial-budget contracts."""
import numpy as np

def transform_points(X,M):return np.asarray(X)@M[:3,:3].T+M[:3,3]
def project_world(X,K,C):
    q=(np.asarray(X)-C[:3,3])@C[:3,:3];h=q@K.T
    return h[...,:2]/h[...,2:]
def visibility_class(z,body_z,ring_z,base_mask,target,known):
    z=np.asarray(z);out=np.full(z.shape,'UNKNOWN',dtype='<U24');valid=np.isfinite(z)&(z>0)
    out[valid&known&~base_mask&target]='EXPOSED_POLYP'
    out[valid&known&~base_mask&~target]='EXPOSED_BACKGROUND'
    out[valid&known&base_mask]='INSIDE_VISIBLE'
    out[valid&(body_z<z-.05)]='OCCLUDED_BODY'
    out[valid&(ring_z<z-.05)&(ring_z<body_z)]='OCCLUDED_RING'
    return out

def fixed_depth_loss(observed,predicted,relative=False):
    observed=np.asarray(observed,float);predicted=np.asarray(predicted,float);fixed=np.isfinite(observed)
    if not fixed.any():return float('nan')
    if not np.isfinite(predicted[fixed]).all():return float('inf')
    e=predicted[fixed]-observed[fixed]
    if relative:e=e-np.median(e)
    return float(np.mean(np.abs(e)))

def diverse_points(X,n,first=0):
    X=np.asarray(X);ids=[]
    if not len(X):return ids
    ids=[int(first)];dist=np.linalg.norm(X-X[first],axis=1)
    while len(ids)<min(n,len(X)):
        dist[ids]=-1;j=int(np.argmax(dist));ids.append(j);dist=np.minimum(dist,np.linalg.norm(X-X[j],axis=1))
    return ids


def common_depth_errors(observed,predicted):
    observed=np.asarray(observed,float);predicted=np.asarray(predicted,float)
    e=np.abs(predicted-observed[None]);valid=np.isfinite(e)
    worst=np.max(np.where(valid,e,0.),axis=0)+.30
    return np.where(valid,e,worst[None])
