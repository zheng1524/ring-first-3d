import unittest,importlib.util
from pathlib import Path
import numpy as np
FILE=Path(__file__).resolve().parents[1]/'code/evaluate017.py'
class EvaluationContracts(unittest.TestCase):
    def test_missing_pixels_cannot_improve_paired_domain(self):
        self.assertTrue(FILE.exists(),'paired evaluator missing')
        spec=importlib.util.spec_from_file_location('evaluate017',FILE);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        target=np.array([1.,2.,3.]);domain=np.ones(3,bool)
        maps={'one':np.array([2.,3.,4.]),'two':np.array([1.,np.inf,3.])}
        common,rows=m.paired_depth(target,domain,maps)
        np.testing.assert_array_equal(common,[True,False,True])
        self.assertEqual(rows['two']['missing_N'],1)
        self.assertEqual(rows['one']['common_N'],2)
        self.assertAlmostEqual(rows['one']['MAE_mm'],1.)
    def test_fully_occluded_is_not_evaluable(self):
        self.assertTrue(FILE.exists(),'paired evaluator missing')
        spec=importlib.util.spec_from_file_location('evaluate017',FILE);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        _,rows=m.paired_depth(np.array([1.]),np.array([False]),{'one':np.array([1.])})
        self.assertEqual(rows['one']['status'],'NOT_EVALUABLE')
        self.assertTrue(np.isnan(rows['one']['MAE_mm']))
    def test_adjacent_near_surface_is_not_observed_coverage(self):
        import evaluate017 as m
        self.assertTrue(hasattr(m,'surface_footprint'),'visibility footprint helper missing')
        mesh=dict(V=np.array([[0.,0.,5.],[1.,0.,5.],[0.,1.,5.]]),F=np.array([[0,1,2]]))
        points=np.array([[.2,.2,5.],[-.02,.2,5.]])
        observed=m.surface_footprint(points,mesh,dict(K=np.eye(3),C=np.eye(4)),.08)
        np.testing.assert_array_equal(observed,[True,False])
