"""CPU-only, two independent workers; fixed11main+3sameP0ablation budget."""
from pathlib import Path
import json,subprocess,concurrent.futures
T=Path(__file__).resolve().parents[1]
a=json.load(open(T/'CASES.json'));items=[i for c in a['cases']for i in c['configurations']]
selection=json.load(open(T/'evidence/OBSERVATION_SCREEN.json'))['selection']
i=next(k for k,x in enumerate(items)if x['group']==selection['group']and x['configuration']==selection['configuration'])
jobs=[(k,'MAIN')for k in range(len(items))]+[(i,m)for m in ['NO_CONSENSUS','NO_LOCAL_SEARCH','NO_ANCHORS']]
(T/'runs/logs').mkdir(parents=True,exist_ok=True)
def run(job):
 k,m=job;log=T/'runs/logs'/f'{k:02d}_{m}.txt';cmd=['bash',str(T/'code/python008.sh'),str(T/'code/run008.py'),'--index',str(k),'--mode',m]
 with log.open('w')as f:r=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
 print('JOB008',k,m,r.returncode,flush=True);return dict(index=k,mode=m,command=cmd,returncode=r.returncode,log=str(log))
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as pool:results=list(pool.map(run,jobs))
(T/'runs/BATCH.json').write_text(json.dumps(results,indent=2)+'\n')
raise SystemExit(any(r['returncode']for r in results))
