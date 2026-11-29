"""No case data or GT: bounded common-mode and independent evidence contracts."""
import unittest
import numpy as np
from source005 import bounded_delta,evidence_mask,fit_source_mask,fit_pairs,source_fit_mask,source_fit_weights

class SourceReview(unittest.TestCase):
 def test_no_evidence_retains_start(self):
  b=np.array([.2,-.3]);d,info=bounded_delta(np.empty((0,2)),np.empty(0),np.empty(0),b,np.ones(2)/2,np.ones(2,bool))
  self.assertTrue(np.array_equal(d,np.zeros(2)));self.assertEqual(info['status'],'NO_RELATIVE_EVIDENCE')
 def test_bound_and_real_relative_reduction(self):
  A=np.array([[-1.,1.]]*20);e=np.full(20,.3);b=np.array([.39,-.39]);d,info=bounded_delta(A,e,np.ones(20)/20,b,np.ones(2)/2,np.ones(2,bool))
  self.assertTrue(np.all(abs(d)<=.05+1e-12));self.assertTrue(np.all(abs(b+d)<=.4+1e-12));self.assertLess(np.mean(abs(e+A@d)),np.mean(abs(e)));self.assertTrue(info['accepted'])
 def test_missing_background_never_authorizes(self):
  allow=evidence_mask(np.array([20,20,20,20]),np.array([0,20,20,20]),np.array([.02,.02,.02,.05]),np.array([.02,-.02,.01,-.05]))
  self.assertEqual(allow.tolist(),[False,False,True,False])
 def test_holdout_source_and_incident_pairs_excluded(self):
  sources=[dict(meta=dict(case='v',reference=i,raw_target=i*10,support=[])) for i in (1,2,3)]
  frames=[dict(case='v',index=1,id='raw_000010',role='FIT'),dict(case='v',index=2,id='raw_000020',role='HOLDOUT')]
  mask=fit_source_mask(sources,frames)
  self.assertEqual(mask.tolist(),[True,False,True])
  rows=[dict(i=0,j=1),dict(i=1,j=2),dict(i=0,j=2)]
  self.assertEqual(fit_pairs(rows,mask),[rows[2]])
  A=np.array([[-1.,0.,1.]]*20)
  d,_=bounded_delta(A,np.full(20,.1),np.ones(20)/20,np.zeros(3),np.ones(3)/3,mask)
  self.assertEqual(d[1],0.)
  self.assertGreater(d[0],0.)
 def test_raw_support_identity_not_camera_index(self):
  frames=[dict(case='v',index=1,id='raw_000035',RGB='/x/raw_000035.png',role='HOLDOUT')]
  rows=[(0,0,[35]),(35,99,[1]),(4,35,[]),(1,35,[]),(6,90,[70])]
  sources=[dict(meta=dict(case='v',reference=i,raw_target=t,support=s),C=np.eye(4)) for i,t,s in rows]
  self.assertEqual(source_fit_mask(frames,sources).tolist(),[False,True,False,False,True])
  w=source_fit_weights(frames,sources)
  self.assertTrue(np.all(w[[0,2,3]]==0));self.assertAlmostEqual(float(w.sum()),1.)
  self.assertTrue(np.all(w[[1,4]]>0))
 def test_inactive_source_stays_fixed(self):
  d,_=bounded_delta(np.array([[-1.,1.]]*20),np.full(20,.1),np.ones(20)/20,np.zeros(2),np.ones(2)/2,np.array([True,False]))
  self.assertEqual(d[1],0.);self.assertGreater(d[0],0.)

if __name__=='__main__':unittest.main()
