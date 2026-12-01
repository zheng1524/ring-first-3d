"""Import frozen methods and strictly isolate TASK-016 output and real FIT inputs."""
from pathlib import Path
import os, sys, json, hashlib, csv, time
T = Path(__file__).resolve().parents[1]
W = T.parents[1]
T15 = Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-R1-POSE-015/experiments/TASK-V6-R1-POSE-AND-STALK-HYPOTHESES-015')
os.environ['TASK015_OUTPUT_ROOT'] = str(T/'real')
os.environ['TASK014_OUTPUT_ROOT'] = str(T/'adapters014')
os.environ['TASK013_OUTPUT_ROOT'] = str(T/'adapters013')
sys.path.insert(0, str(T15/'code'))
sys.path.insert(0, str(T15/'qa'))
import context015 as c15
import strict_entry015
import numpy as np

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p): return json.loads(Path(p).read_text())
def clean(v):
    if isinstance(v,np.ndarray): return clean(v.tolist())
    if isinstance(v,np.generic): return clean(v.item())
    if isinstance(v,dict): return {str(k):clean(x) for k,x in v.items()}
    if isinstance(v,(tuple,list)): return [clean(x) for x in v]
    return v
def save(p,v):
    p=Path(p).resolve();assert T in p.parents
    p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(clean(v),ensure_ascii=False,indent=2)+'\n')
def table(p,rows):
    p=Path(p).resolve();assert T in p.parents;p.parent.mkdir(parents=True,exist_ok=True)
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with p.open('w') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows([{k:json.dumps(clean(v),ensure_ascii=False) if isinstance(v,(dict,list,np.ndarray)) else v for k,v in r.items()} for r in rows])

STRICT_BOUNDARY = strict_entry015.install()
def real(i,native=False):
    return c15.prepare(i,native=native,write=False)
def old(i):
    item=c15.records()[i]['item'];return T15/'runs'/item['group']/item['configuration']
