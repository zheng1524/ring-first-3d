"""Pure synthetic rigid/scale/cap contracts, no real GT path access."""
import unittest
import numpy as np
import trimesh
from scipy.spatial.transform import Rotation
from gt_shape005 import evaluate_shape,shape_metrics,cube_rotations

def box():
 m=trimesh.creation.box(extents=[2.,3.,4.]);return dict(V=np.asarray(m.vertices),F=np.asarray(m.faces),F_solid=np.asarray(m.faces))

class ShapeEvaluation(unittest.TestCase):
 def test_24_proper_rotations(self):
  rs=cube_rotations();self.assertEqual(len(rs),24)
  for r in rs:self.assertTrue(np.allclose(r.T@r,np.eye(3)));self.assertAlmostEqual(np.linalg.det(r),1.)
 def test_known_rigid_recovered(self):
  p=box();R=Rotation.from_rotvec([.4,-.3,.2]).as_matrix();t=np.array([2.,-4.,.7]);g=dict(V=p['V']@R.T+t,F=p['F'])
  result=evaluate_shape(p,g,samples=400,iterations=35)
  self.assertLess(result['independent']['symmetric_median_mm'],.01)
  self.assertLess(result['independent']['symmetric_p95_mm'],.02)
  self.assertTrue(np.allclose(np.linalg.svd(result['T'][:3,:3])[1],1.))
 def test_scale_is_not_fitted(self):
  p=box();g=dict(V=p['V']*1.3,F=p['F']);r=evaluate_shape(p,g,samples=300,iterations=20)
  self.assertGreater(r['independent']['symmetric_median_mm'],.1)
  self.assertTrue(np.allclose(np.linalg.svd(r['T'][:3,:3])[1],1.))
 def test_cap_semantics_gate_volume(self):
  p=box();g=dict(V=p['V'],F=p['F'])
  m=shape_metrics(p,g,np.eye(4),samples=100,volume_comparable=False)
  self.assertEqual(m['volume']['status'],'NOT_EVALUABLE_CAP_SEMANTICS')
  m=shape_metrics(p,g,np.eye(4),samples=100,volume_comparable=True)
  self.assertAlmostEqual(m['volume']['volume_ratio'],1.);self.assertAlmostEqual(m['volume']['IoU_32cube'],1.)

if __name__=='__main__':unittest.main()
