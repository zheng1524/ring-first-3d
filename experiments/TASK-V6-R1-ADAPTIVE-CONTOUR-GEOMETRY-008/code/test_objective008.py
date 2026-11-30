import unittest
import numpy as np
import torch
from objective008 import region_terms, resize_K, balanced_weights, solve_consensus, Domain, DEFAULTS

class ObjectiveContract(unittest.TestCase):
 def test_signed_region_drives_both_missing_and_excess(self):
  a=torch.tensor([[.2,.8]],dtype=torch.float64,requires_grad=True)
  y=torch.tensor([[1.,0.]],dtype=torch.float64); known=torch.ones_like(y)
  rp,rm=region_terms(a,y,known);(.5*(rp+rm)).backward()
  self.assertLess(a.grad[0,0],0);self.assertGreater(a.grad[0,1],0)
  self.assertAlmostEqual(float(rp),float(rm))
 def test_unknown_never_supplies_negative_evidence(self):
  a=torch.tensor([[.8,.8]],requires_grad=True);y=torch.zeros_like(a);k=torch.tensor([[0.,1.]])
  sum(region_terms(a,y,k)).backward();self.assertEqual(float(a.grad[0,0]),0.)
 def test_resize_pixel_centers(self):
  K=np.array([[400,0,319.5],[0,400,179.5],[0,0,1.]])
  q=np.array([2.,1.,10.]);uv=(K@q)[:2]/q[2];new=resize_K(K,(360,640),(108,192));un=(new@q)[:2]/q[2]
  np.testing.assert_allclose(un,(uv+.5)*.3-.5)
 def test_no_phenotype_or_name_dependence(self):
  C=np.eye(4);D=C.copy();D[:3,2]=[1.,0.,0.]
  f=[dict(case='Ip10.3',C=C),dict(case='Ip10.3',C=C),dict(case='IIa4.5',C=D)]
  g=[dict(case='random-a',C=C),dict(case='random-a',C=C),dict(case='random-b',C=D)]
  np.testing.assert_array_equal(balanced_weights(f),balanced_weights(g));np.testing.assert_allclose(balanced_weights(f),[.25,.25,.5])
 def test_consistency_distinguishes_same_from_opposed_residuals(self):
  J=np.array([[[1.,0,0],[0,1.,0]],[[0,1.,0],[0,0,1.]]]);d=np.array([.2,.3,.4]);r=J@d
  x=solve_consensus(J,r);np.testing.assert_allclose(x['delta'],d);self.assertLess(x['relative_residual'],1e-10);self.assertEqual(x['rank'],3)
  J=np.repeat(J[:1],2,axis=0);r=np.array([[1.,1.],[-1.,-1.]])
  self.assertGreater(solve_consensus(J,r)['relative_residual'],.99)

 def test_both_visible_contour_directions_have_derivatives(self):
  dm=Domain.__new__(Domain);dm.cfg=dict(DEFAULTS);dm.frames=[dict(case='a',id='frame',K=np.diag([10.,10.,1.]),C=np.eye(4))];dm.F=np.array([[0,1,2]]);dm.native=[dict(shape=(10,10))]
  pairs=dict(accepted=np.array([True,True]),face=np.array([0,0]),bary=np.array([[1.,0,0],[0,1.,0]]),direction=np.array([0,1]),target_uv=np.array([[.25,0],[.75,0]]),target_normal=np.array([[1.,0],[1.,0]]))
  dm.assignments={'a/frame':dict(pairs=pairs,sdf=np.zeros((10,10)))}
  q=torch.tensor([[0.,0,10],[1.,0,10],[0,1.,10]],dtype=torch.float64,requires_grad=True)
  dm._contour(q,0).backward();self.assertLess(q.grad[0,0],0);self.assertGreater(q.grad[1,0],0)
  pairs['accepted'][:]=False;self.assertGreater(float(dm._contour(q,0)),0)
 def test_minor_reliable_view_fluctuation_allowed_only_with_global_gain(self):
  dm=Domain.__new__(Domain);dm.cfg=dict(DEFAULTS);dm._initial={}
  def ev(obj,iou,bound):return dict(native=True,objective=obj,anchors={'missing_N':0},frames=[dict(id='any',role='FIT',IoU=iou,Boundary_MAE_px=bound)])
  base=ev(1.,.9,2.);new=ev(.95,.895,2.5)
  self.assertTrue(dm.accept(new,base,base)[0]);self.assertFalse(dm.accept(ev(1.01,.895,2.5),base,base)[0]);self.assertFalse(dm.accept(ev(.9,.88,2.5),base,base)[0])
  new['anchors']['missing_N']=1;self.assertFalse(dm.accept(new,base,base)[0]);dm.cfg['anchor_weight']=0.;self.assertTrue(dm.accept(new,base,base)[0])

 def test_depth_consensus_requires_independent_evidence_and_valid_face(self):
  import objective008 as o
  self.assertTrue(hasattr(o,'depth_consensus_mask'),'missing independent depth support adapter')
  F=np.array([[0,1,2],[1,2,3]]);rows=[dict(independent_depth_agreement_N=1,independent_depth_contradiction_N=0),dict(independent_depth_agreement_N=3,independent_depth_contradiction_N=0)]
  amap=dict(face=np.array([0,1]),valid=np.array([True,True]))
  mask,receipt=o.depth_consensus_mask(F,rows,amap,4)
  np.testing.assert_array_equal(mask,[False,True,True,True]);self.assertEqual(receipt['eligible_anchor_N'],1)
  amap['valid'][1]=False;self.assertFalse(o.depth_consensus_mask(F,rows,amap,4)[0].any())
 def test_duplicate_camera_directions_do_not_count_as_multiview(self):
  import objective008 as o
  self.assertTrue(hasattr(o,'direction_spread'),'missing angular evidence adapter')
  active=np.ones((3,2),bool);axes=np.array([[0,0,1.],[0,0,1.],[0,0,1.]])
  np.testing.assert_allclose(o.direction_spread(active,axes),0)
  axes[2]=[np.sin(np.deg2rad(15)),0,np.cos(np.deg2rad(15))]
  self.assertTrue((o.direction_spread(active,axes)>=14.99).all())

if __name__=='__main__':unittest.main()
