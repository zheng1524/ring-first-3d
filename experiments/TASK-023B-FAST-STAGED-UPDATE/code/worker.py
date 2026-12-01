"""Durable sequential batch; subprocess isolation enforces prediction/evaluation boundaries."""
from catalog import *
import os,sys,time,subprocess,fcntl,traceback

def atomic(path,obj):
 tmp=path.with_suffix('.tmp');save(tmp,obj);os.replace(tmp,path)
def main():
 runtime=TASK/'runtime';runtime.mkdir(exist_ok=True);lock=(runtime/'worker.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 for c in read(TASK/'CASES.json'):
  if c['phase']=='existing':assert (TASK/'evaluation/run'/c['id']/'VERIFIED.json').exists() and (TASK/'paired'/c['id']/'RESULT.json').exists(),'EXISTING_SIX_NOT_FINISHED'
 cases=[c for c in read(TASK/'CASES.json') if c['phase']=='new10'];path=runtime/'PROGRESS.json';prior=read(path) if path.exists() else {};state=dict(pid=os.getpid(),started_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),status='RUNNING',total_groups=10,completed=prior.get('completed',[]),results=prior.get('results',{}),scope='Ten additional groups only; no repeated single videos from JOINT',python=sys.executable)
 atomic(runtime/'PID.json',dict(pid=os.getpid(),start=state['started_utc']));atomic(path,state)
 for c in cases:
  name=c['id']
  if name in state['completed']:continue
  state.update(current_case=name,current_stage='PENDING');atomic(path,state);failed=False
  for stage in ['new_head','downstream','holdout','evaluate']:
   logpath=runtime/(name+'_'+stage+'.log');start=time.time();state.update(current_stage=stage,stage_started_epoch=start,heartbeat_epoch=start,log=str(logpath));atomic(path,state)
   with logpath.open('a') as log:
    cmd=[sys.executable,str(TASK/'code'/(stage+'.py')),name];log.write('\nRUN '+repr(cmd)+'\n');log.flush();child=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT,cwd=ROOT);state['child_pid']=child.pid
    while child.poll() is None:state['heartbeat_epoch']=time.time();atomic(path,state);time.sleep(5)
   code=child.returncode;state['results'].setdefault(name,{})[stage]=dict(exit_code=code,seconds=time.time()-start,log=str(logpath));atomic(path,state)
   if code:
    failed=True;state['results'][name]['status']='FAILED_RETAINED';state['results'][name]['reason']='See exact stage log; no failed case is counted as scientifically complete';break
  if not failed:state['completed'].append(name);state['results'][name]['status']='COMPLETE'
  atomic(path,state)
  subprocess.run([sys.executable,str(TASK/'code/deliver.py')],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 state.update(status='FINISHED_WITH_FAILURES' if len(state['completed'])<10 else 'COMPLETE',current_case=None,current_stage=None,finished_epoch=time.time());atomic(path,state)
if __name__=='__main__':main()
