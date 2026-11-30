"""007 task boundary; frozen003 observations, imported unchanged scientific kernels."""
from pathlib import Path
import sys,hashlib,json
T7=Path(__file__).resolve().parents[1]
FROZEN005=T7.parent/'TASK-V6-R1-HERO-BODY-ALTERNATING-PILOT-005'
FROZEN006=T7.parent/'TASK-V6-R1-HERO-BODY-ALTERNATING-006'
sys.path.insert(0,str(FROZEN005/'code'))
import context005 as c5
c5.T5=T7
from context005 import *
T5=T7
CFG=read(T7/'config.json')
sys.path.append(str(FROZEN006/'code'))
def ensure_unfrozen():
 assert not (T7/'PREDICTION_FREEZE.json').exists(),'Predictions frozen; use new replay directory'
def key007():
 names=['bootstrap007.py','anchors007.py','objective007.py','sweep007.py','run007.py','gates007.py']
 return c3.digest(dict(code={n:sha(T7/'code'/n)for n in names if(T7/'code'/n).exists()},config=read(T7/'config.json'),cases=sha(T7/'CASES.json'),kernels=sha(T7/'evidence/KERNEL_HASHES.json')))
