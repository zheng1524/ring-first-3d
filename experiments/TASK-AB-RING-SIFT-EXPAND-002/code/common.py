"""Shared path/serialization boundary; original 001 scientific functions imported."""
from pathlib import Path
import importlib.util
import sys
import json
import csv
import hashlib
import numpy as np

TASK=Path(__file__).resolve().parents[1]
ROOT=TASK.parents[1]
PREVIOUS=ROOT/'experiments/TASK-AB-RING-HERO-001'
sys.path.insert(0,str(PREVIOUS/'code'))
spec=importlib.util.spec_from_file_location('prior001',PREVIOUS/'code/run.py')
prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
f=prior.f

def read(p):return json.loads(Path(p).read_text())
def sha(p):return f.sha(Path(p))
def array_sha(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()

def save(p,value):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(prior.clean(value),indent=2,ensure_ascii=False,allow_nan=False)+'\n')

def table(name,rows):
    save(TASK/'metrics'/(name+'.json'),rows)
    if not rows:return
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with (TASK/'metrics'/(name+'.csv')).open('w') as out:
        w=csv.DictWriter(out,keys,lineterminator='\n');w.writeheader()
        for r in rows:w.writerow({k:json.dumps(prior.clean(v),ensure_ascii=False) if isinstance(v,(dict,list,tuple,np.ndarray)) else prior.clean(v) for k,v in r.items()})

def score(pred,b):
    row,mae,common=f.score(pred,b)
    union=row['target_Polyp_pixels']+row['predicted_outside_target_pixels']
    row['IoU']=row['common_pixels']/union if union else None
    return row,mae,common

def foreground(a,b):return prior.project(a,b,cad=False)
