"""Seal complete main/ablation predictions before any original GT access."""
from bootstrap008 import *
import datetime,subprocess

def freeze():
 target=T8/'PREDICTION_FREEZE.json';assert not target.exists(),'Already frozen'
 selection=read(T8/'evidence/OBSERVATION_SCREEN.json')['selection'];expected=[]
 for item in items():
  expected.append((item,''))
  if item['group']==selection['group']and item['configuration']==selection['configuration']:
   expected.extend((item,'__'+mode)for mode in ['NO_CONSENSUS','NO_LOCAL_SEARCH','NO_ANCHORS'])
 paths=set();results=[];k=key008()
 for item,suffix in expected:
  folder=T8/'runs/results'/item['group']/(item['configuration']+suffix)
  r=read(folder/'RESULT.json');complete=read(folder/'COMPLETE.json');assert r['code_key']==k==complete['key'],'Mixed scientific implementation'
  asset(complete['final']['path'],complete['final']['sha256']);assert r['GT_read']is False
  assert(folder/'P0.npz').exists()and(folder/'P2.npz').exists();results.append(dict(group=item['group'],configuration=folder.name,status=r['status']))
  for p in folder.rglob('*'):
   if p.is_file()and not any(x in p.parts for x in ['__pycache__','mpl']):paths.add(p.resolve())
 for n in ['CASES.json','config.json','PROTOCOL.md','evidence/PROTOCOL_FIXED.json','evidence/POOLED_PREFLIGHT.json','evidence/INPUT_AUDIT.json','evidence/OBSERVATION_SCREEN.json','evidence/KERNEL_HASHES.json']:
  paths.add((T8/n).resolve())
 names=['bootstrap008.py','run008.py','search008.py','objective008.py','gates008.py','topology008.py','dense014.py','historical.py']
 paths.update(p.resolve()for p in (T8/'code').rglob('*.py')if p.name in names)
 # Input and historical dependency identities are rechecked after all fitting.
 inputs=read(T8/'evidence/INPUT_AUDIT.json')['inputs']
 for r in inputs:asset(r['path'],r['sha256']);paths.add(Path(r['path']).resolve())
 old=read(T8/'evidence/READONLY007.json')
 for r in old['files']:asset(r['path'],r['sha256'])
 for base in [FROZEN005/'code',FROZEN006/'code',FROZEN007/'code',T8.parents[1]/'src/ring_first_3d/mainline/lineage/experiments/TASK-E4-STRUCTURED-BODY-UPDATE-002/code',T8.parents[1]/'src/ring_first_3d/mainline/lineage/experiments/TASK-E4-G01-G03-GROWTH-RECOVERY-001/code']:
  paths.update(p.resolve()for p in base.glob('*.py'))
 files=[asset(p)for p in sorted(paths)]
 save(target,dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),GT_accessed=False,GT_training=False,code_key=k,commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=T8.parents[1],text=True).strip(),physical_groups_N=len(read(T8/'CASES.json')['cases']),main_configurations_N=len(items()),same_P0_ablations_N=3,expected=results,files=files,readonly007_verified_N=len(old['files']),unit='mm'))
 print('FROZEN008',sha(target),len(files),flush=True)
if __name__=='__main__':freeze()
