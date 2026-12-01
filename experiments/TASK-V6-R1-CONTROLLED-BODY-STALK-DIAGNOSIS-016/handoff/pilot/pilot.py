"""Reproduce two controlled observation tests on the archived Ip8.8 geometry."""
import argparse
import csv
import hashlib
import io
import json
import subprocess
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.linalg import svd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

COMMIT = "c4ba833ab78cf84c0f2a3577be371f602d643147"
GROUP = "GP_Ip_8.8mm_closed_R10_single_refY/JOINT"
PREFIX = "experiments/TASK-V6-R1-"
HIST = PREFIX + "HISTORICAL-STALK-GROWTH-013/runs/" + GROUP
LOCAL = PREFIX + "LOCAL-BODY-AND-STALK-014/runs/" + GROUP
WIDE = PREFIX + "POSE-AND-STALK-HYPOTHESES-015/runs/" + GROUP
FILES = {
    "s13.npz": HIST + "/P2.npz",
    "b15.npz": WIDE + "/P2.npz",
    "m13.json": HIST + "/candidate_01/MAPPING.json",
    "corr.csv": LOCAL + "/CORRESPONDENCES.csv",
    "pose.json": WIDE + "/POSE.json",
}
MESH_HASHES = {
    "s13.npz": "fbd464f690fd7fd2a69b5ffc1987f8fdcc35a588ef7314b0e09b2e009f73a4cc",
    "b15.npz": "22710dab706b0f0a8baef8894144b3ba876486ebf635fba933b99e4b6d234a06",
}


def read_inputs(args):
    files = {}
    for name, path in FILES.items():
        if args.inputs:
            raw = (args.inputs / name).read_bytes()
        else:
            raw = subprocess.check_output(["git", "-C", str(args.repo), "show", f"{COMMIT}:{path}"])
        if name in MESH_HASHES and hashlib.sha256(raw).hexdigest() != MESH_HASHES[name]:
            raise ValueError(f"Frozen mesh mismatch: {name}")
        files[name] = raw
    return files


def calibrated_projection(points, pixels):
    homogeneous = np.column_stack((points, np.ones(len(points))))
    zeros = np.zeros_like(homogeneous)
    equations = np.vstack((
        np.hstack((homogeneous, zeros, -pixels[:, :1] * homogeneous)),
        np.hstack((zeros, homogeneous, -pixels[:, 1:] * homogeneous)),
    ))
    projection = svd(equations, full_matrices=False)[2][-1].reshape(3, 4)
    sign = np.sign(np.mean(homogeneous @ projection[2]))
    return projection * sign / np.linalg.norm(projection[2, :3])


def homogeneous_project(matrix, points):
    return np.column_stack((points, np.ones(len(points)))) @ matrix.T


def rasterize(mesh, projection, shape):
    """Integer pixel centers, perspective-correct first material face, axial depth in mm."""
    height, width = shape
    projected = homogeneous_project(projection, mesh["V"])
    if projected[:, 2].min() <= 0:
        raise ValueError("Pilot requires all mesh vertices in front of the camera")
    uv = projected[:, :2] / projected[:, 2, None]
    depth = np.full(shape, np.inf)
    face = np.full(shape, -1)
    for index, vertices in enumerate(mesh["F"]):
        triangle = uv[vertices]
        first, second = triangle[1:] - triangle[0]
        determinant = first[0] * second[1] - second[0] * first[1]
        if abs(determinant) < 1e-10:
            continue
        low = np.maximum(np.ceil(triangle.min(0)).astype(int), [0, 0])
        high = np.minimum(np.floor(triangle.max(0)).astype(int), [width - 1, height - 1])
        if np.any(high < low):
            continue
        x = np.arange(low[0], high[0] + 1)[None, :] - triangle[0, 0]
        y = np.arange(low[1], high[1] + 1)[:, None] - triangle[0, 1]
        beta = (x * second[1] - y * second[0]) / determinant
        gamma = (y * first[0] - x * first[1]) / determinant
        alpha = 1 - beta - gamma
        z = projected[vertices, 2]
        sample_depth = 1 / (alpha / z[0] + beta / z[1] + gamma / z[2])
        region = np.s_[low[1]:high[1] + 1, low[0]:high[0] + 1]
        first_hit = (alpha >= 0) & (beta >= 0) & (gamma >= 0) & (sample_depth < depth[region])
        depth[region][first_hit] = sample_depth[first_hit]
        face[region][first_hit] = index
    return face, depth


def body_control(body):
    vertices, faces = body["V"], body["F"]
    triangles = vertices[faces]
    cross = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    normals = np.zeros_like(vertices)
    for corner in range(3):
        np.add.at(normals, faces[:, corner], cross)
    normals /= np.maximum(1e-12, np.linalg.norm(normals, axis=1, keepdims=True))
    center = int(np.argmax(vertices[:, 0]))
    if np.dot(normals[center], vertices[center] - vertices.mean(0)) <= 0:
        raise ValueError("Patch orientation disagrees with the expected outward direction")
    edge_pairs = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    edges = np.unique(np.sort(edge_pairs, axis=1), axis=0)
    lengths = np.linalg.norm(vertices[edges[:, 0]] - vertices[edges[:, 1]], axis=1)
    graph = coo_matrix((lengths, edges.T), shape=(len(vertices), len(vertices))).tocsr()
    distances = dijkstra(graph, directed=False, indices=center)
    weights = np.maximum(0, 1 - distances / 2) ** 2
    displacement = 0.3 * weights[:, None] * normals
    outward = {"V": vertices + displacement, "F": faces}
    inward = {"V": vertices - displacement, "F": faces}
    return outward, inward, np.any(weights[faces] > 0, axis=1), center, int((weights > 0).sum())


def write_table(path, rows):
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--repo", type=Path, help="Local ring-first-3d checkout containing the pinned commit")
    source.add_argument("--inputs", type=Path, help="Directory of the five archived files under their aliases in FILES")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    inputs = read_inputs(args)
    meshes = []
    for name in MESH_HASHES:
        with np.load(io.BytesIO(inputs[name]), allow_pickle=False) as archive:
            meshes.append({key: archive[key] for key in ("V", "F")})
    historical, body = meshes
    outward, inward, patch, center, moved = body_control(body)
    new_faces = json.loads(inputs["m13.json"])["new_material_face_ids"]
    cameras = {row["id"]: row for row in json.loads(inputs["pose.json"])["frames"]}
    correspondences = defaultdict(list)
    for row in csv.DictReader(io.StringIO(inputs["corr.csv"].decode())):
        correspondences[row["view"]].append(row)

    stalk_rows, body_rows = [], []
    for frame, rows in correspondences.items():
        points = np.array([json.loads(row["point_mm"]) for row in rows])
        pixels = np.array([json.loads(row["source_uv"]) for row in rows])
        train = np.arange(len(rows)) % 3 != 0
        diagnostic = homogeneous_project(calibrated_projection(points[train], pixels[train]), points[~train])
        error = np.linalg.norm(diagnostic[:, :2] / diagnostic[:, 2, None] - pixels[~train], axis=1).max()
        if error >= 0.001:
            raise ValueError(f"Projection mismatch on unused correspondences of {frame}")
        h, w = cameras[frame]["native_shape"]
        work_h, work_w = cameras[frame]["work_shape"]
        sx, sy = w / work_w, h / work_h
        resize = np.array([[sx, 0, (sx - 1) / 2], [0, sy, (sy - 1) / 2], [0, 0, 1]])
        projection = resize @ calibrated_projection(points, pixels)
        (old_face, old_depth), (body_face, body_depth), (up_face, up_depth), (down_face, down_depth) = [
            rasterize(mesh, projection, (h, w)) for mesh in (historical, body, outward, inward)
        ]
        old_mask, body_mask = old_face >= 0, body_face >= 0
        both = old_mask & body_mask
        visible_stalk = np.isin(old_face, new_faces)
        stalk_rows.append(dict(
            id=frame, check_px=error, IoU=both.sum() / (old_mask | body_mask).sum(),
            stalk_visible=visible_stalk.sum(), stalk_on_background=(visible_stalk & ~body_mask).sum(),
            stalk_on_body=(visible_stalk & body_mask).sum(),
            surface_depth_abs_mean=np.abs(body_depth[both] - old_depth[both]).mean(),
            any_diff=np.count_nonzero(body_mask != old_mask),
        ))
        up_mask, down_mask = up_face >= 0, down_face >= 0
        visible_patch = np.zeros_like(up_mask)
        visible_patch[up_mask] = patch[up_face[up_mask]]
        common = visible_patch & body_mask & down_mask
        body_rows.append(dict(
            id=frame, vertex=center, moved_vertices=moved, amplitude_mm=0.3,
            visible_patch_pixels=visible_patch.sum(),
            gt_vs_initial_silhouette_changed_px=np.count_nonzero(body_mask != up_mask),
            gt_vs_opposite_silhouette_changed_px=np.count_nonzero(down_mask != up_mask),
            initial_local_depth_MAE_mm=np.abs(up_depth[common] - body_depth[common]).mean() if common.any() else None,
            opposite_local_depth_MAE_mm=np.abs(up_depth[common] - down_depth[common]).mean() if common.any() else None,
        ))
    args.out.mkdir(parents=True, exist_ok=True)
    write_table(args.out / "probe_results.csv", stalk_rows)
    write_table(args.out / "body_results.csv", body_rows)
    print(f"{len(stalk_rows)} frames; mean whole-object IoU {np.mean([r['IoU'] for r in stalk_rows]):.6f}")


if __name__ == "__main__":
    main()
