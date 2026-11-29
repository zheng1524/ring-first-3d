"""Post-freeze, read-only original Blender extraction; no prediction imports or edits.
World evaluated mesh extraction follows historical export_blender_gt.py.
Units come exclusively from native METRIC scene settings, never nominal dimensions.
"""
import bpy, sys, json, hashlib
import numpy as np
from pathlib import Path
T = Path(__file__).resolve().parent.parent
expected = '2033aa8a05274786fe1d0035977dd3b56edb90b2e59f44cc54609fc9953e1186'
assert hashlib.sha256((T/'PREDICTION_FREEZE.json').read_bytes()).hexdigest() == expected
sources = [
 ('GP_IIa_4.5mm_closed_R10_single_refY','/home/liu/ultralytics-main/polyp_detection/息肉建模/02a-4.5-1/息肉.blend','d0bdf42386da738fbf6e1bc719d731988e2a2c69dd9324cb0a6d8a9b754daee4'),
 ('GP_Ip_10.3mm_closed_R5_single_refY','/home/liu/polyp_research/新建息肉建模(1)/01p-10.3-（10.3、10.3、12.7）/息肉.blend','ba9e57e895f30ee58ae99f318c8ab7533bb6943482495f732fbfd7217f907350'),
 ('GP_Ip_12.0mm_closed_R10_single_refY','/home/liu/polyp_research/01p型/01p-12-/息肉.blend','fb448629ee17dce682632f886f714472e4df1d43825092fbf604415c6511de5a'),
 ('GP_IIa_5.2mm_closed_R10_single_refY','/home/liu/ultralytics-main/polyp_detection/息肉建模/02a-5.2-1.1/息肉.blend','24bac7ef99f7fb105986b45697fa5d5ad7c0c5bdfadff4438569014309edea21'),
 ('GP_Is_10.5mm_closed_R5_single_refY','/home/liu/ultralytics-main/polyp_detection/息肉建模/01s-10.5-3.7/息肉.blend','cfe1198139a593d7f1f38122fe138a637eee183f62f645903218ea1906c2fcd5')]
records = []
for group, path, sha in sources:
 p = Path(path)
 assert hashlib.sha256(p.read_bytes()).hexdigest() == sha
 bpy.ops.wm.open_mainfile(filepath=str(p))
 scene = bpy.context.scene
 inventory = [dict(name=o.name,type=o.type) for o in scene.objects]
 meshes = [o for o in scene.objects if o.type=='MESH']
 record = dict(group=group, source_path=str(p), source_sha256=sha, inventory=inventory,
  scene_unit_system=scene.unit_settings.system, scene_scale_length=scene.unit_settings.scale_length,
  Blender=bpy.app.version_string, prediction_freeze_sha256=expected)
 # Historical G01/G09 locks specify 球体; the other author files must be unambiguous.
 if len(meshes)!=1 or scene.unit_settings.system!='METRIC':
  record['status']='NEEDS_OBJECT_OR_UNITS_VERIFICATION'; records.append(record); print(json.dumps(record,ensure_ascii=False),flush=True); continue
 o=meshes[0]; deps=bpy.context.evaluated_depsgraph_get(); eo=o.evaluated_get(deps); m=eo.to_mesh(); m.calc_loop_triangles()
 M=np.array(eo.matrix_world); V=np.array([v.co[:] for v in m.vertices]); V=(np.c_[V,np.ones(len(V))]@M.T)[:,:3]*(scene.unit_settings.scale_length*1000)
 F=np.array([t.vertices[:] for t in m.loop_triangles],dtype=np.int64)
 directory=T/'evidence'/'gt_original'/group; directory.mkdir(parents=True,exist_ok=True)
 dest=directory/'ORIGINAL_BLENDER_GT_MM.npz'; np.savez_compressed(dest,V=V,F=F)
 record.update(status='EXPORTED',mesh_path=str(dest),mesh_sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),unit_factor_to_mm=1.0,native_unit_factor_to_mm=scene.unit_settings.scale_length*1000,
  selected_object=o.name,object_selection_basis='Only MESH object in original author scene; no geometric selection',matrix_world=M.tolist(),modifiers=[dict(name=x.name,type=x.type) for x in o.modifiers],
  original_vertex_N=len(o.data.vertices),vertex_N=len(V),face_N=len(F),material_slots=[x.name for x in o.data.materials],polygon_material_indices=sorted(set(int(x.material_index) for x in m.polygons)),
  geometry_modified=False,cap_faces_removed=False)
 eo.to_mesh_clear(); records.append(record); print('GT_EXPORTED',group,len(V),len(F),flush=True)
(T/'evidence'/'BLENDER_EXPORTS.json').write_text(json.dumps(records,ensure_ascii=False,indent=2))
assert hashlib.sha256((T/'PREDICTION_FREEZE.json').read_bytes()).hexdigest() == expected
