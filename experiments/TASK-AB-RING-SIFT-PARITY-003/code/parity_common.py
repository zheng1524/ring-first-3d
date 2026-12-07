from pathlib import Path
import json,hashlib,sys
import numpy as np

TASK=Path(__file__).resolve().parents[1]
ROOT=TASK.parents[1]
OLD=Path('/home/liu/ring_first_3d_ab_ring_sift_expand_002/experiments/TASK-AB-RING-SIFT-EXPAND-002')
SNAPSHOT=Path('/home/liu/ring_first_3d_workspace/runs/v6_r1_full_b_001/snapshots/29874fe61f59c429fb83d2377ab707c847992ef8')

def read(p):return json.loads(Path(p).read_text())
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for block in iter(lambda:f.read(1048576),b''):h.update(block)
    return h.hexdigest()
def array_sha(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def clean(x):
    if isinstance(x,dict):return {str(k):clean(v) for k,v in x.items()}
    if isinstance(x,(list,tuple)):return [clean(v) for v in x]
    if isinstance(x,np.ndarray):return clean(x.tolist())
    if isinstance(x,np.generic):return clean(x.item())
    if isinstance(x,float) and not np.isfinite(x):return None
    if isinstance(x,Path):return str(x)
    return x
def save(p,x):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(clean(x),indent=2,ensure_ascii=False,allow_nan=False)+'\n')
def prior_modules():
    sys.path.insert(0,str(OLD/'code'))
    import common,assets,solve_batch
    return common,assets,solve_batch
