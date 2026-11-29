"""Low-priority per-group processes, at most two CPU jobs by default."""
from context003 import *
import argparse,concurrent.futures,subprocess,time

def main():
 pa=argparse.ArgumentParser();pa.add_argument('--workers',type=int,default=2);pa.add_argument('--review',action='store_true');args=pa.parse_args()
 freeze=read(T/'evidence/FREEZE.json');assert freeze['scientific_key']==scientific_key(),'FREEZE_REQUIRED'
 groups=sorted({x['group']for x in configuration_rows()});started=time.time()
 def work(g):
  log=T/'runtime'/(( 'review_'if args.review else'fit_')+g+'.log')
  cmd=['bash','run_python.sh','code/review003.py','--group',g,'--render','--no-gallery']if args.review else['bash','run_python.sh','code/run003.py','--groups',g]
  with log.open('w')as f:code=subprocess.run(cmd,cwd=T,stdout=f,stderr=subprocess.STDOUT).returncode
  return dict(group=g,returncode=code,log=str(log))
 with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers)as pool:
  rows=[]
  for row in pool.map(work,groups):rows.append(row);print('GROUP',row['group'],row['returncode'],flush=True)
 save(T/'evidence'/('REVIEW_BATCH.json'if args.review else'FULL_BATCH.json'),dict(groups=len(groups),rows=rows,seconds=time.time()-started,scientific_key=scientific_key()))
 if any(r['returncode']for r in rows):raise SystemExit(1)
 if args.review:subprocess.run(['bash','run_python.sh','code/review003.py','--gallery-only'],cwd=T,check=True)
if __name__=='__main__':main()
