"""Invoke the historical evaluated-world Blender exporter with a verified identity lock."""
from catalog import *
import subprocess
BLENDER='/home/liu/blender/blender-5.0.1-linux-x64/blender'
def ensure_gt(mapping):
 if not mapping['blend_candidates']:raise ValueError('NOT_EVALUABLE_GT_IDENTITY_UNRESOLVED')
 candidates=mapping['blend_candidates'];hashes={x['sha256'] for x in candidates}
 if len(hashes)>1:raise ValueError('NOT_EVALUABLE_AMBIGUOUS_BLENDER_VARIANTS')
 case=mapping['group'];folder=TASK/'gt_exports'/case;cache=folder/'CACHE.json'
 if cache.exists():r=read(cache);assert sha(r['mesh_path'])==r['sha256'];return r
 source=candidates[0];assert sha(source['path'])==source['sha256'];folder.mkdir(parents=True,exist_ok=True);request=dict(source=source,group=case,folder=str(folder),identity=mapping,export_kernel='/home/liu/polyp_research/ring-first-3d/experiments/TASK-E4-PYTORCH3D-RING-AWARE-001/runs/FREE_VERTEX_013/code/export_blender_gt.py');save(folder/'REQUEST.json',request)
 with (folder/'EXPORT.log').open('w') as log:subprocess.run([BLENDER,'--background','--factory-startup','--disable-autoexec','--python',str(TASK/'code/gt_blender_adapter.py'),'--',str(folder/'REQUEST.json')],stdout=log,stderr=subprocess.STDOUT,check=True)
 mesh=folder/'evaluation_only'/case/'ORIGINAL_BLENDER_GT_MM.npz';r=dict(group=case,status='VERIFIED_ORIGINAL_BLENDER_SHAPE',mesh_path=str(mesh),sha256=sha(mesh),original_blend=source,unit_factor_to_mm=1.0,extraction_metadata=str(mesh.parent/'GT_EXTRACTION.json'),GT_pose_unknown=True,identity_scope='Historical DXY/name binding; not independent specimen tracking verification');save(cache,r);return r
