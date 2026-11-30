import importlib.util
from pathlib import Path
import numpy as np
import pytest
import trimesh


def module():
    p = Path(__file__).with_name('topology006.py')
    assert p.exists(), 'Added connected stalk topology is not implemented'
    spec = importlib.util.spec_from_file_location('topology006', p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def fixture():
    mesh = trimesh.creation.icosphere(subdivisions=1, radius=2.)
    return np.asarray(mesh.vertices), np.asarray(mesh.faces)


def test_added_stalk_is_connected_closed_and_preserves_original_geometry():
    V, F = fixture()
    face = 7
    vector = trimesh.triangles.normals(V[F])[0][face] * .6
    body, mapping = module().extrude_stalk(V, F, F, np.zeros(len(F), bool), face, vector, rings=3)
    mesh = trimesh.Trimesh(body['V'], body['F_solid'], process=False)
    assert mesh.is_watertight and mesh.is_winding_consistent
    assert len(mesh.split()) == 1
    assert len(body['V']) == len(V) + 9
    assert len(body['F']) == len(F) + 18
    assert mesh.volume > trimesh.Trimesh(V, F, process=False).volume
    assert mesh.area_faces.min() > 1e-9
    np.testing.assert_array_equal(body['V'][:len(V)], V)
    keep = np.arange(len(F)) != face
    np.testing.assert_array_equal(body['F'][:keep.sum()], F[keep])
    np.testing.assert_array_equal(mapping['material_parent_face'][:keep.sum()], np.flatnonzero(keep))
    assert np.all(mapping['material_parent_face'][keep.sum():] == -1)
    assert mapping['replaced_material_face_id'] == face
    np.testing.assert_array_equal(mapping['original_material_faces'], F)
    np.testing.assert_array_equal(mapping['candidate_material_faces'], body['F'])
    assert len(mapping['new_vertex_ids']) == 9
    assert mapping['attachment_original_vertex_ids'].tolist() == F[face].tolist()


def test_cap_identity_is_preserved_and_cannot_be_grown():
    V, Fs = fixture()
    cap = np.zeros(len(Fs), bool)
    cap[-4:] = True
    F = Fs[~cap]
    vector = trimesh.triangles.normals(V[F])[0][1] * .3
    body, mapping = module().extrude_stalk(V, F, Fs, cap, 1, vector)
    np.testing.assert_array_equal(body['F_solid'][body['inferred_base_faces']], Fs[cap])
    assert body['inferred_base_faces'].sum() == cap.sum()
    assert not body['inferred_base_faces'][mapping['new_solid_face_ids']].any()


def test_reject_inward_zero_and_degenerate_directions():
    V, F = fixture()
    n = trimesh.triangles.normals(V[F])[0][0]
    for vector in [np.zeros(3), -n*.3, np.array([np.nan, 0, 0])]:
        with pytest.raises(ValueError):
            module().extrude_stalk(V, F, F, np.zeros(len(F), bool), 0, vector)
    with pytest.raises(ValueError):
        module().extrude_stalk(V, F, F, np.zeros(len(F), bool), 0, n*.3, rings=0)


def test_no_duplicate_internal_root_triangle_or_duplicate_vertices():
    V, F = fixture()
    n = trimesh.triangles.normals(V[F])[0][9]
    body, mapping = module().extrude_stalk(V, F, F, np.zeros(len(F), bool), 9, n*.45)
    assert not np.any(np.all(np.sort(body['F_solid'],axis=1)==np.sort(F[9]),axis=1))
    assert len(np.unique(np.round(body['V'],12), axis=0)) == len(body['V'])
    tri = np.sort(body['F_solid'],axis=1)
    assert len(np.unique(tri,axis=0)) == len(tri)


def test_outward_candidate_selects_material_face_and_filters_pinned_root():
    V, F = fixture()
    normal = trimesh.triangles.normals(V[F])[0]
    fid = 7
    X = V[F[fid]].mean(0) + normal[fid]*.5
    rows = [{'world': X, 'kind':'HERO', 'source':0, 'sample':3, 'directions':2}]
    candidates = module().candidates_from_points(V, F, rows, pin=np.zeros(len(V),bool))
    assert candidates and candidates[0]['face_id'] == fid
    assert np.dot(candidates[0]['vector_mm'], normal[fid]) > 0
    assert candidates[0]['anatomical_stalk_identity_verified'] is False
    pin = np.ones(len(V),bool)
    assert module().candidates_from_points(V, F, rows, pin=pin) == []
