"""Run with Blender --background --factory-startup --disable-autoexec --python ... .

Never saves .blend files. Inventories every scene object and measures each evaluated mesh.
Mesh arrays remain in a user-specified local cache; only metadata is published.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

import bpy
import bmesh
import numpy as np

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from audit_math import mesh_metrics

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--cache',required=True); ap.add_argument('--output',required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    cache=Path(args.cache); cache.mkdir(parents=True,exist_ok=True)
    roots=json.loads((ROOT/'inputs/local_roots.json').read_text())['blend_roots']
    inventory=list(csv.DictReader((ROOT/'inputs/blend_inventory.csv').open()))
    results=[]
    for item in inventory:
        if item['primary_candidate']!='True': continue
        path=Path(roots[item['root_id']])/item['relative_path']
        assert hashlib.sha256(path.read_bytes()).hexdigest()==item['sha256']
        bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
        scene=bpy.context.scene
        unit=scene.unit_settings
        factor=float(unit.scale_length)*1000
        entry=dict(item,blender_version=bpy.app.version_string,scene_name=scene.name,unit_system=unit.system,
                   unit_scale_length=float(unit.scale_length),unit_length=unit.length_unit,factor_to_mm=factor,
                   objects=[],mesh_objects=[])
        depsgraph=bpy.context.evaluated_depsgraph_get()
        for obj in scene.objects:
            entry['objects'].append(dict(name=obj.name,type=obj.type,hide_render=obj.hide_render,hide_viewport=obj.hide_viewport))
            if obj.type!='MESH':continue
            evaluated=obj.evaluated_get(depsgraph)
            mesh=evaluated.to_mesh(preserve_all_data_layers=True,depsgraph=depsgraph)
            try:
                mesh.calc_loop_triangles()
                local=np.empty(len(mesh.vertices)*3); mesh.vertices.foreach_get('co',local);local=local.reshape(-1,3)
                matrix=np.array(evaluated.matrix_world,dtype=np.float64)
                vertices=(local@matrix[:3,:3].T+matrix[:3,3])*factor
                faces=np.empty(len(mesh.loop_triangles)*3,dtype=np.int32)
                mesh.loop_triangles.foreach_get('vertices',faces);faces=faces.reshape(-1,3)
                if not len(faces):continue
                metrics=mesh_metrics(vertices,faces)
                # Blender's independent implementation includes the same evaluated modifiers and world transform.
                bm=bmesh.new();bm.from_mesh(mesh);bm.transform(evaluated.matrix_world)
                metrics['bmesh_signed_volume_mm3']=bm.calc_volume(signed=True)*factor**3
                metrics['bmesh_area_mm2']=sum(p.calc_area() for p in bm.faces)*factor**2
                bm.free()
                mesh_hash=hashlib.sha256(vertices.astype('<f8').tobytes()+faces.astype('<i4').tobytes()).hexdigest()
                cache_path=cache/(item['sha256'][:12]+'_'+hashlib.sha256(obj.name.encode()).hexdigest()[:8]+'.npz')
                np.savez_compressed(cache_path,vertices_mm=vertices,faces=faces)
                metrics.update(object_name=obj.name,mesh_sha256=mesh_hash,local_cache_path=str(cache_path),
                               matrix_world=matrix.tolist(),object_scale=list(obj.scale),
                               modifiers=[dict(name=m.name,type=m.type,show_viewport=m.show_viewport,show_render=m.show_render) for m in obj.modifiers])
                entry['mesh_objects'].append(metrics)
            finally:evaluated.to_mesh_clear()
        assert hashlib.sha256(path.read_bytes()).hexdigest()==item['sha256']
        results.append(entry)
        Path(args.output).write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
        print('AUDIT',item['root_id'],item['relative_path'],[(r['object_name'],r['dimensions_mm'],r['volume_status']) for r in entry['mesh_objects']],flush=True)

if __name__=='__main__':main()
