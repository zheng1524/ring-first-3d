import unittest
import numpy as np

from physical010 import probe_barycentric, minimum_displacement


class ContactRepair010(unittest.TestCase):
    def test_probe_index_uses_measured_subdivision(self):
        bary = probe_barycentric(30, subdivisions=6)
        self.assertAlmostEqual(float(bary.sum()), 1.)
        with self.assertRaises(ValueError):
            probe_barycentric(30, subdivisions=4)

    def test_same_face_same_probe_minimum_change_has_positive_margin(self):
        bary = probe_barycentric(13)
        self.assertAlmostEqual(float(bary.sum()), 1.)
        self.assertTrue((bary >= 0).all())
        normal = np.array([0., 0., 1.])
        displacement = minimum_displacement(bary, normal, .0005)
        self.assertEqual(displacement.shape, (3, 3))
        self.assertAlmostEqual(float(bary @ displacement[:, 2]), .0005, places=9)
        self.assertLess(float(np.linalg.norm(displacement, axis=1).max()), .002)


if __name__ == '__main__':
    unittest.main()
