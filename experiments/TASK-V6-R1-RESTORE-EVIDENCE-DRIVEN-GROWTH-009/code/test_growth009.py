"""Regression checks for the 009 observation gate; no GT or scientific scene."""
import unittest
import numpy as np

from growth009 import eligible, select_persistent_seeds


class GrowthGate009(unittest.TestCase):
    def setUp(self):
        self.context = dict(same_topology_completed=True, attempted_steps=8,
                            accepted_relative_improvement=.0953,
                            severe_initial_CAD=False)
        self.faces = np.array([[0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 5]])
        self.seed = dict(vertex=0, patch=[0, 1, 2, 3],
                         support_views=['a', 'b', 'c', 'd'], length_mm=.8)
        self.audit = dict(seed_diagnostics=[dict(vertex=i) for i in range(6)])

    def test_global_gain_does_not_veto_persistent_local_gap(self):
        seeds, log = select_persistent_seeds(self.faces, self.audit,
                                              [self.seed], {'a', 'b', 'c', 'd'})
        self.assertEqual(len(seeds), 1)
        self.assertEqual(log[0]['persistent_vertices_N'], 6)
        self.assertTrue(eligible(self.context, seeds)[0])

    def test_unknown_or_unmeasured_gap_does_not_force_growth(self):
        seeds, _ = select_persistent_seeds(self.faces, dict(seed_diagnostics=[]),
                                            [self.seed], {'a', 'b', 'c', 'd'})
        self.assertEqual(seeds, [])
        self.assertEqual(eligible(self.context, seeds)[1], ['NO_VALID_SEED'])
        seeds, _ = select_persistent_seeds(self.faces, self.audit,
                                            [self.seed], {'a', 'b'})
        self.assertEqual(seeds, [])

    def test_severe_initial_cad_fails_before_proposal(self):
        ok, reasons = eligible(dict(self.context, severe_initial_CAD=True),
                               [self.seed])
        self.assertFalse(ok)
        self.assertIn('SEVERE_INITIAL_CAD', reasons)


if __name__ == '__main__':
    unittest.main()
