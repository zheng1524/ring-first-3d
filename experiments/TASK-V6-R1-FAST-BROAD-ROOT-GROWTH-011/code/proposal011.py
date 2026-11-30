"""Broad FIT gap adapter around the existing P1 projection and 007 sweep roots."""
from collections import Counter, defaultdict
from pathlib import Path
import sys

import numpy as np

T11 = Path(__file__).resolve().parents[1]
T7 = T11.parent / 'TASK-V6-R1-CONTOUR-SPARSE-HERO-GROWTH-007' / 'code'
if str(T7) not in sys.path:
    sys.path.insert(0, str(T7))
from sweep007 import _legacy_jacobian, normalize_body, one_ring_patch, boundary_loop


def broad_roots(parent, evidence, merge_mm=.5):
    """Enumerate every observed gap attachment before any root budget is applied."""
    body = normalize_body(parent)
    vertices, faces = np.asarray(body['V']), np.asarray(body['F'])
    views = {view['id']: view for gate in evidence.gates for view in gate.views}
    jacobian = _legacy_jacobian()
    grouped = defaultdict(list)
    excluded = Counter()
    rows_n = 0
    for uid, base in evidence.base.items():
        if uid not in views:
            continue
        p = base['pairs']
        plus = base['R_plus']
        view = views[uid]
        for j in range(len(p['face'])):
            if int(p['direction'][j]) != 1 or float(p['distance'][j]) < 2.:
                continue
            target = np.rint(p['target_uv'][j]).astype(int)
            if not (0 <= target[0] < plus.shape[1] and 0 <= target[1] < plus.shape[0]
                    and plus[target[1], target[0]]):
                excluded['NOT_P1_KNOWN_GAP'] += 1
                continue
            face = int(p['face'][j])
            bary = np.asarray(p['bary'][j], float)
            if face < 0 or face >= len(faces) or not np.isfinite(bary).all():
                excluded['NO_VISIBLE_MATERIAL_FACE'] += 1
                continue
            vertex = int(faces[face][int(np.argmax(bary))])
            point = bary @ vertices[faces[face]]
            try:
                J = jacobian(point, view['K'], view['C'])
                if not np.isfinite(J).all():
                    raise ValueError('NONFINITE_JACOBIAN')
            except (ValueError, FloatingPointError):
                excluded['INVALID_JACOBIAN'] += 1
                continue
            grouped[vertex].append(dict(view=uid, video=view['video'],
                                        J=J, residual=np.asarray(p['target_uv'][j], float)
                                        - np.asarray(p['source_uv'][j], float),
                                        face=face))
            rows_n += 1
    roots = []
    for vertex, rows in grouped.items():
        try:
            patch = one_ring_patch(body, vertex)
            loop = boundary_loop(faces, patch)
        except ValueError as exc:
            excluded[str(exc)] += 1
            continue
        triangle = vertices[faces[patch]]
        normal = np.cross(triangle[:, 1]-triangle[:, 0],
                          triangle[:, 2]-triangle[:, 0]).sum(0)
        normal /= max(np.linalg.norm(normal), 1e-12)
        by_view = defaultdict(list)
        for row in rows:
            by_view[row['view']].append(row)
        J = np.concatenate([np.mean([r['J'] for r in group], axis=0)
                            for group in by_view.values()])
        residual = np.concatenate([np.mean([r['residual'] for r in group], axis=0)
                                   for group in by_view.values()])
        ridge = .03 * max(float(np.trace(J.T @ J)), 1.) / 3.
        displacement = np.linalg.solve(J.T @ J + ridge*np.eye(3), J.T @ residual)
        displacement -= 2*min(0., float(displacement @ normal))*normal
        direction = displacement + .25*normal
        direction /= max(np.linalg.norm(direction), 1e-12)
        if float(direction @ normal) <= 0.:
            excluded['INWARD_DIRECTION'] += 1
            continue
        root = vertices[np.asarray(loop, int)].mean(0)
        roots.append(dict(vertex=int(vertex), patch=np.asarray(patch, int).tolist(),
                          root_mm=root.tolist(), direction=direction.tolist(),
                          displacement_mm=displacement.tolist(),
                          support_views=sorted(by_view),
                          support_videos=sorted({r['video'] for r in rows}),
                          support_rows_N=len(rows),
                          evidence_strength_px=float(np.linalg.norm(residual)),
                          status='MULTIVIEW_SUPPORTED' if len(by_view)>=2
                          else 'SINGLE_VIEW_UNCERTAIN'))
    roots.sort(key=lambda r:(-len(r['support_views']),-r['support_rows_N'],
                             -r['evidence_strength_px'],r['vertex']))
    distinct = []
    for root in roots:
        if any(np.linalg.norm(np.asarray(root['root_mm'])-other['root_mm']) < merge_mm
               for other in distinct):
            excluded['SPATIAL_EQUIVALENT_ROOT'] += 1
            continue
        distinct.append(root)
    return distinct, dict(evidence_rows_N=rows_n, raw_root_N=len(roots),
                          distinct_root_N=len(distinct), excluded=dict(excluded),
                          input='P1_FIT_128PX_RING_KNOWN_MISSING_REGION',
                          HOLDOUT_used_for_selection=False, GT_read=False)
