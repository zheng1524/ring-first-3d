"""Task008 boundary: verified003 input; historical code is imported read-only."""
from pathlib import Path
import sys,os
T8=Path(__file__).resolve().parents[1]
FROZEN005=T8.parent/'TASK-V6-R1-HERO-BODY-ALTERNATING-PILOT-005'
FROZEN006=T8.parent/'TASK-V6-R1-HERO-BODY-ALTERNATING-006'
FROZEN007=T8.parent/'TASK-V6-R1-CONTOUR-SPARSE-HERO-GROWTH-007'
sys.path.insert(0,str(FROZEN005/'code'))
import context005 as c5
c5.T5=T8
from context005 import *
T5=T7=T8
CFG=read(T8/'config.json')
RUN_ROOT=Path(os.environ.get('RF3D008_RUN_ROOT',str(T8/'runs/results'))).resolve()
assert T8 in RUN_ROOT.parents,'Replay output must remain inside008 boundary'
for folder in (FROZEN006,FROZEN007):sys.path.append(str(folder/'code'))
# Route pure imported007/006 adapters through the008 write boundary.
sys.modules['bootstrap007']=sys.modules[__name__]
sys.modules['bootstrap006']=sys.modules[__name__]
def ensure_unfrozen():
 assert RUN_ROOT!=T8/'runs/results' or not (T8/'PREDICTION_FREEZE.json').exists(),'Frozen prediction; set RF3D008_RUN_ROOT to a new008 replay directory'
def key008():
 return c3.digest(dict(code={str(p.relative_to(T8/'code')):sha(p)for p in (T8/'code').rglob('*.py')if p.name in ['bootstrap008.py','run008.py','search008.py','objective008.py','gates008.py','topology008.py','dense014.py','historical.py']},config=read(T8/'config.json'),cases=sha(T8/'CASES.json'),kernels=sha(T8/'evidence/KERNEL_HASHES.json')))
