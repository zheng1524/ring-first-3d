import unittest
import numpy as np
from height import measure, select_height

class HeightContract(unittest.TestCase):
 def test_only_trusted_vertices_and_normalized_plane(self):
  V=np.array([[0,0,2],[1,0,3],[0,1,4],[0,0,999.]])
  h=measure(V,np.array([[0,1,2]]),[0,0,2,-2])
  self.assertAlmostEqual(h['height_mm'],3.)
  self.assertEqual(h['vertex_id'],2)
  np.testing.assert_allclose(h['foot_mm'],[0,1,1])
 def test_rigid_coordinate_invariance(self):
  V=np.array([[0,0,2.],[1,0,3],[0,1,4]])
  R=np.array([[0,0,1],[0,1,0],[-1,0,0.]])
  t=np.array([7,8,9.]);n=R@np.array([0,0,1.]);d=-1-n@t
  h=measure(V@R.T+t,np.array([[0,1,2]]),np.r_[n,d])
  self.assertAlmostEqual(h['height_mm'],3.)
 def test_invalid_plane_rejected(self):
  with self.assertRaises(ValueError):measure(np.eye(3),np.array([[0,1,2]]),[0,0,0,1])
class TailJumpContract(unittest.TestCase):
 def test_disconnected_tail_uses_p99(self):
  h=np.r_[np.linspace(0,.6,10000),np.linspace(3.1,3.3,20)]
  r=select_height(h)
  self.assertTrue(r['use_p99']);self.assertAlmostEqual(r['height_mm'],np.percentile(h,99))
 def test_continuous_tail_keeps_max_even_when_p99_is_far(self):
  h=np.r_[np.linspace(0,4,10000),np.linspace(4.001,5.2,100)]
  r=select_height(h)
  self.assertFalse(r['use_p99']);self.assertAlmostEqual(r['height_mm'],5.2)
 def test_repetition_and_permutation_preserve_choice(self):
  h=np.r_[np.linspace(0,.6,10000),[3.2]*20]
  self.assertTrue(select_height(h[::-1])['use_p99'])
  self.assertTrue(select_height(np.repeat(h,3))['use_p99'])
if __name__=='__main__':unittest.main()
