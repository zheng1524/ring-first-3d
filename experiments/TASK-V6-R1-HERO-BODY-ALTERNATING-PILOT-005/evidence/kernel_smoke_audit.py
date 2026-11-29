"""Synthetic API smoke controls only: no case data, GT, optimization, or installs."""
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback

OUT = Path(__file__).resolve().parent
ROOT = Path('/home/liu/ring_first_3d_workspace')
KERNEL = ROOT / 'src/ring_first_3d/mainline/lineage/experiments/TASK-E4-STRUCTURED-BODY-UPDATE-002/code'
sys.path.insert(0, str(KERNEL))
env = dict(executable=sys.executable, python=sys.version, cpu_count=os.cpu_count(),
           packages={}, read_only_upstream=True, GT_read=False, no_training=True)
for name in ['numpy', 'scipy', 'torch', 'pytorch3d', 'open3d', 'trimesh', 'fcl', 'cv2']:
    try:
        m = importlib.import_module(name)
        env['packages'][name] = dict(version=getattr(m, '__version__', 'unknown'), path=m.__file__)
    except Exception as exc:
        env['packages'][name] = dict(error=repr(exc))
import numpy as np
import torch
import open3d as o3d
import trimesh
torch.set_num_threads(2)
env['cuda'] = dict(available=torch.cuda.is_available(), version=torch.version.cuda,
                   devices=torch.cuda.device_count())
env['gpu_snapshot'] = subprocess.check_output(['nvidia-smi', '--query-gpu=index,name,memory.total,memory.used,utilization.gpu', '--format=csv,noheader'], text=True).strip()
env['memory_snapshot'] = subprocess.check_output(['free', '-m'], text=True).strip()
env['threads'] = dict(torch=torch.get_num_threads(), OMP=os.environ.get('OMP_NUM_THREADS'), OPENBLAS=os.environ.get('OPENBLAS_NUM_THREADS'))
(OUT / 'ENVIRONMENT.json').write_text(json.dumps(env, indent=2) + '\n')
from deformation_graph import DeformationGraph
from smooth_arap import SmoothARAP
from ring_collision_gate import RingCollisionGate
from bspline_sweep import BSplineSweep
from projection_gate import strict_mutual, DEFAULT
from ring_first_3d.contour_guided.correspondence import explicit_pairs
from ring_first_3d.synthetic.raster import independent_rays
from ring_first_3d._legacy import definitions

M = trimesh.creation.icosphere(subdivisions=1, radius=1.)
V = np.array(M.vertices)
F = np.array(M.faces)
rows = []

def run(name, fn):
    try:
        details = fn()
        rows.append(dict(test=name, passed=True, **details))
    except Exception as exc:
        rows.append(dict(test=name, passed=False, error=repr(exc), traceback=traceback.format_exc()))

def graph_control():
    g = DeformationGraph(V, F, nodes=8, neighbors=4, device='cpu')
    w = torch.zeros((8, 3), dtype=torch.float64, requires_grad=True)
    t = torch.zeros_like(w, requires_grad=True)
    ident = float((g.mesh(w, t) - torch.from_numpy(V)).abs().max())
    common = torch.tensor([.1, -.2, .3], dtype=torch.float64)
    translated = float((g.mesh(w, t + common) - torch.from_numpy(V) - common).abs().max())
    e = float(g.energy(w, t + common))
    g.mesh(w, t).square().sum().backward()
    assert ident < 1e-12 and translated < 1e-12 and e < 1e-24
    assert torch.isfinite(t.grad).all() and t.grad.norm() > 0
    return dict(identity_max_error_mm=ident, common_translation_error_mm=translated, rigid_energy=e, gradient_norm=float(t.grad.norm()), nodes=g.node_ids.tolist())

def arap_control():
    a = SmoothARAP(V, F, device='cpu')
    x = torch.from_numpy(V).clone()
    e0 = float(a.energies(x, a.rotations(x))[2])
    moved = x + torch.tensor([.3, .2, -.1], dtype=x.dtype)
    er = float(a.energies(moved, a.rotations(moved))[2])
    stretch = (x * torch.tensor([1.1, 1., 1.], dtype=x.dtype)).requires_grad_()
    deform = a.energies(stretch, a.rotations(stretch))[2]
    deform.backward()
    assert e0 < 1e-20 and er < 1e-20 and deform > 0 and torch.isfinite(stretch.grad).all()
    return dict(reference_energy=e0, translation_energy=er, stretch_energy=float(deform), stretch_gradient_norm=float(stretch.grad.norm()))

def collision_control():
    body = dict(V=V + [4., 0., 0.], F=F, F_solid=F)
    ring = dict(V=V.copy(), F=F.copy())
    gate = RingCollisionGate(body, ring)
    ok, unchanged, _ = gate.check(body, body)
    candidate = dict(body, V=V + [.5, 0., 0.])
    no, penetrated, _ = gate.check(candidate, body)
    assert ok and not no and penetrated['body_max_mm'] > .1
    return dict(unchanged_accepted=ok, collision_accepted=no, penetration_mm=penetrated['body_max_mm'], epsilon_mm=float(gate.epsilon))

def p3d_depth_control():
    from pytorch3d.structures import Meshes
    from pytorch3d.renderer import MeshRasterizer, RasterizationSettings
    from pytorch3d.utils import cameras_from_opencv_projection
    from pytorch3d.ops import interpolate_face_attributes
    size = (32, 32)
    K = np.array([[20., 0., 15.], [0., 20., 15.], [0., 0., 1.]])
    Ke = K.copy(); Ke[:2, 2] += .5
    pts = np.array([[-2., -2., 5.], [2., -2., 5.], [0., 2., 5.]])
    faces = np.array([[0, 1, 2]])
    vt = torch.tensor(pts, dtype=torch.float32, requires_grad=True)
    mesh = Meshes(verts=[vt], faces=[torch.tensor(faces)])
    camera = cameras_from_opencv_projection(torch.eye(3)[None], torch.zeros((1, 3)), torch.tensor(Ke, dtype=torch.float32)[None], torch.tensor([size], dtype=torch.float32))
    raster = MeshRasterizer(cameras=camera, raster_settings=RasterizationSettings(image_size=size, blur_radius=0., faces_per_pixel=1, bin_size=0, perspective_correct=True))
    fr = raster(mesh)
    uv = np.array([[15, 15], [16, 15], [14, 16]])
    fid = fr.pix_to_face[0, uv[:, 1], uv[:, 0]]
    bary = fr.bary_coords[0, uv[:, 1], uv[:, 0]]
    p = interpolate_face_attributes(fid[None, :, None, :], bary[None, :, None, :, :], vt[mesh.faces_packed()])[0, :, 0, 0, :]
    z = p[:, 2]
    independent = independent_rays(pts, faces, uv, K, np.eye(4))
    err = float(np.max(np.abs(z.detach().numpy() - independent)))
    z.mean().backward()
    assert (fid >= 0).all() and err < 1e-5 and torch.isfinite(vt.grad).all() and vt.grad.norm() > 0
    return dict(device='cpu', metric_axial_depth=z.detach().tolist(), Open3D_ray_axial_depth=independent.tolist(), max_error_mm=err, vertex_gradient_norm=float(vt.grad.norm()), used_zbuf_as_mm=False)

def correspondence_control():
    s = np.array([[0., 0.], [1., 0.], [2., 0.]])
    n = np.tile([0., 1.], (3, 1))
    p = explicit_pairs(s, n, s, n, np.array([True, False, True]), DEFAULT)
    mutual = strict_mutual(s, s, p['source'], p['target'])
    assert p['accepted'].sum() == 4 and mutual.all()
    assert not p['accepted'][p['target'] == 1].any()
    return dict(candidate_N=len(mutual), accepted_N=int(p['accepted'].sum()), ambiguous_target_excluded=True)

def sweep_self_control():
    body = dict(V=V, F=F, F_solid=F, boundary_vertex=np.zeros(len(V), bool), inferred_base_faces=np.zeros(len(F), bool))
    tri = V[F[0]]
    direction = np.cross(tri[1] - tri[0], tri[2] - tri[0])
    sw = BSplineSweep(body, [0], direction, length=.5, samples=6, angles=8, controls=5, device='cpu')
    vertices, info = sw.generate(torch.from_numpy(V))
    assert torch.isfinite(vertices).all() and len(vertices) > len(V)
    assert np.array_equal(vertices[:len(V)].detach().numpy(), V)
    ns = definitions('T34', ['self_intersections'], dict(np=np, o3d=o3d))
    crossing = np.array([[0., 0., 0.], [2., 0., 0.], [0., 2., 0.], [.5, .5, -1.], [.5, .5, 1.], [1., .5, 0.]])
    ff = np.array([[0, 1, 2], [3, 4, 5]])
    positive = ns['self_intersections'](crossing, ff)['intersections']
    crossing[3:] += 10.
    negative = ns['self_intersections'](crossing, ff)['intersections']
    assert positive == 1 and negative == 0
    mesh = trimesh.Trimesh(vertices.detach().numpy(), sw.solid_array, process=False)
    return dict(sweep_vertices=len(vertices), old_vertices_preserved=True, shared_rim=sw.loop.tolist(), sweep_watertight=bool(mesh.is_watertight), crossing_positive_N=positive, separated_negative_N=negative, sweep_scientific_acceptance_not_tested=True)

for name, fn in [('graph_identity_translation_gradient', graph_control), ('SmoothARAP_rigid_and_nonrigid', arap_control), ('Ring_nonworsening_and_penetration', collision_control), ('PyTorch3D_metric_axial_depth_gradient', p3d_depth_control), ('explicit_contour_ambiguity_mutuality', correspondence_control), ('controlled_sweep_and_self_intersection', sweep_self_control)]:
    run(name, fn)
result = dict(all_passed=all(r['passed'] for r in rows), tests=rows, GT_read=False, research_training=False)
(OUT / 'KERNEL_SMOKE_TESTS.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
raise SystemExit(0 if result['all_passed'] else 1)
