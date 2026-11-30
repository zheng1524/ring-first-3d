"""Exact historical014 dense_face_distance; independent imports only."""
import numpy as np
import open3d as o3d

def dense_face_distance(rs,V,F,ringV,divisions=32,ringF=None):
 """All potentially contacting triangle interiors; bounding-box culling is geometric only."""
 tri=V[F];lo=ringV.min(0)-.02;hi=ringV.max(0)+.02;idx=np.flatnonzero((tri.min(1)<=hi).all(1)&(tri.max(1)>=lo).all(1));separation=np.maximum(np.maximum(ringV.min(0)-tri.max(1),tri.min(1)-ringV.max(0)),0);out=np.linalg.norm(separation,axis=1)
 bary=np.array([(i/divisions,j/divisions,1-(i+j)/divisions)for i in range(divisions+1)for j in range(divisions+1-i)])
 # A 1-Lipschitz analytic torus bound only culls points provably outside the
 # closed, matching CAD. All potentially penetrating samples still use the
 # actual CAD signed query. The bound is at least one complete CAD edge long.
 radius=(np.linalg.norm(ringV[:,:2],axis=1).max()+np.linalg.norm(ringV[:,:2],axis=1).min())/2;wire=np.ptp(ringV[:,2])/2
 use_bound=ringF is not None
 if use_bound:
  residual=np.sqrt((np.linalg.norm(ringV[:,:2],axis=1)-radius)**2+ringV[:,2]**2)-wire;use_bound=np.max(abs(residual))<1e-5
 if use_bound:
  tt=ringV[ringF];bound=max(np.linalg.norm(tt[:,1]-tt[:,0],axis=1).max(),np.linalg.norm(tt[:,2]-tt[:,1],axis=1).max(),np.linalg.norm(tt[:,0]-tt[:,2],axis=1).max())+1e-5
 for start in range(0,len(idx),64):
  ii=idx[start:start+64];p=np.einsum('bv,ivc->ibc',bary,tri[ii]).reshape(-1,3)
  if use_bound:
   phi=np.sqrt((np.linalg.norm(p[:,:2],axis=1)-radius)**2+p[:,2]**2)-wire;take=phi<=bound;sd=np.maximum(phi-bound,0.)
   if take.any():sd[take]=rs.compute_signed_distance(o3d.core.Tensor(p[take].astype(np.float32)),nsamples=3,nthreads=2).numpy()
  else:sd=rs.compute_signed_distance(o3d.core.Tensor(p.astype(np.float32)),nsamples=3,nthreads=2).numpy()
  out[ii]=sd.reshape(len(ii),-1).min(1)
 return out
