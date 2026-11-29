"""Pure mesh guards: actual CAD triangle queries and Open3D triangle intersections.

No files, case selection, cameras, or GT are read here. Surface area is a fixed
equal-area subtriangle-centroid quadrature, explicitly accompanied by geometric
lower/upper bounds. Positive penetration is minus closed-CAD signed distance.
"""
import hashlib
import numpy as np
import open3d as o3d
import trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components


def _mesh(V, F):
    return o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(V), o3d.utility.Vector3iVector(F))


def _quadrature(n):
    """n² equal-area subtriangles in barycentric coordinates; no learned samples."""
    triangles = []
    def bary(i, j):
        return np.array([i / n, j / n, 1 - (i + j) / n])
    for i in range(n):
        for j in range(n - i):
            triangles.append([bary(i, j), bary(i + 1, j), bary(i, j + 1)])
            if i + j < n - 1:
                triangles.append([bary(i + 1, j), bary(i + 1, j + 1), bary(i, j + 1)])
    cells = np.asarray(triangles)
    return cells.mean(1), cells


def _ring_measure(V, F, cadV, cadF, subdivisions, retain_probes=False, historical_seven=False):
    mesh = trimesh.Trimesh(cadV, cadF, process=False)
    if not mesh.is_watertight:
        raise ValueError('CAD must be watertight for material signed penetration')
    scene = o3d.t.geometry.RaycastingScene(nthreads=2)
    scene.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(_mesh(cadV, cadF)))
    def signed(P):
        return scene.compute_signed_distance(o3d.core.Tensor(np.asarray(P, np.float32).reshape(-1, 3)), nsamples=3, nthreads=2).numpy().astype(float)
    centroids, cells = _quadrature(subdivisions)
    # Historical seven-point material probes supplement area-cell samples for depth.
    probe = np.array([[1., 0., 0.], [0., 1., 0.], [0., 0., 1.], [1/3]*3, [.5, .5, 0.], [0., .5, .5], [.5, 0., .5]])
    if historical_seven:
        centroids = probe
        cells = np.broadcast_to(np.eye(3), (7, 3, 3))
    tri = V[F]
    area = trimesh.triangles.area(tri)
    epsilon = float(max(1e-6, 4 * np.finfo(np.float32).eps * max(1., np.abs(np.r_[V, cadV]).max())))
    fraction = np.zeros(len(F)); depth = np.zeros(len(F)); lower = np.zeros(len(F)); upper = np.zeros(len(F)); energy = np.zeros(len(F)); radius_max = 0.; probes = []
    for start in range(0, len(F), 256):
        q = tri[start:start + 256]
        P = np.einsum('sj,fjk->fsk', centroids, q)
        sd = signed(P).reshape(len(q), -1)
        cp = np.einsum('svj,fjk->fsvk', cells, q)
        radius = np.linalg.norm(cp - P[:, :, None, :], axis=-1).max(-1)
        radius_max = max(radius_max, float(radius.max()))
        tail = slice(start, start + len(q))
        fraction[tail] = (sd < -epsilon).mean(1)
        lower[tail] = (sd + radius < -epsilon).mean(1)
        upper[tail] = (sd - radius < -epsilon).mean(1)
        if historical_seven:
            lower[tail] = (sd + radius < -epsilon).any(1)
            upper[tail] = (sd - radius < -epsilon).all(1)
        psd = sd if historical_seven else signed(np.einsum('sj,fjk->fsk', probe, q)).reshape(len(q), -1)
        if retain_probes:
            probes.append(np.maximum(0., -sd if historical_seven else -np.c_[sd, psd]))
        depth[tail] = np.maximum(0., -np.minimum(sd.min(1), psd.min(1)))
        energy[tail] = (np.maximum(0., -sd)**2).mean(1)
    penetrated = fraction > 0
    adjacency = trimesh.Trimesh(V, F, process=False).face_adjacency
    adjacency = adjacency[penetrated[adjacency].all(1)] if len(adjacency) else adjacency
    if len(adjacency):
        a, b = adjacency.T
        graph = coo_matrix((np.ones(2*len(a)), (np.r_[a,b], np.r_[b,a])), shape=(len(F), len(F))).tocsr()
    else:
        graph = coo_matrix((len(F), len(F))).tocsr()
    _, labels = connected_components(graph, directed=False)
    weights = area * fraction
    components = [float(weights[labels == k].sum()) for k in np.unique(labels[penetrated])]
    total = float(weights.sum()); deepest = float(depth.max()); largest = max(components, default=0.)
    result = dict(area_mm2=total, material_area_mm2=float(area.sum()), max_depth_mm=deepest,
                largest_component_area_mm2=largest, penetrating_component_N=len(components),
                component_areas_mm2=sorted(components, reverse=True), energy_mm4=float((area*energy).sum()),
                face_penetration_mm=depth.tolist(), face_area_fraction=fraction.tolist(),
                face_area_mm2=area.tolist(), epsilon_mm=epsilon,
                area_lower_bound_mm2=float((area*lower).sum()), area_upper_bound_mm2=float((area*upper).sum()),
                area_uncertainty_bound_mm2=float((area*(upper-lower)).sum()),
                sample_cell_radius_max_mm=radius_max, subdivisions=0 if historical_seven else int(subdivisions),
                area_samples_per_face=7 if historical_seven else int(subdivisions**2), depth_extra_probes_per_face=0 if historical_seven else 7,
                area_method='historical seven-point face-fraction diagnostic; full-face Lipschitz bounds' if historical_seven else 'equal-area subtriangle centroids; CAD SDF 1-Lipschitz geometric bounds',
                depth_is_sampled_lower_bound=True, closed_CAD_verified=True,
                severe_numeric=bool(deepest > .25 and total > max(1., .03*area.sum()) and largest > 1.))
    if retain_probes:
        result['probe_penetration_mm'] = np.concatenate(probes, axis=0)
    return result


def measure_geometry(V, F, F_solid, cadV, cadF, reference_V=None,
                     base_plane=None, base_vertex_mask=None, subdivisions=4):
    """Return geometry metrics with NumPy probe arrays; all coordinates are mm.

    F is observed/material surface; F_solid adds explicitly inferred caps for
    topology/self-intersection checks. reference_V preserves vertex identity.
    base_plane is oriented into the allowed halfspace. A severe_numeric result
    is only the numerical screen; real-image occlusion is checked by the caller.
    """
    V, cadV = np.asarray(V, float), np.asarray(cadV, float)
    F, F_solid, cadF = (np.asarray(x, np.int64) for x in (F, F_solid, cadF))
    if subdivisions < 1 or int(subdivisions) != subdivisions:
        raise ValueError('subdivisions must be a positive integer')
    for name, vv, ff in [('material', V, F), ('solid', V, F_solid), ('CAD', cadV, cadF)]:
        if vv.ndim != 2 or vv.shape[1] != 3 or ff.ndim != 2 or ff.shape[1] != 3 or not len(ff):
            raise ValueError(name + ' requires nonempty V(N,3), F(M,3)')
        if not np.isfinite(vv).all() or ff.min() < 0 or ff.max() >= len(vv):
            raise ValueError(name + ' contains nonfinite vertices or invalid face IDs')
    tri = V[F_solid]; cross = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0]); double = np.linalg.norm(cross, axis=1)
    m = trimesh.Trimesh(V, F_solid, process=False)
    pairs = np.asarray(_mesh(V, F_solid).get_self_intersecting_triangles(), dtype=int).reshape(-1, 2)
    pairs = np.array([p for p in pairs if not np.intersect1d(F_solid[p[0]], F_solid[p[1]]).size], dtype=int).reshape(-1, 2)
    pair_keys = [sorted([sorted(F_solid[a].tolist()), sorted(F_solid[b].tolist())]) for a,b in pairs]
    edges, counts = np.unique(np.sort(np.r_[F_solid[:, [0,1]], F_solid[:, [1,2]], F_solid[:, [2,0]]], axis=1), axis=0, return_counts=True)
    lengths = np.linalg.norm(V[edges[:, 1]] - V[edges[:, 0]], axis=1)
    result = dict(finite=True, vertices_N=len(V), material_faces_N=len(F), solid_faces_N=len(F_solid),
                  material_topology_sha256=hashlib.sha256(F.astype('<i8').tobytes()).hexdigest(),
                  solid_topology_sha256=hashlib.sha256(F_solid.astype('<i8').tobytes()).hexdigest(),
                  material_ring=_ring_measure(V, F, cadV, cadF, int(subdivisions), retain_probes=True),
                  self_intersection_pairs_N=len(pairs), self_intersection_pairs=pairs.tolist(), self_pair_keys=pair_keys,
                  self_intersection_engine='Open3D actual triangles; shared-vertex pairs explicitly excluded',
                  degenerate_faces_N=int((double < 2e-10).sum()), min_area_mm2=float(double.min()/2),
                  watertight=bool(m.is_watertight), winding_consistent=bool(m.is_winding_consistent),
                  components_N=int(len(trimesh.graph.connected_components(m.face_adjacency, nodes=np.arange(len(F_solid)), min_len=1))),
                  boundary_edges_N=int((counts == 1).sum()), nonmanifold_edges_N=int((counts > 2).sum()),
                  volume_mm3=float(m.volume) if m.is_watertight and m.is_winding_consistent else None,
                  volume_status='CLOSED_ORIENTED' if m.is_watertight and m.is_winding_consistent else 'NOT_EVALUABLE_OPEN_OR_INCONSISTENT',
                  normal_flip_N=0, area_ratio_min=None, edge_stretch_max=None,
                  edge_length_min_mm=float(lengths.min()), base_min_height_mm=None, base_max_abs_mm=None)
    if reference_V is not None:
        ref = np.asarray(reference_V, float)
        if ref.ndim != 2 or ref.shape[1] != 3 or not np.isfinite(ref).all():
            raise ValueError('invalid reference_V')
        valid = (F_solid < len(ref)).all(1)
        old = ref[F_solid[valid]]; normal = np.cross(old[:, 1]-old[:, 0], old[:, 2]-old[:, 0]); a0 = np.linalg.norm(normal, axis=1)
        if valid.any():
            result['normal_flip_N'] = int(((cross[valid]*normal).sum(1) <= 0).sum())
            result['area_ratio_min'] = float((double[valid] / np.maximum(a0, 1e-20)).min())
        ev = (edges < len(ref)).all(1)
        if ev.any():
            before = np.linalg.norm(ref[edges[ev, 1]]-ref[edges[ev, 0]], axis=1)
            result['edge_stretch_max'] = float((lengths[ev]/np.maximum(before, 1e-20)).max())
    if base_plane is not None:
        plane = np.asarray(base_plane, float)
        if plane.shape != (4,) or not np.isfinite(plane).all() or np.linalg.norm(plane[:3]) < 1e-12:
            raise ValueError('base_plane must be finite and oriented')
        plane = plane / np.linalg.norm(plane[:3]); h = V@plane[:3] + plane[3]
        result['base_min_height_mm'] = float(h[np.unique(F_solid)].min())
        if base_vertex_mask is not None:
            mask = np.asarray(base_vertex_mask, bool)
            if mask.shape != (len(V),):
                raise ValueError('base_vertex_mask must be bool length N')
            result['base_max_abs_mm'] = float(np.abs(h[mask]).max()) if mask.any() else 0.
    result['reverse_CAD_inside_body'] = None
    result['reverse_CAD_status'] = 'NOT_EVALUABLE_OPEN_BODY'
    if m.is_watertight:
        reverse = _ring_measure(cadV, cadF, V, F_solid, 1, retain_probes=True, historical_seven=True)
        reverse.pop('severe_numeric')
        reverse.pop('closed_CAD_verified')
        reverse.update(sampled_surface='fixed CAD triangles', queried_solid='current Body F_solid',
                       closed_body_verified=True,
                       body_has_self_intersection=bool(len(pairs)),
                       sampled_CAD_sha256=hashlib.sha256(cadV.astype('<f8').tobytes()+cadF.astype('<i8').tobytes()).hexdigest())
        result['reverse_CAD_inside_body'] = reverse
        result['reverse_CAD_status'] = 'MEASURED_CLOSED_BODY'
    return result


def compact_geometry(metrics):
    """Copy metrics for logs/save-clean; retain material face data, omit probes.

    Call accept_geometry with the original full dictionaries. Compact output is
    for saved GEOMETRY/visualization, never as the next acceptance baseline.
    """
    result = dict(metrics)
    for key in ['material_ring', 'reverse_CAD_inside_body']:
        values = metrics.get(key)
        if values is None:
            continue
        result[key] = {k: v for k, v in values.items() if k != 'probe_penetration_mm' and
                       not (key == 'reverse_CAD_inside_body' and k.startswith('face_'))}
    return result


def accept_geometry(candidate, current, initial, *, tolerance_mm=1e-5,
                    area_ratio_floor=.1, max_edge_stretch=2., base_tolerance_mm=1e-5):
    """Fixed nonworsening acceptance; no source/state mutation or outcome tuning.

    Reverse CAD containment compares every fixed CAD triangle sample against the
    stricter initial/current ceiling. The original RingCollisionGate remains the
    material-side provenance gate for topology changes.
    """
    reasons = []
    if not candidate['finite']: reasons.append('NONFINITE')
    if candidate['degenerate_faces_N']:
        reasons.append('DEGENERATE_FACE')
        if initial['degenerate_faces_N']: reasons.append('PREEXISTING_DEGENERATE_BASELINE')
    if candidate['normal_flip_N']: reasons.append('FACE_FLIP')
    if candidate['area_ratio_min'] is not None and candidate['area_ratio_min'] < area_ratio_floor: reasons.append('AREA_COLLAPSE')
    if candidate['edge_stretch_max'] is not None and candidate['edge_stretch_max'] > max_edge_stretch: reasons.append('EDGE_STRETCH')
    for key, reason in [('nonmanifold_edges_N', 'NEW_NONMANIFOLD_EDGE'), ('boundary_edges_N', 'NEW_OPEN_BOUNDARY'), ('components_N', 'NEW_COMPONENT')]:
        if candidate[key] > min(initial[key], current[key]): reasons.append(reason)
    if (initial['winding_consistent'] and current['winding_consistent']) and not candidate['winding_consistent']: reasons.append('WINDING')
    keyset = lambda d: {str(p) for p in d['self_pair_keys']}
    if keyset(candidate) - (keyset(initial) & keyset(current)): reasons.append('NEW_SELF_INTERSECTION')
    c, old, first = (d['material_ring'] for d in (candidate, current, initial))
    eps = max(tolerance_mm, c['epsilon_mm'], old['epsilon_mm'], first['epsilon_mm'])
    worsen = c['max_depth_mm'] > min(old['max_depth_mm'], first['max_depth_mm']) + eps
    for key in ['area_mm2', 'largest_component_area_mm2', 'energy_mm4']:
        # Area/energy compare on the unchanged quadrature; tiny numeric slack only.
        worsen |= c[key] > min(old[key], first[key]) + 1e-7
    if candidate['material_topology_sha256'] == current['material_topology_sha256'] == initial['material_topology_sha256']:
        depth = np.asarray(c['face_penetration_mm']); ceiling = np.minimum(old['face_penetration_mm'], first['face_penetration_mm'])
        worsen |= bool((depth > ceiling + eps).any())
        if c['subdivisions'] == old['subdivisions'] == first['subdivisions']:
            probes = np.asarray(c['probe_penetration_mm']); limit = np.minimum(old['probe_penetration_mm'], first['probe_penetration_mm'])
            worsen |= bool((probes > limit + eps).any())
        else:
            reasons.append('MATERIAL_RING_FIXED_DOMAIN_CHANGED')
    if worsen: reasons.append('RING_PENETRATION_WORSENING')
    reverse = [d.get('reverse_CAD_inside_body') for d in (candidate, current, initial)]
    if all(x is not None for x in reverse):
        r, ro, ri = reverse
        if not (r['sampled_CAD_sha256'] == ro['sampled_CAD_sha256'] == ri['sampled_CAD_sha256'] and
                r['subdivisions'] == ro['subdivisions'] == ri['subdivisions']):
            reasons.append('REVERSE_CAD_FIXED_DOMAIN_CHANGED')
        else:
            repsilon = max(tolerance_mm, r['epsilon_mm'], ro['epsilon_mm'], ri['epsilon_mm'])
            rp = np.asarray(r['probe_penetration_mm']); ceiling = np.minimum(ro['probe_penetration_mm'], ri['probe_penetration_mm'])
            rworse = bool((rp > ceiling + repsilon).any())
            for key in ['area_mm2', 'largest_component_area_mm2', 'energy_mm4']:
                rworse |= r[key] > min(ro[key], ri[key]) + 1e-7
            if rworse: reasons.append('REVERSE_CAD_CONTAINMENT_WORSENING')
    elif reverse[0] is None and reverse[1] is not None and reverse[2] is not None:
        reasons.append('REVERSE_CAD_BECAME_NOT_EVALUABLE')
    if candidate['base_min_height_mm'] is not None:
        ceiling = max(current['base_min_height_mm'], initial['base_min_height_mm'])
        if candidate['base_min_height_mm'] < min(0., ceiling) - base_tolerance_mm: reasons.append('BASE_HALFSPACE_WORSENING')
    if candidate['base_max_abs_mm'] is not None:
        ceiling = min(current['base_max_abs_mm'], initial['base_max_abs_mm'])
        if candidate['base_max_abs_mm'] > ceiling + base_tolerance_mm: reasons.append('BASE_BOUNDARY_MOVED')
    return not reasons, sorted(set(reasons))
