"""Small denominator and view-selection checks for the 003 review adapter."""
import unittest
import importlib.util
import numpy as np

class ReviewTests(unittest.TestCase):
 def module(self):
  self.assertIsNotNone(importlib.util.find_spec('review003'), 'review adapter is missing')
  import review003
  return review003
 def test_invalid_cap_and_cut_samples_keep_fixed_denominator(self):
  m=self.module()
  row=m.depth_metrics(np.array([2.,np.inf,3.,4.]),np.array([0,99,1,0]),np.array([False,True]),np.array([10.,10.,10.,3.]),np.array([2.1,2.,3.,4.]),0.,np.array([False,True,False,True]),np.array([False,True,False,True]))
  self.assertEqual((row['fixed_N'],row['valid_N'],row['invalid_N']),(4,1,3))
  self.assertEqual(row['cap_only_N'],1)
  self.assertEqual(row['no_intersection_N'],1)
  self.assertEqual(row['original_on_cut_side_N'],2)
  self.assertAlmostEqual(row['MAE_mm'],.1)
 def test_no_hits_is_not_evaluable(self):
  row=self.module().depth_metrics(np.array([np.inf]),np.array([99]),np.array([False]),np.array([10.]),np.array([2.]),0.,np.array([False]),np.array([False]))
  self.assertIsNone(row['MAE_mm'])
  self.assertEqual(row['status'],'NOT_EVALUABLE')
 def test_thin_retained_body_section_is_above_cut_plane(self):
  m=self.module();self.assertTrue(hasattr(m,'section_origin'), 'retained-body section origin is missing')
  body=dict(V=np.array([[0.,0.,-2.],[-1.,-1.,.2],[1.,-1.,.2],[0.,1.,.4]]),F=np.array([[1,2,3]]))
  origin=m.section_origin(body)
  self.assertGreater(origin[2],.2)
  self.assertLess(origin[2],.4)
 def test_selected_views_keep_both_roles_and_unique_frames(self):
  frames=[dict(case=case,id=str(i),role=role,index=i) for case in ['a','b'] for role in ['FIT','HOLDOUT'] for i in range(10)]
  selected=self.module().select_frames(frames)
  self.assertEqual(len(selected),6)
  self.assertEqual({f['role'] for f in selected},{'FIT','HOLDOUT'})
  self.assertEqual(len({(f['case'],f['role'],f['id']) for f in selected}),6)
  self.assertEqual({f['case'] for f in selected},{'a','b'})

if __name__=='__main__':unittest.main()
