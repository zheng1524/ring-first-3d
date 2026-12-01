import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'code'))
import numpy as np
import trimesh
from scipy.spatial.transform import Rotation
from geometry023 import SolidPair, dimensions, apply_transform

class GeometryTests(unittest.TestCase):
 def test_analytic_box_iou(self):
  b=trimesh.creation.box(extents=[2,2,2]);p=SolidPair(b,b)
  T=np.eye(4);self.assertAlmostEqual(p.iou(T),1,places=10)
  T[0,3]=1;self.assertAlmostEqual(p.iou(T),1/3,places=10)
  T[0,3]=3;self.assertEqual(p.iou(T),0)
 def test_rigid_inverse_and_dimensions(self):
  b=trimesh.creation.box(extents=[2,4,6]);T=np.eye(4);T[:3,:3]=Rotation.from_euler('y',90,degrees=True).as_matrix();T[:3,3]=[7,-8,9]
  v=apply_transform(b.vertices,T);np.testing.assert_allclose(apply_transform(v,np.linalg.inv(T)),b.vertices,atol=1e-12)
  d=dimensions(v,b.faces);self.assertAlmostEqual(d['Dxy_mm'],np.sqrt(52));self.assertAlmostEqual(d['height_mm'],2);self.assertAlmostEqual(d['volume_mm3'],48)
 def test_intersection_symmetry(self):
  a=trimesh.creation.box(extents=[2,4,6]);b=trimesh.creation.box(extents=[3,3,3]);T=np.eye(4);T[:3,:3]=Rotation.from_euler('xyz',[.3,.2,.1]).as_matrix();T[:3,3]=[.4,.1,0]
  self.assertAlmostEqual(SolidPair(a,b).iou(T),SolidPair(b,a).iou(np.linalg.inv(T)),places=10)
if __name__=='__main__':unittest.main()
