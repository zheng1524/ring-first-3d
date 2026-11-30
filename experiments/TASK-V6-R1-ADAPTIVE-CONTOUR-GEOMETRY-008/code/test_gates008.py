import unittest
import numpy as np
from gates008 import contact_rows, dense_compare, mapped_probe_limits
class SafetyTests(unittest.TestCase):
 def test_contact_uses_stricter_initial_and_current(self):
  r=contact_rows(np.array([-.1,.02]),np.array([-.2,.03]),np.array([[1.,0,0],[0,1,0]]),.08,1e-5)
  np.testing.assert_allclose(r['lower_mm'],[-1e-5,-.02001])
 def test_dense_new_faces_have_zero_penetration_allowance(self):
  f=np.array([[0,1,2]]); nf=np.array([[0,1,2],[1,2,3]])
  why=dense_compare(np.array([-.099,-.001]),np.array([-.1]),np.array([-.2]),nf,f,f,1e-5)
  self.assertIn('NEW_DENSE_CAD_PENETRATION',why)
 def test_mapped_kept_faces_keep_stricter_budget(self):
  f=np.array([[0,1,2],[1,2,3]])
  self.assertEqual(dense_compare(np.array([-.05]),np.array([-.1,.2]),np.array([-.2,.1]),f[:1],f,f,1e-5),[])
 def test_new_topology_probe_budgets_are_mapped(self):
  f=np.array([[0,1,2]]);new=np.array([[0,1,2],[1,2,3]])
  self.assertEqual(mapped_probe_limits(np.array([[.02,0],[0,0]]),np.array([[.03,0],[0,0]]),np.array([[.04,0]]),new,new,f,1e-5),[])
  self.assertTrue(mapped_probe_limits(np.array([[.02,0],[.001,0]]),np.array([[.03,0],[0,0]]),np.array([[.04,0]]),new,new,f,1e-5))
if __name__=='__main__':unittest.main()
