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
class SparseClusterContract(unittest.TestCase):
 def test_small_detached_upper_cloud_is_removed_not_replaced_by_p99(self):
  h=np.r_[np.linspace(0,.6,10000),np.linspace(3.1,3.3,20)]
  r=select_height(h)
  self.assertEqual(r['removed_point_N'],20)
  self.assertAlmostEqual(r['height_mm'],.6)
  self.assertGreater(r['height_mm'],r['p99_height_mm'])
 def test_significant_separated_component_is_kept(self):
  h=np.r_[np.linspace(0,1,500),np.linspace(5,10,9500)]
  r=select_height(h)
  self.assertEqual(r['removed_point_N'],0)
  self.assertEqual(r['retained_point_N'],10000)
 def test_sparse_continuous_tip_is_kept(self):
  h=np.r_[np.linspace(0,4,10000),np.linspace(4.001,5.2,100)]
  r=select_height(h)
  self.assertEqual(r['removed_point_N'],0)
  self.assertAlmostEqual(r['height_mm'],5.2)
 def test_low_and_intermediate_isolated_points_and_permutation(self):
  h=np.r_[[-2.,-1.9],np.linspace(0,1,10000),[2.],np.linspace(3,4,1000)]
  r=select_height(h[::-1]);self.assertEqual(r['removed_point_N'],3)
  self.assertAlmostEqual(r['height_mm'],4)
  np.testing.assert_allclose(np.sort(h[::-1][r['removed_indices']]),[-2,-1.9,2])
 def test_total_small_population_above_one_percent_not_silently_removed(self):
  h=np.r_[np.linspace(0,1,10000),[2.]*80,[3.]*80]
  r=select_height(h)
  self.assertEqual(r['removed_point_N'],0)
  self.assertEqual(r['filter_status'],'SMALL_COMPONENT_TOTAL_EXCEEDS_CAP')
class FullSpanContract(unittest.TestCase):
 def test_points_on_both_sides_contribute(self):
  r=select_height(np.linspace(-2,3,1001))
  self.assertAlmostEqual(r['height_mm'],5)
  self.assertAlmostEqual(r['retained_min_height_mm'],-2)
  self.assertAlmostEqual(r['retained_max_height_mm'],3)
 def test_base_offset_and_normal_reversal_do_not_change_span(self):
  h=np.r_[np.linspace(-2,3,10000),[8.]*20]
  r=select_height(h)
  for v in [h+40,-h,h-40]:
   other=select_height(v)
   self.assertAlmostEqual(r['height_mm'],other['height_mm'])
   np.testing.assert_array_equal(np.sort(r['removed_indices']),np.sort(other['removed_indices']))
 def test_cloud_wholly_below_plane_still_has_height(self):
  self.assertAlmostEqual(select_height(np.linspace(-8,-3,1001))['height_mm'],5)
if __name__=='__main__':unittest.main()
