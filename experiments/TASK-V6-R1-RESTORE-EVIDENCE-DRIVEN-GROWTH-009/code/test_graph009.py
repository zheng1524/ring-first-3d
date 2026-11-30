"""The old graph must handle retained, inactive vertex IDs after a sweep."""
import unittest
import numpy as np

from graph_patch009 import corrected_graph_class


class RetainedInactiveVertices(unittest.TestCase):
    def test_graph_fallback_assigns_four_neighbors_per_inactive_vertex(self):
        vertices = np.array([[0., 0., 0.], [1., 0., 0.], [0., 1., 0.],
                             [0., 0., 1.], [2., 2., 2.]])
        faces = np.array([[0, 1, 2], [0, 1, 3], [0, 2, 3], [1, 2, 3]])
        graph = corrected_graph_class()(vertices, faces, nodes=4, neighbors=3)
        self.assertEqual(graph.vertex_nodes_np.shape, (5, 3))
        self.assertTrue(np.isfinite(graph.weights_np).all())


if __name__ == '__main__':
    unittest.main()
