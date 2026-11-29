"""Freeze predictions before GT access and write compact, fixed-denominator tables."""
from context005 import *
from run005 import choices
import csv,datetime

def table(path,rows):
 if not rows:return
 keys=list(dict.fromkeys(k for r in rows for k in r));path.parent.mkdir(parents=True,exist_ok=True)
 with path.open('w')as h:
  w=csv.DictWriter(h,fieldnames=keys);w.writeheader();w.writerows(rows)

def main():
 final=T5/'PREDICTION_FREEZE.json'
 assert not final.exists(),'PREDICTIONS_ALREADY_FROZEN'
 selected=choices(read(T5/'evidence/SCREEN.json'));expected=[T5/'runs/results'/i['group']/i['configuration']for i,b in selected];expected.append(T5/'runs/results/GP_IIa_9.5mm_closed_R10_single_refY/JOINT_2D_CONTROL')
 records=[];observations=[];videos=[];all_files=[]
 for folder in expected:
  receipt=read(folder/'COMPLETE.json');assert receipt['key']==key(),'WRONG_CODE_VERSION: '+str(folder)
  for row in receipt['files']:asset(row['path'],row['sha256'])
  result=read(folder/'RESULT.json');ev=read(folder/'EVALUATION.json');records.append(result)
  for state in ['P0','P1','P2']:
   a=dict(group=result['group'],configuration=folder.name,state=state,status=result['status'],HERO=result['hero_enabled'],**ev[state]['summary']);observations.append(a)
  if not result['control']:
   for video in result['videos']:videos.append(dict(group=result['group'],video=video,configuration=result['configuration'],coordinate_frame=result['coordinate_frame'],status=result['status'],optimizer_steps=result['optimizer_steps'],source_N=result['source_N'],displacement_max_mm=result['displacement']['max_mm']))
  all_files.extend(receipt['files']);all_files.append(asset(folder/'COMPLETE.json'))
 science=[T5/'code'/n for n in ['context005.py','model005.py','objective005.py','source005.py','guards005.py','run005.py','python005.sh','gt_shape005.py','freeze005.py']]+[T5/'config.json',T5/'CASES.json',T5/'evidence/KERNEL_HASHES.json',T5/'evidence/SCREEN.json']
 all_files.extend(asset(p)for p in science)
 table(T5/'evidence/OBSERVATIONS.csv',observations);table(T5/'evidence/VIDEO_STATUS.csv',videos)
 save(final,dict(schema='005_predictions_frozen_before_GT_v1',UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),code_key=key(),base_commit=read(T5/'CASES.json')['base_commit'],code_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=T5).decode().strip(),GT_accessed=False,physical_entities=6,video_N=len(videos),configuration_N=len(records)-1,control_N=1,records=records,files=all_files))
 print('FROZEN',len(records),'configs',len(all_files),'files',sha(final),flush=True)
if __name__=='__main__':main()
