"""Task boundary adapters: ray depths and a shared 2D inverse mapping."""
import hashlib
import cv2
import numpy as np


def array_sha(a):
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def intersect_plane(uv, K, pose, origin, normal):
    rays = np.c_[uv, np.ones(len(uv))] @ np.linalg.inv(K).T @ pose[:3, :3].T
    denominator = rays @ np.asarray(normal)
    with np.errstate(divide='ignore', invalid='ignore'):
        depth = (np.asarray(origin)-pose[:3, 3]) @ normal / denominator
    good = np.isfinite(depth) & (depth > 0) & (abs(denominator) > 1e-12)
    with np.errstate(invalid='ignore'):
        points = pose[:3, 3] + rays * depth[:, None]
    return points, good


def plane_homography(Ka, A, Kb, B, origin, normal):
    relative = np.linalg.inv(B) @ A
    normal_a = A[:3, :3].T @ np.asarray(normal)
    distance = (np.asarray(origin)-A[:3, 3]) @ normal
    if abs(distance) < 1e-12:
        raise ValueError('PLANE_THROUGH_A_CENTER')
    return Kb @ (relative[:3, :3] + np.outer(relative[:3, 3], normal_a)/distance) @ np.linalg.inv(Ka)


def warp_prediction(rgb, support, H):
    """Both 1A arms use the same inverse lookup; no target input or CAD."""
    yy, xx = np.mgrid[:360, :640]
    q = np.c_[xx.ravel(), yy.ravel(), np.ones(xx.size)] @ np.linalg.inv(H).T
    with np.errstate(divide='ignore', invalid='ignore'):
        uv = q[:, :2] / q[:, 2:]
    finite = np.isfinite(uv).all(1)
    uv[~finite] = -1
    mx, my = uv[:, 0].reshape(360, 640).astype(np.float32), uv[:, 1].reshape(360, 640).astype(np.float32)
    valid = cv2.remap(support.astype(np.uint8), mx, my, cv2.INTER_NEAREST).astype(bool)
    valid &= finite.reshape(360, 640)
    colors = cv2.remap(rgb, mx, my, cv2.INTER_LINEAR)
    rgba = np.zeros((360, 640, 4), np.uint8)
    rgba[valid, :3] = colors[valid]; rgba[valid, 3] = 255
    return dict(RGBA=rgba, valid=valid, z_mm=np.full((360, 640), np.inf),
                known_CAD_z_mm=np.full((360, 640), np.inf))
