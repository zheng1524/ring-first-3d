"""Freeze complete predictions before any current-run Blender scoring."""
from bootstrap006 import *
from freeze005 import table
import run005 as old
import datetime

def verify():
 f=read(T6/'PREDICTION_FREEZE.json')
 for x in f['files']:asset(x['path'],x['sha256'])
 assert f['GT_accessed']is False
 return f

def main():
 ensure_unfrozen();expected=[T6/'runs/results'/i['group']/i['configuration']for i,_ in old.choices(read(T6/'evidence/SCREEN.json'))]
 expected += [T6/'runs/results'/g/'JOINT_NO_A1_CONTROL'for g in ['GP_IIa_4.5mm_closed_R10_single_refY','GP_Ip_10.3mm_closed_R5_single_refY']]
 files=[];records=[];rows=[];stages=[]
 for out in expected:
  c=read(out/'COMPLETE.json');assert c['key']==key006()
  for x in c['files']:asset(x['path'],x['sha256'])
  files+=c['files']+[asset(out/'COMPLETE.json')]+[asset(p)for p in sorted(out.glob('REFINE*'))if p.is_file()];r=read(out/'RESULT.json');records.append(r)
  for domain in ['EVALUATION','RAW_EVALUATION']:
   ev=read(out/(domain+'.json'))
   for state in ['P0','P1','P2']:rows.append(dict(group=r['group'],configuration=out.name,state=state,domain=domain,**ev[state]['summary']))
  for s in read(out/'STAGES.json'):stages.append(dict(group=r['group'],configuration=out.name,stage=s['stage'],accepted=s['accepted'],steps=s['steps'],move_mm=s['body_max_move_mm'],reasons=';'.join(sorted({x for t in s['trials']for x in t['reasons']}))))
  if(out/'REFINE.json').exists():
   rr=read(out/'REFINE.json');stages.append(dict(group=r['group'],configuration=out.name,stage='PINNED_OLD_BODY_RETRY',accepted=rr['accepted'],steps=rr['steps'],move_mm=None,reasons=';'.join(sorted({x for t in rr['trials']for x in t['reasons']}))))
   if rr['accepted']:
    re=read(out/'REFINE_EVALUATION.json')
    for label,values in re.items():rows.append(dict(group=r['group'],configuration=out.name,state='REFINED',domain=label,**values['summary']))
  growth=read(out/'GROWTH.json')
  for a in growth['attempts']:stages.append(dict(group=r['group'],configuration=out.name,stage='NEW_STALK_'+str(a['index']),accepted=a['accepted'],steps=a['steps'],move_mm=None,reasons=';'.join(sorted({x for t in a['trials']for x in t['reasons']}))))
 science=list((T6/'code').glob('*.py'))+[T6/'code/python006.sh',T6/'config.json',T6/'CASES.json',T6/'PLAN.md',T6/'evidence/SCREEN.json',T6/'evidence/KERNEL_HASHES.json']
 science+=list((FROZEN005/'code').glob('*.py'))
 files += [asset(p)for p in science]
 files += [asset(p)for p in sorted((T6/'evidence/diagnostics006/ALL').glob('*'))if p.is_file()]
 files += [asset(p)for out in expected for p in sorted(out.glob('HERO_MAPPED_*.npz'))]
 files.append(asset(T6/'evidence/READONLY005_HASHES.json'))
 for a in read(T6/'evidence/READONLY005_HASHES.json'):asset(a['path'],a['sha256'])
 finals=[]
 for out in expected:
  refine=read(out/'REFINE.json')if(out/'REFINE.json').exists()else{}
  final=out/('REFINE_ACCEPTED.npz'if refine.get('accepted')else'P2.npz')
  finals.append(dict(group=out.parent.name,configuration=out.name,final=asset(final),parent_P0=asset(out/'P0.npz'),parent_P2=asset(out/'P2.npz'),refinement_accepted=refine.get('accepted',False),refinement_steps=refine.get('steps',0),old_Body_fixed_in_refinement=refine.get('accepted',False),units='mm',mesh_contract='V,F,F_solid authoritative; inherited p/original_* metadata are 003 mother provenance only; added topology IDs in GROWTH_MAPPING'))
 save(T6/'FINAL_INPUTS.json',finals);files.append(asset(T6/'FINAL_INPUTS.json'))
 table(T6/'evidence/OBSERVATIONS.csv',rows);table(T6/'evidence/STAGES.csv',stages)
 save(T6/'PREDICTION_FREEZE.json',dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),base_commit='40f1f5511dfab897533b1fd71134032793c04f32',code_key=key006(),GT_accessed=False,physical_entities=6,main_configurations=9,controls=2,records=records,files=files))
 print('FROZEN',len(files),sha(T6/'PREDICTION_FREEZE.json'),flush=True)
if __name__=='__main__':main()
