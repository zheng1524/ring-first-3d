"""Postfreeze unit/object inventory only; never saves the source Blender file."""
import bpy,json,hashlib
from pathlib import Path
T=Path(__file__).resolve().parents[2]
expected='b8c930adc1c0c51e96430c540b2684b77b9fc7fb7161b671107dc2ff52642a3f'
assert hashlib.sha256((T/'PREDICTION_FREEZE.json').read_bytes()).hexdigest()==expected
path=Path('/home/liu/polyp_research/01p型/01p-2.8-/息肉.blend');before=hashlib.sha256(path.read_bytes()).hexdigest();assert before=='7b46e584817bb62ba4cdf3bf27035bb5b703885a2526470164d7dc9ccb56efbf'
bpy.ops.wm.open_mainfile(filepath=str(path));sc=bpy.context.scene
result=dict(source_path=str(path),sha256=before,scene_unit_system=sc.unit_settings.system,scene_scale_length=sc.unit_settings.scale_length,scene_length_unit=sc.unit_settings.length_unit,Blender=bpy.app.version_string,inventory=[dict(name=o.name,type=o.type,material_slots=[m.name for m in o.data.materials]if o.type=='MESH'else None,polygon_material_indices=sorted(set(int(p.material_index)for p in o.data.polygons))if o.type=='MESH'else None)for o in sc.objects],prediction_freeze_sha256=expected)
Path(__file__).with_name('ORIGINAL_INVENTORY.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
assert hashlib.sha256(path.read_bytes()).hexdigest()==before
print(json.dumps(result,ensure_ascii=False))
