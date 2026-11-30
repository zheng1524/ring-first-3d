"""Same-face, same-probe CAD contact correction before independent recheck."""
from pathlib import Path
import sys
import numpy as np

OLD = Path(__file__).resolve().parents[2] / 'TASK-V6-R1-HERO-BODY-ALTERNATING-PILOT-005/code'
if str(OLD) not in sys.path:
    sys.path.insert(0, str(OLD))


def probe_barycentric(index, subdivisions=4):
    from guards005 import _quadrature
    centers, _ = _quadrature(int(subdivisions))
    extras = np.array([[1., 0., 0.], [0., 1., 0.], [0., 0., 1.],
                       [1/3]*3, [.5, .5, 0.], [0., .5, .5], [.5, 0., .5]])
    probes = np.r_[centers, extras]
    if not 0 <= int(index) < len(probes):
        raise ValueError('FIXED_PROBE_INDEX_OUT_OF_DOMAIN')
    return probes[int(index)]


def minimum_displacement(bary, normal, distance):
    """Minimum L2 vertex shift achieving the linearized signed-distance step."""
    b = np.asarray(bary, float)
    n = np.asarray(normal, float)
    n /= max(np.linalg.norm(n), 1e-12)
    return (float(distance)/max(float(b@b), 1e-12))*b[:, None]*n[None]


def repair_fixed_probes(body, data, initial, parent, initial_geometry,
                        parent_geometry, geometry_fn, worst_probe_fn,
                        safety_margin_mm=.0005, max_corrections=6):
    """Move only an offending face's vertices, then remeasure exact old probes.

    This is a proposal repair. The caller must rerun mapped probe, dense CAD,
    FCL, FIT/native, HERO, self-intersection and connection acceptance.
    """
    from context005 import scene, o3d
    candidate = dict(body, V=np.asarray(body['V'], float).copy())
    cad_scenes = {video: scene(cad['V'], cad['F'])
                  for video, cad in data['video_cads'].items()}
    steps, targets = [], {}
    for iteration in range(max_corrections + 1):
        measured = geometry_fn(dict(data, body=candidate), candidate['V'], initial['V'])
        records = worst_probe_fn(parent_geometry, initial_geometry, measured,
                                 parent, initial, candidate)
        worst = max(records, key=lambda row: row['excess_mm'])
        unresolved = []
        for (video, face, probe), allowed in targets.items():
            penetration = measured['per_video'][video]['material_ring']['probe_penetration_mm'][face][probe]
            if penetration > allowed-safety_margin_mm + 1e-8:
                unresolved.append((video, face, probe, float(penetration), allowed))
        if worst['excess_mm'] <= 0 and not unresolved:
            return candidate, dict(status='REPAIRED_WITH_POSITIVE_MARGIN' if steps else 'NO_REPAIR_NEEDED',
                                   steps=steps, final_worst=worst,
                                   safety_margin_mm=safety_margin_mm,
                                   all_originally_risky_probes_margined=True)
        if iteration == max_corrections:
            break
        if unresolved:
            video, face, probe, penetration, allowed = unresolved[0]
            excess = penetration-allowed
        else:
            if worst['excess_mm'] > .001:
                return candidate, dict(status='HARD_PROBE_EXCESS_TOO_LARGE',
                                       steps=steps, final_worst=worst)
            video = worst['video']
            face = int(worst['face_id'])
            probe = int(worst['probe_index'][0])
            penetration = worst['candidate_penetration_mm']
            allowed = worst['allowed_penetration_mm']
            excess = worst['excess_mm']
            targets[(video, face, probe)] = allowed
        subdivisions = measured['per_video'][video]['material_ring']['subdivisions']
        bary = probe_barycentric(probe, subdivisions)
        vertex_ids = np.asarray(candidate['F'][face], int)
        point = bary @ candidate['V'][vertex_ids]
        cad = cad_scenes[video]
        query = o3d.core.Tensor(point.astype(np.float32)[None])
        signed = float(cad.compute_signed_distance(query, nsamples=3, nthreads=2).numpy()[0])
        nearest = cad.compute_closest_points(query, nthreads=2)['points'].numpy()[0]
        normal = point-nearest
        normal *= 1 if signed >= 0 else -1
        motion = minimum_displacement(bary, normal, excess+safety_margin_mm)
        if float(np.linalg.norm(motion, axis=1).max()) > .02:
            return candidate, dict(status='HARD_PROBE_REPAIR_TRUST', steps=steps,
                                   final_worst=worst)
        candidate['V'][vertex_ids] += motion
        steps.append(dict(iteration=iteration+1, video=video, face_id=face,
                          probe_index=probe, barycentric=bary.tolist(),
                          candidate_penetration_before_mm=penetration,
                          allowed_penetration_mm=allowed, excess_before_mm=excess,
                          signed_distance_before_mm=signed,
                          vertex_ids=vertex_ids.tolist(),
                          max_vertex_motion_mm=float(np.linalg.norm(motion, axis=1).max())))
    return candidate, dict(status='PROVISIONAL_PROBE_REPAIR_INCOMPLETE',
                           steps=steps, final_worst=worst,
                           safety_margin_mm=safety_margin_mm,
                           unresolved_targets_N=len(unresolved))
