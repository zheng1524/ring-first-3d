"""Read-only imports of the frozen 002 consumer and scientific kernels."""
from pathlib import Path
import sys,subprocess,hashlib,json,copy
T=Path(__file__).resolve().parents[1]
ROOT=T.parents[1]
BASE_COMMIT='5a3b02446d76d681eed3521560fe3b99d1312362'
BASE_T=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-R1-BODY-INIT-002/experiments/TASK-V6-R1-DXY-HERO-BODY-INIT-002')
sys.path.insert(0,str(BASE_T/'code'))
from common import read,save,sha,digest,asset,clean,np
from consume_revision import load_configuration as old_load,load_views as old_views
from geometry import *
from observations import scene,cast,o3d
from fit_revision import Problem,weights,evaluate
# No changing imported T/CFG globals: old consumer continues checking 002.
LOCK=[]
for p in sorted((BASE_T/'code').glob('*.py'))+[BASE_T/'config.json',BASE_T/'INITIALIZATION_INDEX.json']:
 rel='experiments/TASK-V6-R1-DXY-HERO-BODY-INIT-002/'+str(p.relative_to(BASE_T))
 raw=subprocess.check_output(['git','show',BASE_COMMIT+':'+rel],cwd=ROOT)
 assert hashlib.sha256(raw).hexdigest()==sha(p),'FROZEN_002_DRIFT: '+str(p)
 LOCK.append(asset(p))
# star import from geometry exports its historical T: restore only this module.
T=Path(__file__).resolve().parents[1]
CONFIG=read(T/'config.json')
def save(path,value):
 path=Path(path);assert T in path.resolve().parents,'003_WRITE_BOUNDARY';path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(clean(value),ensure_ascii=False,indent=2)+'\n')
def scientific_key():
 return digest(dict(code={p.name:sha(p)for p in sorted((T/'code').glob('*.py'))if p.name in ['context003.py','alignment003.py','run003.py','consume003.py']},config=CONFIG,base=LOCK))
def configuration_rows():return read(BASE_T/'INITIALIZATION_INDEX.json')['configs']
def load_inputs(item):
 asset(item['path'],item['sha256']);data=old_load(item['path']);frames,sources=old_views(data['record'])
 for f in frames:
  d=f['DXY_record'];selected=d.get('selected');f['DXY']=dict(d,available=selected is not None,**(selected or {}))
 return data,frames,sources
