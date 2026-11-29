import unittest
import numpy as np
from objective005 import Domain
class Gates(unittest.TestCase):
 def test_missing_never_rewards_dropout(self):
  d=Domain.__new__(Domain);old={'summary':dict(objective=2.,FIT_IoU=.9,hero_fit_invalid_N=0,FIT_foreground_missing_N=0,FIT_PQ_px=1.)};new={'summary':dict(old['summary'],objective=1.,hero_fit_invalid_N=1)}
  ok,reason=d.gate(new,old);self.assertFalse(ok);self.assertIn('HERO_MISSING',reason)
 def test_holdout_does_not_choose_candidate(self):
  d=Domain.__new__(Domain);old={'summary':dict(objective=2.,FIT_IoU=.9,hero_fit_invalid_N=0,FIT_foreground_missing_N=0,FIT_PQ_px=1.,HOLDOUT_IoU=.9)};new={'summary':dict(old['summary'],objective=1.,HOLDOUT_IoU=.1)}
  self.assertTrue(d.gate(new,old)[0])
if __name__=='__main__':unittest.main()
