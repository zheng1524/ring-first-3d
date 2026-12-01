"""013 output boundary and read-only frozen pipeline imports."""
from pathlib import Path
import sys,json,hashlib,os,csv
import numpy as np
T=Path(__file__).resolve().parents[1]
W=T.parents[1]
CACHE=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-R1-FAST-011')
T12=CACHE/'experiments/TASK-V6-R1-MULTIVIEW-ELLIPTICAL-GROWTH-012'
sys.path[:0]=[str(CACHE/'src'),str(T12/'code')]
import run012
from cohort012 import records,verified_case,sha
from sweep007 import _json,normalize_body
from contracts013 import select_rows,formal_body,local_residual
import torch
torch.set_num_threads(2)
ENV=run012.run011.init_source(run012.SOURCE_ROOT)
ENV['r9']=ENV['run009']

def save(path,value):
    path=Path(path).resolve()
    if T not in path.parents:raise ValueError('013_OUTPUT_BOUNDARY')
    path.parent.mkdir(parents=True,exist_ok=True);_json(path,value)

def read(path):return json.loads(Path(path).read_text())

def table(path,rows):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    if not rows:return
    fields=list(dict.fromkeys(k for row in rows for k in row))
    with path.open('w') as f:
        writer=csv.DictWriter(f,fields,lineterminator="\n");writer.writeheader()
        for row in rows:writer.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v for k,v in row.items()})

def source(index):
    record=records()[index]
    original=T12/'runs/source'/record['item']['group']/record['item']['configuration']/'SOURCE.json'
    locked=read(original)
    # Prefer the actual SOURCE path; do not derive a different replay folder.
    record['source_folder']=locked['source_folder']
    result,receipt=verified_case(record,ENV)
    for key in ('P0_sha256','P1_sha256','ANCHORS_sha256','coordinate_frame','source_008_code_key'):
        if locked[key]!=receipt[key]:raise ValueError('012_SOURCE_IDENTITY_MISMATCH:'+key)
    receipt.update(source012_path=str(original),source012_sha256=sha(original),base_commit='12a6448537c826124a2c92b8de2de55d56783230')
    return result,receipt

def folder(index):
    r=records()[index]['item'];return T/'runs'/r['group']/r['configuration']
