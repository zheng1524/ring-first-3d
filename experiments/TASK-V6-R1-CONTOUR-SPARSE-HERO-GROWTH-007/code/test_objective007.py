import numpy as np
import torch
from objective007 import sparse_axial_loss, anchor_statistics

def test_sparse_axis_gradient_and_missing_denominator():
 V=torch.tensor([[-1.,-1.,2.],[1.,-1.,2.],[0.,1.,2.]],dtype=torch.float64,requires_grad=True)
 F=np.array([[0,1,2]])
 rows=[dict(ray=[0,0,0,0,0,1],raw_D=3.,b003=0.,weight=.5),dict(ray=[4,0,0,0,0,1],raw_D=3.,b003=0.,weight=.5)]
 assignments=dict(face=np.array([0,-1]),valid=np.array([True,False]))
 loss=sparse_axial_loss(V,F,rows,assignments,.2)
 loss.backward()
 assert V.grad[:,2].sum()<0
 stats=anchor_statistics(np.array([2.,np.inf]),rows,.2)
 assert stats['fixed_N']==2 and stats['valid_N']==1
 assert np.isfinite(stats['complete_loss']) and stats['complete_loss']>10

def test_weighted_loss_uses_frozen_raw_depth():
 V=torch.tensor([[-1.,-1.,2.],[1.,-1.,2.],[0.,1.,2.]],dtype=torch.float64,requires_grad=True)
 rows=[dict(ray=[0,0,0,0,0,1],raw_D=2.3,b003=.3,weight=1.)]
 out=sparse_axial_loss(V,np.array([[0,1,2]]),rows,dict(face=np.array([0]),valid=np.array([True])),.2)
 assert abs(float(out))<1e-12
 assert rows[0]['raw_D']==2.3

def test_resized_K_pixel_centers():
 from objective007 import resize_K
 K=np.array([[500.,0.,319.5],[0.,500.,179.5],[0.,0.,1.]])
 q=resize_K(K,(360,640),(108,192))
 assert np.allclose(q[:2,2],[95.5,53.5])
