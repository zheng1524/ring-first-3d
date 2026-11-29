import unittest
import numpy as np
from alignment003 import relative_fit,working_body,apply_axial,crossview_score

class Contracts(unittest.TestCase):
 def test_Q_outer_bound_checks_other_camera_not_source_invariance(self):
  C=np.eye(4);C[0,3]=-1.;K=np.diag([10.,10.,1.]);f=dict(C=C,K=K,role='FIT')
  source=dict(rays=np.array([[0.,0,0,0,0,1]]),D=np.array([5.]))
  row=dict(i=0,frame=f,ids=np.array([0]),distance=np.zeros((10,10)),P_valid=np.array([False]),Q_valid=np.array([True]),Q_target=np.array([[2.,0.]]),Q_normal=np.array([[1.,0.]]),Q_hi=np.array([0.]))
  a=crossview_score([row],[source],np.array([0.]));b=crossview_score([row],[source],np.array([.4]))
  self.assertEqual(a['DXY_outer_bounds']['FIT']['Q']['fixed_N'],1)
  self.assertEqual(a['DXY_outer_bounds']['FIT']['Q']['mean_excess_px'],0.)
  self.assertGreater(b['DXY_outer_bounds']['FIT']['Q']['mean_excess_px'],.1)
  self.assertEqual(b['DXY_outer_bounds']['FIT']['P']['status'],'NOT_EVALUABLE')
 def test_opposite_offsets_preserve_common_shape(self):
  # Fixed point-to-plane observations contain a shared non-ellipsoid bump;
  # differences cancel it, unlike an attraction-to-ellipsoid residual.
  A=np.tile([-1.,1.],(40,1));offset=np.full(40,.24)
  d,info=relative_fit(A,offset,np.ones(40)/40,np.zeros(2),np.array([.5,.5]))
  self.assertLess(abs(d[0]-.12),.025);self.assertLess(abs(d[1]+.12),.025)
  bump=np.sin(np.arange(40)*.2)*.3
  corrected=np.c_[bump+.12-d[0],bump-.12-d[1]]
  np.testing.assert_allclose(corrected.mean(1),bump,atol=1e-10)
 def test_no_overlap_retains_previous_bias(self):
  d,info=relative_fit(np.zeros((0,2)),np.zeros(0),np.zeros(0),np.array([.2,-.1]),np.array([.5,.5]))
  np.testing.assert_array_equal(d,[0,0])
 def test_total_and_increment_bounds(self):
  d,_=relative_fit(np.tile([-1.,1.],(40,1)),np.full(40,2.),np.ones(40)/40,np.array([.39,-.39]),np.array([.5,.5]))
  self.assertLessEqual(abs(d).max(),.15);self.assertLessEqual(abs(np.array([.39,-.39])+d).max(),.400000001)
 def test_axial_bias_does_not_change_pixels(self):
  C=np.eye(4);X=np.array([[1.,2,5],[2.,-1,4.]])
  Y=apply_axial(X,C,.1)
  np.testing.assert_allclose(X[:,:2]/X[:,2,None],Y[:,:2]/Y[:,2,None]);np.testing.assert_allclose(X[:,2]-Y[:,2],.1)
 def test_direction_and_empty_cut(self):
  p=np.r_[0,0,0,np.zeros(3),np.zeros(3)]
  g,b=working_body(p,dict(plane=[0,0,1,0],direction_supported=False,status='WEAK'))
  self.assertFalse(b['apply'])
  g,b=working_body(p,dict(plane=[0,0,1,0],direction_supported=True,status='WEAK'))
  self.assertTrue(b['apply']);self.assertTrue(g['inferred_base_faces'].any())
  g,b=working_body(p,dict(plane=[0,0,1,0],direction_supported=False,camera_positive_fraction=1.,protrusion_p80_mm=.06,status='WEAK'))
  self.assertTrue(b['apply'])  # Thin low protrusion does not erase camera-side orientation.
  g,b=working_body(p,dict(plane=[0,0,1,-3],direction_supported=True,status='WEAK'))
  self.assertFalse(b['apply']);self.assertEqual(b['working_status'],'INVALID_CUT_FALLBACK')
if __name__=='__main__':unittest.main()
