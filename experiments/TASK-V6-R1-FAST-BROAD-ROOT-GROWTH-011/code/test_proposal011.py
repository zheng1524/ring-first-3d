from types import SimpleNamespace

import numpy as np

from proposal011 import broad_roots


def fixture(boundary=False, gap=True):
    body = dict(V=np.array([[0., 0., 3.], [1., 0., 3.],
                            [0., 1., 3.], [0., 0., 4.]]),
                F=np.array([[0, 1, 2], [0, 3, 1], [0, 2, 3], [1, 3, 2]]),
                F_solid=np.array([[0, 1, 2], [0, 3, 1], [0, 2, 3], [1, 3, 2]]),
                inferred_base_faces=np.zeros(4, bool),
                boundary_vertex=np.array([boundary, False, False, False]))
    pairs = dict(direction=np.array([1]), distance=np.array([3.]),
                 face=np.array([0]), bary=np.array([[.8, .1, .1]]),
                 source_uv=np.array([[3., 3.]]),
                 target_uv=np.array([[4., 3.]]))
    plus = np.zeros((8, 8), bool)
    plus[3, 4] = gap
    k = np.array([[20., 0., 4.], [0., 20., 4.], [0., 0., 1.]])
    c = np.eye(4)
    evidence = SimpleNamespace(
        base={f'video/raw_{i}': dict(pairs=pairs, R_plus=plus)
              for i in range(2)},
        gates=[SimpleNamespace(views=[dict(id=f'video/raw_{i}', video='video',
                                          K=k, C=c) for i in range(2)])])
    return body, evidence


def test_two_view_gap_proposes_one_material_root_without_four_view_gate():
    body, evidence = fixture()
    roots, audit = broad_roots(body, evidence)
    assert len(roots) == 1
    assert roots[0]['vertex'] == 0
    assert len(roots[0]['support_views']) == 2
    assert audit['evidence_rows_N'] == 2


def test_no_known_p1_gap_or_base_attachment_is_excluded():
    body, evidence = fixture(gap=False)
    assert broad_roots(body, evidence)[0] == []
    body, evidence = fixture(boundary=True)
    assert broad_roots(body, evidence)[0] == []
