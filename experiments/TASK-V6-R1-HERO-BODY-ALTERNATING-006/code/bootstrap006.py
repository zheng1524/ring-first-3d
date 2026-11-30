"""Import frozen005 implementations with a task-local output boundary only."""
from pathlib import Path
import sys,hashlib,json
T6=Path(__file__).resolve().parents[1]
FROZEN005=T6.parent/'TASK-V6-R1-HERO-BODY-ALTERNATING-PILOT-005'
sys.path.insert(0,str(FROZEN005/'code'))
import context005 as c5
# No source file mutations. Legacy save() asserts this new experiment boundary.
c5.T5=T6
from context005 import *
T5_READONLY=FROZEN005
T5=T6
CFG=read(T6/'config.json')
def key006():
 return c3.digest(dict(code={p.name:sha(p)for p in (T6/'code').glob('*.py')if p.name in ['bootstrap006.py','alignment006.py','run006.py','growth006.py','topology006.py','guard006.py']},config=CFG,cases=sha(T6/'CASES.json'),reused005={p.name:sha(p) for p in (FROZEN005/'code').glob('*.py')},base='40f1f5511dfab897533b1fd71134032793c04f32'))
def ensure_unfrozen():
 assert not (T6/'PREDICTION_FREEZE.json').exists(),'Predictions frozen: new run requires independent task directory'
