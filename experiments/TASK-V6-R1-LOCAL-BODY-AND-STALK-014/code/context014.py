"""014 output boundary; frozen 003/008/012/013 imported read-only."""
from pathlib import Path
import sys,json,csv,time,hashlib,os
import numpy as np
CODE_T=Path(__file__).resolve().parents[1];W=CODE_T.parents[1]
T=Path(os.environ.get('TASK014_OUTPUT_ROOT',str(CODE_T))).resolve()
if str(T).startswith(('/home/liu/new-polyp-dxy','/home/liu/polyp_research')):raise ValueError('READONLY_UPSTREAM_OUTPUT_FORBIDDEN')
T13=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-R1-HISTORICAL-013/experiments/TASK-V6-R1-HISTORICAL-STALK-GROWTH-013')
sys.path.insert(0,str(T13/'code'))
import context013 as prior
from context013 import ENV,records,sha,torch,normalize_body
from sweep007 import _json
import cohort012
if not cohort012.INDEX003.exists():
    cohort012.INDEX003=Path("/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-R1-BASE-FIRST-003/experiments/TASK-V6-R1-BASE-FIRST-HERO-ALIGNMENT-003/ALIGNED_INITIALIZATION_INDEX.json")
    assert sha(cohort012.INDEX003)=="289aeefba9a199a0135b06b375ee1fc7da58853870df8d2d6216742460060098"
import growth013 as growth
from contracts014 import *

def save(path,value):
    path=Path(path).resolve()
    if T not in path.parents:raise ValueError('014_OUTPUT_BOUNDARY')
    path.parent.mkdir(parents=True,exist_ok=True);_json(path,value)

def read(p):return json.loads(Path(p).read_text())
def table(p,rows):
    if T not in Path(p).resolve().parents:raise ValueError('014_OUTPUT_BOUNDARY')
    prior.table(p,rows)
def folder(i):
    item=records()[i]['item'];return T/'runs'/item['group']/item['configuration']
def oldfolder(i):
    item=records()[i]['item'];return T13/'runs'/item['group']/item['configuration']
def mutable():
    if (T/'PREDICTION_FREEZE.json').exists():raise ValueError('PREDICTIONS_FROZEN')
def source(i):
    result,receipt=prior.source(i);old=read(oldfolder(i)/'SOURCE.json')
    for k in ('P0_sha256','P1_sha256','ANCHORS_sha256','coordinate_frame','source_008_code_key','screen_decision'):
        assert receipt[k]==old[k],k
    receipt.update(source013_path=str(oldfolder(i)/'SOURCE.json'),source013_sha256=sha(oldfolder(i)/'SOURCE.json'),base_commit='1537931678e1e58fc3207299b7a9a8012935a41e')
    return result,receipt
# Redirect only output serialization of the imported candidate adapter.
# No source file or upstream scientific state is modified.
growth.save=save
