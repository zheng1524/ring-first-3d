"""Task-local adapters; original geometry and historical definitions are reused."""
import ast
import hashlib
import json
import subprocess
from pathlib import Path
import sys
import numpy as np
import cv2
import trimesh
from scipy.ndimage import distance_transform_edt

ROOT=Path(__file__).resolve().parents[3]
TASK=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from ring_first_3d.contracts.coordinates import unproject,project
from ring_first_3d.synthetic.raster import ray_map,scene
from ring_first_3d.sim.geometry import cast,closest
BASE='e4f9c4ddfbf2010f8f20159320d60ebf69b5507e'
SOURCE=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-R1-DIAGNOSIS-016/experiments/TASK-V6-R1-CONTROLLED-BODY-STALK-DIAGNOSIS-016/controls/STALK_IP88_A')
REUSE={}
def historical(path,names,ns):
    raw=subprocess.check_output(['git','-C',str(ROOT),'show',BASE+':'+path])
    REUSE[path]=hashlib.sha256(raw).hexdigest()
    nodes=[n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name in names]
    assert {n.name for n in nodes}==set(names)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),path,'exec'),ns)
    return ns
ns=historical('experiments/TASK-V6-R1-BASE-FIRST-HERO-ALIGNMENT-003/code/alignment003.py',['apply_axial'],dict(np=np))
apply_axial=ns['apply_axial']
ns=historical('experiments/TASK-V6-R1-CONTROLLED-BODY-STALK-DIAGNOSIS-016/code/adapter016.py',['guarded_numpy_loader','require_fit_role'],dict(Path=Path))
guarded_numpy_loader=ns['guarded_numpy_loader'];require_fit_role=ns['require_fit_role']
_mesh_ns=historical('experiments/TASK-E4-UNIFIED-PIPELINE-COMPLETION-002/code/frozen_calibration/v6_common.py',['depth_mesh'],dict(np=np,trimesh=trimesh,unproject=lambda z,C,uv,K:unproject(uv,z,K,C)))

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text())
def save(path,obj):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    def convert(x):
        if isinstance(x,np.ndarray):return x.tolist()
        if isinstance(x,np.generic):return x.item()
        if isinstance(x,Path):return str(x)
        raise TypeError(type(x).__name__)
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2,default=convert)+'\n')
def table(path,rows):
    import csv
    Path(path).parent.mkdir(parents=True,exist_ok=True)
    with open(path,'w') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def patch(z,mask,K,C):
    _mesh_ns['K']=K
    m=_mesh_ns['depth_mesh'](z,mask,C,np.zeros((*z.shape,3),np.uint8))
    valid=mask&np.isfinite(z)&(z>0);y,x=np.nonzero(valid)
    return dict(V=np.asarray(m.vertices),F=np.asarray(m.faces),uv=np.c_[x,y])
def area(mesh):
    v=mesh['V'][mesh['F']]
    return float(np.linalg.norm(np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]),axis=1).sum()/2)
def merge(a,b,keep):
    return dict(V=np.r_[a['V'],b['V']],F=np.r_[a['F'],b['F'][keep]+len(a['V'])],
                face_source=np.r_[np.zeros(len(a['F']),np.int8),np.ones(int(keep.sum()),np.int8)],
                source_face=np.r_[np.arange(len(a['F'])),np.flatnonzero(keep)],
                vertex_source=np.r_[np.zeros(len(a['V']),np.int8),np.ones(len(b['V']),np.int8)],
                native_uv=np.r_[a['uv'],b['uv']])
def stable_mask(mesh,shape):
    mask=np.zeros(shape,bool);uv=mesh['uv'];mask[uv[:,1],uv[:,0]]=True
    edge=distance_transform_edt(mask)[uv[:,1],uv[:,0]]
    return (edge>=6)&(mesh['V'][:,2]>=np.median(mesh['V'][:,2]))
def split_pixels(uv):return ((uv[:,0]//8+uv[:,1]//8)%2)==0

def load_fit(frame):
    require_fit_role(frame)
    for key,h in [('RGB','RGB_sha256'),('Mask','Mask_sha256'),('native_depth','depth_sha256')]:
        assert sha(frame[key])==frame[h],('IDENTITY_MISMATCH',frame['original_id'],key)
    z=np.load(frame['native_depth'])['depth_mm'];mask=cv2.imread(frame['Mask'],0)
    m=patch(z,mask==1,np.asarray(frame['K']),np.asarray(frame['C']))
    return m,z,mask
