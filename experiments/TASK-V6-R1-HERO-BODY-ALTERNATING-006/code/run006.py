"""Small B1 -> actual Body-guided A1 -> B2 -> added connected stalk route."""
from bootstrap006 import *
import objective005 as obj
from objective005 import Domain,robust
import run005 as old
from guards005 import accept_geometry
from alignment006 import propose,aligned_data
import argparse,time,traceback,copy

class Domain006(Domain):
 def __init__(self,data,reference=None):
  super().__init__(data)
  if reference is None:
   # Fixed conservative complete-domain penalty covers all planned displacements.
   self.miss=[]
   for i,s in enumerate(self.sources):
    z=(self.V0-s['C'][:3,3])@s['C'][:3,2]
    worst=np.maximum(abs(z.min()+self.b0[i]-s['D']),abs(z.max()+self.b0[i]-s['D']))+1.2
    self.miss.append(robust(worst/CFG['hero_sigma_mm'])+1)
  else:self.miss=[x.copy()for x in reference.miss]

def state(out,name,data,V,b):
 np.savez_compressed(out/(name+'.npz'),**dict(data['body'],V=V,b=b))

def npfields(out,fields):np.savez_compressed(out/'A1_FIELDS.npz',**{'delta_'+str(i):x for i,x in enumerate(fields)})

def fullgeom(data,V,reference=None):return old.geometry(data,V,reference)

def gates(data,V,dm,ev,current_ev,g,oldg,initialg,oldV):
 _,why=dm.gate(ev,current_ev);_,more=old.gate_all(g,oldg,initialg);why+=more
 before=old.image_ring(oldV,dm.F,dm.frames,data['video_cads']);after=old.image_ring(V,dm.F,dm.frames,data['video_cads'])
 for case in data['video_cads']:
  a=sum(x['front_conflict_N']for x in before if x['role']=='FIT'and x['case']==case);b=sum(x['front_conflict_N']for x in after if x['role']=='FIT'and x['case']==case)
  if b>a:why.append(case+':RING_IMAGE_OCCLUSION')
 return why

def run(item,rejected=False,control=False):
 ensure_unfrozen();startkey=key006();d=load(item);dm=Domain006(d);rawdm=dm;V=dm.V0.copy();b=dm.b0.copy();out=T6/'runs/results'/item['group']/(item['configuration']+('_NO_A1_CONTROL'if control else''));out.mkdir(parents=True,exist_ok=True)
 if (out/'COMPLETE.json').exists():
  receipt=read(out/'COMPLETE.json');assert receipt['key']==startkey,'EXISTING_RUN_DIFFERENT_CODE'
  for a in receipt['files']:asset(a['path'],a['sha256'])
  print('COMPLETE_REUSED',out,flush=True);return
 start=time.monotonic();g0=fullgeom(d,V,V);gg=g0;ev=dm.evaluate(V,b);rawcur=ev;evals={'P0':ev};raw_evals={'P0':ev};logs=[];totalsteps=0;fields=[np.zeros(len(s['D']))for s in dm.sources];params=[{'status':'INSUFFICIENT'}for s in dm.sources]
 save(out/'INPUTS.json',dict(record003=d['record'],base_commit='40f1f5511dfab897533b1fd71134032793c04f32',item=item,sources=[s['meta']for s in dm.sources],frames=[{k:f[k]for k in ['case','id','index','role','C','K','RGB','Mask']}for f in dm.frames]));state(out,'P0',d,V,b)
 save(out/'GEOMETRY_P0.json',old.compact_all(g0))
 def block(stage,domain):
  nonlocal V,gg,ev,totalsteps,rawcur
  baseV=V.copy();proposal,pars,steps,corr=domain.optimize(V,b);totalsteps+=len(steps);np.savez_compressed(out/(stage+'_GRAPH.npz'),**pars);save(out/(stage+'_STEPS.json'),steps);np.savez_compressed(out/(stage+'_CORRESPONDENCES.npz'),**{f'{i}_{k}':v for i,a in enumerate(corr)for k,v in a.items()});trials=[];accepted=False;before=domain.evaluate(V,b)
  for k,alpha in enumerate(CFG['candidate_alphas']):
   q=baseV+alpha*(proposal-baseV);e=domain.evaluate(q,b);raw=rawdm.evaluate(q,b);g=fullgeom(d,q,dm.V0);why=gates(d,q,domain,e,before,g,gg,g0,baseV)
   if np.linalg.norm(q-dm.V0,axis=1).max()>CFG['displacement_bound_mm']:why.append('DISPLACEMENT_BOUND')
   if np.linalg.norm(q-baseV,axis=1).max()<1e-7:why.append('NO_BODY_MOVEMENT')
   if stage=='B2'and raw['summary']['objective']>rawcur['summary']['objective']+1e-9:why.append('RAW_COMPLETE_OBJECTIVE')
   state(out,f'{stage}_CANDIDATE_{k}',d,q,b)
   trials.append(dict(alpha=alpha,accepted=not why,reasons=why,aligned=e['summary'],raw=raw['summary'],geometry=old.compact_all(g)))
   if not why:V=q;ev=e;rawcur=raw;gg=g;accepted=True;break
  logs.append(dict(stage=stage,steps=len(steps),accepted=accepted,trials=trials,body_max_move_mm=float(np.linalg.norm(V-baseV,axis=1).max())));state(out,stage+'_ACCEPTED',d,V,b)
  print('BLOCK',item['group'],out.name,stage,accepted,'raw',rawcur['summary']['objective'],flush=True)
  return accepted
 if not rejected:
  block('B1',dm)
  b1hash=hashlib.sha256(np.ascontiguousarray(V).tobytes()).hexdigest()
  if len(b)and not control:
   proposed_fields,proposed_params,info=propose(dm,V,b);assert info['Body_input_sha256']==b1hash
   Adata=aligned_data(d,proposed_fields);adm=Domain006(Adata,reference=rawdm);totalsteps+=info['steps'];rawbefore=rawcur
   moved=block('B2',adm)
   info.update(accepted=moved,accepted_only_with_following_Body_move=True,Body_B1_sha256=b1hash,raw_before_B2=rawbefore['summary'],raw_after_B2=rawcur['summary'])
   np.savez_compressed(out/'A1_PROPOSED_FIELDS.npz',**{'delta_'+str(i):x for i,x in enumerate(proposed_fields)})
   save(out/'A1_PROPOSED_PARAMETERS.json',proposed_params)
   if moved:fields=proposed_fields;params=proposed_params;dm_aligned=adm
   else:dm_aligned=dm;ev=rawcur
   save(out/'A1.json',info)
  else:
   block('B2',dm);dm_aligned=dm;save(out/'A1.json',dict(status='CONTROL_OR_NO_HERO',accepted=False,uses_Body_target=False))
 else:dm_aligned=dm;save(out/'A1.json',dict(status='REJECT_VIDEO_SEVERE_RING_CAD',accepted=False))
 npfields(out,fields);save(out/'A1_PARAMETERS.json',params)
 state(out,'P1',d,V,b);evals['P1']=ev;raw_evals['P1']=rawcur;save(out/'GEOMETRY_P1.json',old.compact_all(gg));growthinfo=dict(status='NOT_PEDUNCULATED_OR_CONTROL',attempts=[])
 if not rejected and not control and ('GP_Ip_10.3' in item['group']or 'GP_Ip_12.0'in item['group']):
  V,d,dm_aligned,ev,rawcur,gg,growthinfo,gsteps=grow(out,d,V,b,dm_aligned,rawdm,ev,rawcur,gg,g0,fields)
  totalsteps+=gsteps
 state(out,'P2',d,V,b);evals['P2']=ev;raw_evals['P2']=rawcur
 save(out/'GROWTH.json',growthinfo);save(out/'EVALUATION.json',evals);save(out/'RAW_EVALUATION.json',raw_evals);save(out/'GEOMETRY_P2.json',old.compact_all(gg));save(out/'STAGES.json',logs)
 p0=np.load(out/'P0.npz');N=len(p0['V']);disp=np.linalg.norm(V[:N]-p0['V'],axis=1);added=len(V)-N
 result=dict(group=item['group'],configuration=out.name,upstream003=item['result'],input=item,videos=item['videos'],coordinate_frame=item['coordinate_frame'],video_transforms=item['video_transforms'],status='REJECT_VIDEO_SEVERE_RING_CAD'if rejected else'ACCEPTED_STRUCTURE_UPDATE'if added else'ACCEPTED_BODY_UPDATE'if disp.max()>1e-7 else'NO_ACCEPTED_UPDATE',optimizer_steps=totalsteps,code_key=startkey,units='mm',control=control,GT_read=False,displacement=dict(max_mm=float(disp.max()),mean_mm=float(disp.mean()),original_vertex_N=N,added_vertex_N=added),HERO=dict(changed_source_N=sum(np.any(abs(x)>1e-8)for x in fields),axial_max_mm=max([float(abs(x).max())for x in fields]or[0.]),world_max_mm=max([float(np.linalg.norm(s['rays'][:,3:]*x[:,None],axis=1).max())for s,x in zip(rawdm.sources,fields)]or[0.])),seconds=time.monotonic()-start)
 assert startkey==key006(),'PREDICTION_CODE_CHANGED_DURING_RUN'
 save(out/'RESULT.json',result);save(out/'COMPLETE.json',dict(key=startkey,files=[asset(p)for p in sorted(out.iterdir())if p.is_file()and p.name!='COMPLETE.json']));return result

def grow(*args):
 from growth006 import run_growth
 return run_growth(*args)

def main():
 p=argparse.ArgumentParser();p.add_argument('--group');p.add_argument('--configuration');p.add_argument('--control',action='store_true');a=p.parse_args();ensure_unfrozen()
 chosen=old.choices(read(T6/'evidence/SCREEN.json'))
 for item,rejected in chosen:
  if a.group and a.group not in item['group']:continue
  if a.configuration and item['configuration']!=a.configuration:continue
  if a.control and not any(s in item['group']for s in ['GP_IIa_4.5','GP_Ip_10.3']):continue
  try:run(item,rejected,a.control)
  except Exception as ex:
   out=T6/'runs/results'/item['group']/(item['configuration']+('_NO_A1_CONTROL'if a.control else''));save(out/'FAILURE.json',dict(error=repr(ex),traceback=traceback.format_exc()));raise
if __name__=='__main__':main()
