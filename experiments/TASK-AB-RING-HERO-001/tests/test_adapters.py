import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'code'))


class AdapterTests(unittest.TestCase):
    def setUp(self):
        import adapters
        self.m = adapters

    def test_plane_homography_matches_ray_geometry(self):
        K = np.array([[500., 0, 319.5], [0, 500, 179.5], [0, 0, 1]])
        A = np.eye(4); B = np.eye(4); B[:3, 3] = [.8, .3, .1]
        uv = np.array([[10., 20.], [320., 180.], [600., 300.]])
        o = np.array([0., 0., 10.]); n = np.array([.1, 0., 1.]); n /= np.linalg.norm(n)
        V, ok = self.m.intersect_plane(uv, K, A, o, n)
        self.assertTrue(ok.all())
        H = self.m.plane_homography(K, A, K, B, o, n)
        q = (V - B[:3, 3]) @ B[:3, :3] @ K.T
        h = np.c_[uv, np.ones(len(uv))] @ H.T
        np.testing.assert_allclose(h[:, :2]/h[:, 2:], q[:, :2]/q[:, 2:], atol=1e-7)

    def test_negative_and_parallel_intersections_rejected(self):
        uv = np.array([[0., 0.], [1., 0.]])
        _, ok = self.m.intersect_plane(uv, np.eye(3), np.eye(4), [0, 0, -1], [0, 0, 1])
        self.assertFalse(ok.any())
        _, ok = self.m.intersect_plane(uv, np.eye(3), np.eye(4), [0, 1, 0], [0, 1, 0])
        self.assertFalse(ok.any())

    def test_identity_warp_preserves_support_and_colors(self):
        rgb = np.arange(360*640*3, dtype=np.uint8).reshape(360, 640, 3)
        support = np.zeros((360, 640), bool); support[20:30, 40:50] = True
        pred = self.m.warp_prediction(rgb, support, np.eye(3))
        np.testing.assert_array_equal(pred['valid'], support)
        np.testing.assert_array_equal(pred['RGBA'][support, :3], rgb[support])


if __name__ == '__main__':
    unittest.main()
