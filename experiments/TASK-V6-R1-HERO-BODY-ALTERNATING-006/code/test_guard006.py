"""Ring provenance regressions, independent of GT and rendering dependencies."""
import hashlib
import unittest
import numpy as np
try:
    from guard006 import topology_provenance_gate
except ImportError:
    topology_provenance_gate = None


def geometry(faces, probes):
    faces = np.asarray(faces, np.int64)
    return dict(material_faces_N=len(faces),
                material_topology_sha256=hashlib.sha256(faces.astype('<i8').tobytes()).hexdigest(),
                material_ring=dict(probe_penetration_mm=np.asarray(probes, float),
                                   subdivisions=8, epsilon_mm=1e-6))


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(topology_provenance_gate, 'topology provenance guard is missing')
        self.original = np.array([[0, 1, 2], [1, 3, 2], [1, 4, 3]])
        self.candidate = np.array([[1, 4, 3], [0, 1, 2], [1, 5, 3]])
        self.mapping = dict(material_parent_face=np.array([2, 0, -1]),
                            original_material_face_N=3, replaced_material_face_id=1,
                            original_material_faces=self.original,
                            candidate_material_faces=self.candidate)
        self.initial = geometry(self.original, [[.2, .1], [0, 0], [.3, .2]])
        self.current = geometry(self.original, [[.1, .1], [0, 0], [.2, .1]])
        self.proposal = geometry(self.candidate, [[.2, .1], [.1, .1], [0, 0]])

    def check(self):
        return topology_provenance_gate(self.proposal, self.current, self.initial, self.mapping)

    def test_reordered_preserved_faces_pass(self):
        self.assertEqual(self.check(), [])

    def test_improved_current_is_not_reset_to_initial_ceiling(self):
        self.proposal['material_ring']['probe_penetration_mm'][1, 0] = .15
        self.assertIn('TOPOLOGY_PRESERVED_RING_WORSENING', self.check())

    def test_initial_ceiling_survives_a_worse_current(self):
        self.current['material_ring']['probe_penetration_mm'][0, 1] = .3
        self.proposal['material_ring']['probe_penetration_mm'][1, 1] = .2
        self.assertIn('TOPOLOGY_PRESERVED_RING_WORSENING', self.check())

    def test_new_surfaces_cannot_inherit_parent_penetration(self):
        self.proposal['material_ring']['probe_penetration_mm'][2, 0] = .01
        self.assertIn('TOPOLOGY_NEW_SURFACE_RING_PENETRATION', self.check())

    def test_post_seed_update_retains_original_and_current_probe_limits(self):
        self.current = geometry(self.candidate, [[.1, .1], [.1, .1], [0, 0]])
        self.assertIn('TOPOLOGY_PRESERVED_RING_WORSENING', self.check())

    def test_undeclared_original_face_loss_fails(self):
        self.mapping['material_parent_face'] = np.array([-1, 0, -1])
        self.assertIn('TOPOLOGY_ORIGINAL_FACE_RETENTION', self.check())

    def test_wrong_parent_triangle_fails(self):
        self.mapping['material_parent_face'] = np.array([0, 2, -1])
        self.assertIn('TOPOLOGY_ORIGINAL_TRIANGLE_CHANGED', self.check())

    def test_inconsistent_probe_domain_fails(self):
        self.proposal['material_ring']['subdivisions'] = 4
        self.assertIn('TOPOLOGY_PROBE_DOMAIN_CHANGED', self.check())

    def test_nonfinite_probes_fail(self):
        self.proposal['material_ring']['probe_penetration_mm'][2, 0] = np.nan
        self.assertIn('TOPOLOGY_INVALID_PROBES', self.check())

    def test_mapping_must_match_measured_topology(self):
        self.mapping['candidate_material_faces'] = self.candidate[::-1]
        self.assertIn('TOPOLOGY_MAPPING_HASH_MISMATCH', self.check())


if __name__ == '__main__':
    unittest.main()
