"""Read-only frozen 003 input; all outputs are confined to task005."""
from pathlib import Path
import sys,json,hashlib,subprocess
T5=Path(__file__).resolve().parents[1]
T3=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-R1-BASE-FIRST-003/experiments/TASK-V6-R1-BASE-FIRST-HERO-ALIGNMENT-003')
sys.path.insert(0,str(T3/'code'))
import context003 as c3
from consume003 import load_configuration,corrected_source
import numpy as np
from observations import scene,cast,o3d
from geometry import project,rays,corrected_points,trimesh
from fit_revision import weights
read=c3.read;sha=c3.sha;asset=c3.asset
KERNEL=Path('/home/liu/ring_first_3d_workspace/src/ring_first_3d/mainline/lineage/experiments/TASK-E4-STRUCTURED-BODY-UPDATE-002/code')
sys.path.append(str(KERNEL))
from deformation_graph import DeformationGraph
from smooth_arap import SmoothARAP

def save(path,data):
 p=Path(path).resolve();assert T5 in p.parents;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(c3.clean(data),ensure_ascii=False,indent=2)+'\n')

def items():return [i for c in read(T5/'CASES.json')['cases'] for i in c['configurations']]

def load(item):
 for k in ['result','body','base']:asset(item[k]['path'],item[k]['sha256'])
 data=load_configuration(item['result']['path']);r=data['record'];frames,sources=c3.old_views(r)
 for f in frames:
  d=f['DXY_record'];f['DXY']=dict(d,available=d.get('selected')is not None,**(d.get('selected')or {}))
 assert [x['source_id']for x in r['bias']]==[s['meta']['source_id']for s in sources]
 asset(r['cad']['path'],r['cad']['sha256']);data.update(frames=frames,sources=sources,cad=dict(np.load(r['cad']['path'])),bias=np.array([x['b_mm']for x in r['bias']]),item=item)
 video_cads={}
 for ip,ih in zip(r['source_indices'],r['source_index_sha256']):
  asset(ip,ih);idx=read(ip);ca=idx['cad'];asset(ca['path'],ca['sha256']);cc=dict(np.load(ca['path']));M=np.asarray(r['video_transforms'][idx['case']]);video_cads[idx['case']]=dict(V=cc['V']@M[:3,:3].T+M[:3,3],F=cc['F'],identity=ca,transform=M)
 data['video_cads']=video_cads
 return data

for entry in read(T5/'evidence/KERNEL_HASHES.json')['kernels']:
 if Path(entry['path']).name in ['deformation_graph.py','smooth_arap.py']:asset(entry['path'],entry['sha256'])

def key():return c3.digest(dict(code={p.name:sha(p)for p in (T5/'code').glob('*.py')if p.name in ['context005.py','model005.py','objective005.py','source005.py','guards005.py','run005.py']},config=read(T5/'config.json'),cases=sha(T5/'CASES.json'),kernels=sha(T5/'evidence/KERNEL_HASHES.json')))
