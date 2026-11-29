import unittest
import numpy as np
import torch
from model005 import axial_intersections, raster, project_torch
def tt_test(x):return torch.tensor(x,dtype=torch.float64)
class Contract(unittest.TestCase):
 def test_axial_not_ray_distance(self):
  V=torch.tensor([[-10.,-10.,5.],[10.,-10.,5.],[0.,10.,5.]],dtype=torch.float64,requires_grad=True)
  ray=torch.tensor([[0.,0.,0.,.2,.3,1.]],dtype=torch.float64)
  z=axial_intersections(V,torch.tensor([[0,1,2]]),ray)
  self.assertAlmostEqual(float(z.detach()[0]),5.,places=7)
  z.sum().backward();self.assertAlmostEqual(float(V.grad[:,2].sum()),1.,places=7)
 def test_native_projection_and_p3d_depth(self):
  V=torch.tensor([[-2.,-2.,5.],[2.,-2.,5.],[0.,2.,5.]],dtype=torch.float64,requires_grad=True);F=np.array([[0,1,2]])
  C=np.eye(4);K=np.array([[40.,0.,32.],[0.,40.,32.],[0.,0.,1.]])
  uv,z=project_torch(V,K,C);self.assertTrue(np.allclose(uv.detach(),[[16,16],[48,16],[32,48]]))
  a,depth=raster(V,F,K,C,(64,64),soft=False);self.assertAlmostEqual(float(depth[30,32].detach()),5.,places=5)
  self.assertGreater(float(a[30,32]),.9)
 def test_soft_silhouette_preserves_dense_mesh_interior(self):
  import trimesh
  m=trimesh.creation.icosphere(subdivisions=3,radius=1.);v=np.array(m.vertices)+[0,0,5];K=np.array([[60.,0.,48.],[0.,60.,32.],[0.,0.,1.]])
  hard,_=raster(tt_test(v),m.faces,K,np.eye(4),(64,96),False);soft,_=raster(tt_test(v),m.faces,K,np.eye(4),(64,96),True)
  self.assertGreater(float(soft[hard>.5].mean()),.9)
 def test_rigid_camera_and_mesh_invariance(self):
  V=torch.tensor([[-2.,-2.,5.],[2.,-2.,5.],[0.,2.,5.]],dtype=torch.float64);C=np.eye(4);K=np.array([[40.,0.,32.],[0.,40.,32.],[0.,0.,1.]])
  M=np.eye(4);M[:3,:3]=[[0,-1,0],[1,0,0],[0,0,1]];M[:3,3]=[1,2,3]
  a,z=project_torch(V,K,C);b,zz=project_torch(V@torch.tensor(M[:3,:3]).T+torch.tensor(M[:3,3]),K,M@C)
  self.assertTrue(torch.allclose(a,b));self.assertTrue(torch.allclose(z,zz))
if __name__=='__main__':unittest.main()
