from pathlib import Path
import sys,datetime,shutil,traceback
ROOT=Path(__file__).resolve().parents[3];TASK22=Path(__file__).resolve().parents[1]
for name in ['TASK-017-HERO-STITCH-PILOT','TASK-018-REAL-HERO-STITCH-PILOT','TASK-019-FROZEN-HERO-SOLID-FIT']:
 sys.path.insert(0,str(ROOT/'experiments'/name/'code'))
from solid019 import *
from evaluate019 import table
import geometry018 as geo
T21=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-021/experiments/TASK-021-MULTI-HERO-HEAD-REFINEMENT')
T19=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-019/experiments/TASK-019-FROZEN-HERO-SOLID-FIT')
BASE='b1bd5e8958f74cfb7227988b6b9823a5affee008'
CASES=[dict(id='Ip103_R5',index=2),dict(id='Ip20_R10_005',index=5)]
COLORS=np.array([[46,164,214,255],[239,139,46,255]],np.uint8)
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def check_freeze(run,name):
 r=read(run/name)
 for p,h in r['files'].items():assert sha(run/p)==h,(name,p)
 return r
def freeze(run,name,extra=None):
 paths=[p for p in run.rglob('*') if p.is_file() and 'config' not in p.relative_to(run).parts]
 r=dict(UTC=now(),files={str(p.relative_to(run)):sha(p) for p in paths},code_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),**(extra or {}));save(run/name,r);return r
def guard(frames,run,phase):
 from capture019 import install_guard
 full=[]
 for f in frames:
  f=dict(f)
  if f['role']=='HOLDOUT':
   root=Path(next(v['curves'] for v in frames if v.get('curves'))).parents[2];f['curves']=str(root/f['case']/f['id']/'CURVES.npz')
  full.append(f)
 seen,blocked=install_guard(full)
 def checkpoint():save(run/(phase+'_IO.json'),dict(UTC=now(),accessed=sorted(set(seen)),blocked_HOLDOUT_paths_N=len(blocked),phase=phase,GT_read=False,P0_P1_read=False))
 return checkpoint

def verify_prediction(run):
 r=check_freeze(run,'PREDICTION_FREEZE.json');assert not r['GT_read'] and not r['HOLDOUT_decoded']
 for p,h in r['code'].items():assert sha(ROOT/p)==h,('CODE_CHANGED',p)
 return r
