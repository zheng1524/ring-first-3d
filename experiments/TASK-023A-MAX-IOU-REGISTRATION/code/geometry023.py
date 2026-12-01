"""Fixed-scale SE(3) adapters to double-precision solid Boolean and metrology."""
import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
sys.path.append(str(ROOT/'runtime/task023a_packages'))
import manifold3d as manifold
import trimesh
from scipy.spatial import ConvexHull
from scipy.spatial.distance import pdist, squareform

def apply_transform(V,T):
 T=np.asarray(T,float)
 np.testing.assert_allclose(T[3],[0,0,0,1],atol=1e-10)
 np.testing.assert_allclose(T[:3,:3].T@T[:3,:3],np.eye(3),atol=1e-8)
 assert abs(np.linalg.det(T[:3,:3])-1)<1e-8
 return np.asarray(V)@T[:3,:3].T+T[:3,3]

def solid(mesh):
 obj=manifold.Manifold(manifold.Mesh64(np.asarray(mesh.vertices,np.float64),np.asarray(mesh.faces,np.uint64)))
 if obj.status()!=manifold.Error.NoError or obj.volume()<=0:raise ValueError(('INVALID_SOLID',str(obj.status()),obj.volume()))
 np.testing.assert_allclose(obj.volume(),mesh.volume,rtol=1e-9,atol=1e-8)
 return obj

class SolidPair:
 def __init__(self,pred,gt):
  self.pred=solid(pred);self.gt=solid(gt);self.vp=self.pred.volume();self.vg=self.gt.volume()
 def intersection(self,T):
  obj=self.pred.transform(np.asarray(T)[:3])^self.gt
  if obj.status()!=manifold.Error.NoError:raise ValueError(str(obj.status()))
  v=obj.volume()
  if v < -1e-8 or v>min(self.vp,self.vg)+1e-7:raise ValueError('INVALID_INTERSECTION_VOLUME')
  return max(0.,v)
 def iou(self,T):
  v=self.intersection(T);return v/(self.vp+self.vg-v)

def dimensions(V,F):
 xy=np.asarray(V)[:,:2];h=ConvexHull(xy);p=xy[h.vertices];d=squareform(pdist(p));i,j=np.unravel_index(np.argmax(d),d.shape)
 mesh=trimesh.Trimesh(V,F,process=False)
 return dict(Dxy_mm=float(d[i,j]),Dxy_endpoints_xy_mm=p[[i,j]].tolist(),height_mm=float(np.ptp(V[:,2])),volume_mm3=float(abs(mesh.volume)))
