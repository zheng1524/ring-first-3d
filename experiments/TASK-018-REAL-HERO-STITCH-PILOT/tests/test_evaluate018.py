import unittest,importlib.util
from pathlib import Path
import numpy as np
CODE=Path(__file__).resolve().parents[1]/'code/evaluate018.py'
class EvalContracts(unittest.TestCase):
 def test_unobserved_backside_not_a_false_negative(self):
  self.assertTrue(CODE.exists(),'real evaluation adapter missing')
  sp=importlib.util.spec_from_file_location('evaluate018',CODE);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
  label=np.array([[1,1,1,0,2,0]])
  maps={'RAW':np.array([[True,False,False,False,False,False]]),'BODY_FIRST':np.array([[True,True,False,True,False,False]]),'STITCH_FIRST':np.array([[True,False,False,False,False,False]])}
  result=m.support_scores(label,maps,np.zeros_like(label,bool))
  self.assertEqual(result['STITCH_FIRST']['observed_domain_N'],2)
  self.assertEqual(result['STITCH_FIRST']['missing_in_observed_N'],1)
  self.assertEqual(result['STITCH_FIRST']['unobserved_foreground_N'],1)
  self.assertEqual(result['BODY_FIRST']['known_background_excess_N'],1)
 def test_empty_domain_stays_nan(self):
  self.assertTrue(CODE.exists(),'real evaluation adapter missing')
  sp=importlib.util.spec_from_file_location('evaluate018',CODE);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
  result=m.support_scores(np.zeros((1,1)),{'RAW':np.zeros((1,1),bool)},np.zeros((1,1),bool))
  self.assertTrue(np.isnan(result['RAW']['coverage_fraction']))
