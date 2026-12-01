"""One paired FIT/HOLDOUT pass after per-case prediction freeze."""
from downstream import *
def main(case):
 name=case['id'];run=TASK/'work'/name/'run';f=run/name;check_freeze(run,'PREDICTION_FREEZE.json');dest=TASK/'paired'/name;dest.mkdir(parents=True,exist_ok=True)
 if (dest/'RESULT.json').exists():return
 cfg=read(run/'CONFIG.json');frames=read(f/'FRAMES.json');out={}
 for role in ['FIT','HOLDOUT']:
  folder=dest/role;folder.mkdir(exist_ok=True);selected=[dict(x,role='FIT') for x in frames if x['role']==role];save(folder/'FRAMES.json',selected);shutil.copy2(f/'CAD_INDEX.json',folder/'CAD_INDEX.json')
  for filename in read(f/'CAD_INDEX.json').values():
   if not (folder/filename).exists():(folder/filename).symlink_to(f/filename)
  if not selected:out[role]=dict(status='NOT_EVALUABLE_NO_FRAMES');continue
  views=load_fit(folder,cfg)['views'];out[role]=dict(frames_N=len(views),head=projection_metrics(dict(np.load(f/'HEAD.npz')),views),final=projection_metrics(dict(np.load(f/'prediction/FINAL.npz')),views));print(name,role,len(views),flush=True)
 save(dest/'RESULT.json',dict(prediction_freeze_sha256=sha(run/'PREDICTION_FREEZE.json'),paired=out,GT_used=False,prediction_changed=False))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('case');a=p.parse_args();main(next(c for c in read(TASK/'CASES.json') if c['id']==a.case))
