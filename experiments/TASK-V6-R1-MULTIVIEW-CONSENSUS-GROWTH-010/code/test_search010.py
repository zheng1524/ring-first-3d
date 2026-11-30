"""Direct metric length and independent ellipse initialization, not alpha mixing."""
import unittest
import numpy as np
import torch
import trimesh

from search010 import initial_grid, initialize_model


class DirectSweepStarts010(unittest.TestCase):
    def setUp(self):
        mesh = trimesh.creation.icosphere(subdivisions=1, radius=1.)
        V, F = np.asarray(mesh.vertices), np.asarray(mesh.faces)
        self.body = dict(V=V, F=F, F_solid=F,
                         inferred_base_faces=np.zeros(len(F), bool),
                         boundary_vertex=np.zeros(len(V), bool))
        vertex = int(np.argmax(V[:, 2]))
        patch = np.flatnonzero((F == vertex).any(1))
        self.seed = dict(vertex=vertex, patch=patch, delta_mm=np.array([0., 0., 1.]),
                         length_mm=1., support_views=['a', 'b', 'c', 'd'])

    def test_grid_has_real_long_lengths_and_two_radius_axes(self):
        grid = initial_grid(self.seed)
        self.assertEqual(len(grid), 18)
        self.assertEqual({x['length_factor'] for x in grid}, {1., 1.5, 2.})
        self.assertEqual({tuple(x['radius_factors']) for x in grid},
                         {(1., 1.), (.8, 1.2)})
        self.assertEqual({x['axis_angle_deg'] for x in grid}, {0., -10., 10.})
        model = initialize_model(self.body, self.seed,
                                 dict(length_factor=2., radius_factors=(.8, 1.2),
                                      axis_angle_deg=0.))
        with torch.no_grad():
            _, info = model.generate(torch.tensor(self.body['V'], dtype=torch.float64))
        control = model.control.detach().numpy()
        self.assertAlmostEqual(np.linalg.norm(control[-1]-control[0]), 2., places=5)
        axes = info['axes'][0].detach().numpy()
        self.assertGreater(axes[1], axes[0])
        self.assertAlmostEqual(axes[1]/axes[0], 1.5, places=5)


if __name__ == '__main__':
    unittest.main()
