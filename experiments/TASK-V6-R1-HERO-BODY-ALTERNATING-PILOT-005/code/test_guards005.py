"""Pure geometric controls; generated fixtures contain no case or GT data."""
import importlib.util
from pathlib import Path
import unittest
import numpy as np
import trimesh

PATH = Path(__file__).with_name('guards005.py')


class GuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.guard = None
        if PATH.exists():
            spec = importlib.util.spec_from_file_location('guards005', PATH)
            cls.guard = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(cls.guard)

    def setUp(self):
        self.assertIsNotNone(self.guard, 'guards005 pure geometry API not implemented')
        self.cad = trimesh.creation.box(extents=[4., 4., 4.])

    def measure(self, V, F, **kwargs):
        return self.guard.measure_geometry(V, F, F, self.cad.vertices, self.cad.faces, **kwargs)

    def test_true_triangle_interior_detected_when_vertices_outside(self):
        # All vertices lie beyond a CAD side; the triangle interior crosses it.
        V = np.array([[-3., -3., 0.], [3., -3., 0.], [0., 4., 0.]])
        F = np.array([[0, 1, 2]])
        r = self.measure(V, F, subdivisions=8)['material_ring']
        self.assertGreater(r['area_mm2'], 1.)
        self.assertGreater(r['max_depth_mm'], .25)
        self.assertTrue(r['severe_numeric'])
        self.assertLessEqual(r['area_lower_bound_mm2'], r['area_mm2'])
        self.assertGreaterEqual(r['area_upper_bound_mm2'], r['area_mm2'])

    def test_connected_components_use_shared_edges(self):
        V = np.array([[-1., -1., 0.], [0., -1., 0.], [0., 0., 0.], [-1., 0., 0.], [.5, .5, 0.], [1., .5, 0.], [.5, 1., 0.]])
        F = np.array([[0, 1, 2], [0, 2, 3], [4, 5, 6]])
        r = self.measure(V, F)['material_ring']
        self.assertEqual(r['penetrating_component_N'], 2)
        self.assertAlmostEqual(r['largest_component_area_mm2'], 1.)
        self.assertAlmostEqual(r['area_mm2'], 1.125)

    def test_shared_vertices_excluded_and_real_crossing_detected(self):
        V = np.array([[0., 0., 0.], [2., 0., 0.], [0., 2., 0.], [.5, .5, -1.], [.5, .5, 1.], [1., .5, 0.]])
        F = np.array([[0, 1, 2], [3, 4, 5]])
        r = self.measure(V, F)
        self.assertEqual(r['self_intersection_pairs_N'], 1)
        box = trimesh.creation.box()
        r = self.measure(box.vertices + 10., box.faces)
        self.assertEqual(r['self_intersection_pairs_N'], 0)

    def test_existing_penetration_unchanged_allowed_and_worse_rejected(self):
        m = trimesh.creation.icosphere(subdivisions=1, radius=.5)
        base = self.measure(m.vertices + [2.4, 0., 0.], m.faces)
        self.assertTrue(self.guard.accept_geometry(base, base, base)[0])
        worse = self.measure(m.vertices + [2.2, 0., 0.], m.faces)
        ok, reasons = self.guard.accept_geometry(worse, base, base)
        self.assertFalse(ok)
        self.assertIn('RING_PENETRATION_WORSENING', reasons)
        better = self.measure(m.vertices + [3., 0., 0.], m.faces)
        self.assertTrue(self.guard.accept_geometry(better, base, base)[0])

    def test_reverse_CAD_containment_catches_disjoint_enclosing_surfaces(self):
        m = trimesh.creation.icosphere(subdivisions=1, radius=5.)
        baseline = self.measure(m.vertices + [15., 0., 0.], m.faces)
        enclosing = self.measure(m.vertices, m.faces)
        self.assertIn('reverse_CAD_inside_body', enclosing)
        self.assertEqual(enclosing['material_ring']['area_mm2'], 0.)
        reverse = enclosing['reverse_CAD_inside_body']
        self.assertGreater(reverse['area_mm2'], 1.)
        self.assertGreater(reverse['max_depth_mm'], .25)
        ok, reasons = self.guard.accept_geometry(enclosing, baseline, baseline)
        self.assertFalse(ok)
        self.assertIn('REVERSE_CAD_CONTAINMENT_WORSENING', reasons)
        self.assertTrue(self.guard.accept_geometry(enclosing, enclosing, enclosing)[0])
        self.assertTrue(self.guard.accept_geometry(baseline, enclosing, enclosing)[0])

    def test_compact_drops_probes_but_preserves_material_face_evidence(self):
        m = trimesh.creation.icosphere(subdivisions=1, radius=5.)
        metrics = self.measure(m.vertices, m.faces)
        self.assertTrue(hasattr(self.guard, 'compact_geometry'))
        reverse = metrics['reverse_CAD_inside_body']
        self.assertIsInstance(reverse['probe_penetration_mm'], np.ndarray)
        self.assertEqual(reverse['probe_penetration_mm'].shape, (len(self.cad.faces), 7))
        compact = self.guard.compact_geometry(metrics)
        self.assertNotIn('probe_penetration_mm', compact['material_ring'])
        self.assertNotIn('probe_penetration_mm', compact['reverse_CAD_inside_body'])
        self.assertIn('face_area_mm2', compact['material_ring'])
        self.assertIn('probe_penetration_mm', metrics['reverse_CAD_inside_body'])

    def test_base_plane_flip_and_stretch(self):
        V = np.array([[0., 0., 0.], [1., 0., 0.], [0., 1., 0.]])
        F = np.array([[0, 1, 2]])
        changed = V.copy(); changed[2] = [0., -2., -.2]
        r = self.measure(changed, F, reference_V=V, base_plane=[0., 0., 1., 0.], base_vertex_mask=np.ones(3, bool))
        self.assertEqual(r['normal_flip_N'], 1)
        self.assertGreater(r['edge_stretch_max'], 1.5)
        self.assertAlmostEqual(r['base_max_abs_mm'], .2)
        self.assertAlmostEqual(r['base_min_height_mm'], -.2)

    def test_nonfinite_and_degenerate_cannot_pass(self):
        V = np.array([[0., 0., 0.], [1., 0., 0.], [2., 0., 0.]])
        F = np.array([[0, 1, 2]])
        r = self.measure(V, F)
        self.assertEqual(r['degenerate_faces_N'], 1)
        ok, reasons = self.guard.accept_geometry(r, r, r)
        self.assertFalse(ok)
        self.assertIn('PREEXISTING_DEGENERATE_BASELINE', reasons)
        V[0, 0] = np.nan
        with self.assertRaises(ValueError):
            self.measure(V, F)


if __name__ == '__main__':
    unittest.main(verbosity=2)
