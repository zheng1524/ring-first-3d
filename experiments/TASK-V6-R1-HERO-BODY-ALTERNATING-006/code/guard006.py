"""Preserve 005 material-probe gates across the one-face stalk replacement.

Consumes the full (not compact/saved) per-video measure_geometry dictionaries.
Ordinary 005 geometry, CAD reverse-containment and image gates remain required.
This adapter changes only face correspondence; it performs no new sampling.
"""
import hashlib
import numpy as np


def topology_provenance_gate(candidate, current, initial, mapping):
    """Return rejection reasons; an empty list means this additional gate passes.

    mapping is the extrude_stalk output: material_parent_face holds original
    material face IDs, or -1 for new surfaces; exactly the declared attachment
    face may disappear. Initial is always the original P0 geometry. Current may
    be the pre-seed original topology or the accepted candidate topology. Face
    row reorder is supported, but per-triangle vertex order must remain exact
    because barycentric probe columns depend on that order.
    """
    try:
        original = np.asarray(mapping['original_material_faces'], np.int64)
        faces = np.asarray(mapping['candidate_material_faces'], np.int64)
        parents = np.asarray(mapping['material_parent_face'], np.int64)
        removed = int(mapping['replaced_material_face_id'])
        n = int(mapping['original_material_face_N'])
        if (original.shape != (n, 3) or faces.ndim != 2 or faces.shape[1] != 3
                or parents.shape != (len(faces),) or not 0 <= removed < n
                or np.any(parents < -1) or np.any(parents >= n)):
            return ['TOPOLOGY_INVALID_MAPPING']
        digest = lambda f: hashlib.sha256(f.astype('<i8').tobytes()).hexdigest()
        initial_sha, candidate_sha = digest(original), digest(faces)
        if (initial_sha != initial['material_topology_sha256']
                or candidate_sha != candidate['material_topology_sha256']
                or initial['material_faces_N'] != n
                or candidate['material_faces_N'] != len(faces)):
            return ['TOPOLOGY_MAPPING_HASH_MISMATCH']
        current_sha = current['material_topology_sha256']
        if current_sha == initial_sha:
            current_parents = np.arange(n)
        elif current_sha == candidate_sha:
            current_parents = parents
        else:
            return ['TOPOLOGY_CURRENT_MAPPING_UNKNOWN']
        rings = [g['material_ring'] for g in (candidate, current, initial)]
        probes = [np.asarray(r['probe_penetration_mm'], float) for r in rings]
        expected_rows = [len(faces), len(current_parents), n]
        if any(p.ndim != 2 or len(p) != rows or not p.shape[1]
               or not np.isfinite(p).all() or np.any(p < 0)
               for p, rows in zip(probes, expected_rows)):
            return ['TOPOLOGY_INVALID_PROBES']
        if (len({p.shape[1] for p in probes}) != 1
                or len({r['subdivisions'] for r in rings}) != 1):
            return ['TOPOLOGY_PROBE_DOMAIN_CHANGED']
        epsilons = np.asarray([r['epsilon_mm'] for r in rings], float)
        if not np.isfinite(epsilons).all() or np.any(epsilons < 0):
            return ['TOPOLOGY_INVALID_PROBES']
    except (KeyError, TypeError, ValueError, IndexError, OverflowError):
        return ['TOPOLOGY_INVALID_MAPPING']

    reasons = []
    kept = parents >= 0
    expected = np.delete(np.arange(n), removed)
    if not np.array_equal(np.sort(parents[kept]), expected):
        reasons.append('TOPOLOGY_ORIGINAL_FACE_RETENTION')
    if kept.any() and not np.array_equal(faces[kept], original[parents[kept]]):
        reasons.append('TOPOLOGY_ORIGINAL_TRIANGLE_CHANGED')
    original_keys = {tuple(sorted(f)) for f in original}
    if any(tuple(sorted(f)) in original_keys for f in faces[~kept]):
        reasons.append('TOPOLOGY_NEW_FACE_DUPLICATES_ORIGINAL')

    cp, op, ip = probes
    epsilon = max(1e-5, float(epsilons.max()))
    current_lookup = {int(parent): j for j, parent in enumerate(current_parents) if parent >= 0}
    for j in np.flatnonzero(kept):
        parent = int(parents[j])
        if parent not in current_lookup:
            reasons.append('TOPOLOGY_CURRENT_ORIGINAL_FACE_MISSING')
            continue
        ceiling = np.minimum(ip[parent], op[current_lookup[parent]])
        if np.any(cp[j] > ceiling + epsilon):
            reasons.append('TOPOLOGY_PRESERVED_RING_WORSENING')
    # New material receives no inherited penetration allowance, even at root.
    if np.any(cp[~kept] > epsilon):
        reasons.append('TOPOLOGY_NEW_SURFACE_RING_PENETRATION')
    return sorted(set(reasons))


# Compatibility with the short name originally requested for runner integration.
gate_topology = topology_provenance_gate
