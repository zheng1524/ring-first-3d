"""Postfreeze, read-only export of audited author Blender meshes in native mm."""
import bpy
import hashlib
import json
from pathlib import Path

import numpy as np

TASK = Path(__file__).resolve().parent.parent
FREEZE_SHA = '5ec56e7f29cbdbae6fefc03565bcf515a0e85d5e8dcc27fb0291ca872715d7f9'
SOURCES = (
    ('GP_Ip_20.0mm_closed_R10_single_refY',
     '/home/liu/ultralytics-main/polyp_detection/息肉建模/01p-20-/息肉.blend',
     'a5c19571ea8ee6eb5b7f2037c95e7e9d8343baa60f8132dee68b592c49be5032'),
    ('GP_Ip_8.8mm_closed_R10_single_refY',
     '/home/liu/polyp_research/新建息肉建模(1)/01p-8.8-（8.8、8.78、10.2）/息肉.blend',
     'da4a4b6f36381103320c0e31992499b431d87d97bdb6dcbd0946aea5c813a2ab'),
    ('GP_Ip_5.6mm_closed_R10_single_refY',
     '/home/liu/polyp_research/新建息肉建模(1)/01p-5.6-（5.72、5.63、7.41）/息肉.blend',
     'fa0358f3097ccb07e998a6bee6e29d2f88a521a4211b394339d75e55b4534ba1'),
)

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

assert sha(TASK / 'PREDICTION_FREEZE.json') == FREEZE_SHA
records = []
for group, source_name, source_sha in SOURCES:
    source = Path(source_name)
    assert sha(source) == source_sha
    bpy.ops.wm.open_mainfile(filepath=str(source))
    scene = bpy.context.scene
    inventory = [dict(name=obj.name, type=obj.type) for obj in scene.objects]
    meshes = [obj for obj in scene.objects if obj.type == 'MESH']
    record = dict(group=group, source_path=str(source), source_sha256=source_sha,
                  prediction_freeze_sha256=FREEZE_SHA, inventory=inventory,
                  scene_unit_system=scene.unit_settings.system,
                  scene_scale_length=scene.unit_settings.scale_length,
                  Blender=bpy.app.version_string)
    if len(meshes) != 1 or scene.unit_settings.system != 'METRIC':
        record['status'] = 'NEEDS_OBJECT_OR_UNITS_VERIFICATION'
    else:
        obj = meshes[0]
        evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = evaluated.to_mesh()
        mesh.calc_loop_triangles()
        matrix = np.array(evaluated.matrix_world)
        vertices = np.array([vertex.co[:] for vertex in mesh.vertices])
        vertices = (np.c_[vertices, np.ones(len(vertices))] @ matrix.T)[:, :3]
        vertices *= scene.unit_settings.scale_length * 1000.0
        faces = np.array([triangle.vertices[:] for triangle in mesh.loop_triangles], dtype=np.int64)
        destination = TASK / 'evidence/gt_original012' / group / 'ORIGINAL_BLENDER_GT_MM.npz'
        destination.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(destination, V=vertices, F=faces)
        record.update(status='EXPORTED', mesh_path=str(destination), mesh_sha256=sha(destination),
                      selected_object=obj.name, object_selection_basis='Only MESH object in original author scene',
                      matrix_world=matrix.tolist(), native_unit_factor_to_mm=scene.unit_settings.scale_length * 1000.0,
                      export_unit='mm', unit_factor_to_mm=1.0,
                      modifiers=[dict(name=modifier.name, type=modifier.type) for modifier in obj.modifiers],
                      original_vertex_N=len(obj.data.vertices), vertex_N=len(vertices), face_N=len(faces),
                      bbox_extent_mm=np.ptp(vertices, axis=0).tolist(),
                      geometry_modified=False, cap_faces_removed=False)
        evaluated.to_mesh_clear()
    records.append(record)
    print('012_GT_EXPORT', group, record['status'], record.get('mesh_sha256'), flush=True)
path = TASK / 'evidence/BLENDER_EXPORTS012.json'
path.write_text(json.dumps(records, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
assert sha(TASK / 'PREDICTION_FREEZE.json') == FREEZE_SHA
