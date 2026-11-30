"""Verified003/P0 -> staged contour/raw-anchor fit -> conditional connected growth."""
from bootstrap008 import *
from objective008 import Domain
from objective005 import Domain as RawDomain
from anchors007 import select_anchors
from search008 import optimize
from run005 import geometry,compact_all,image_ring,image_severe
from gates008 import DenseGuard,geometry_gate
from gates007 import ring_image_gate
import argparse,time,traceback,hashlib

def state(out,name,body,b):np.savez_compressed(out/(name+'.npz'),**dict(body,b=b))
def vh(V):return hashlib.sha256(np.asarray(V).tobytes()).hexdigest()
def geometry_summary(g):
 def small(x):
  if isinstance(x,dict):return {k:small(v)for k,v in x.items()if not k.startswith('face_')and k not in ['probe_penetration_mm','self_pair_keys','self_intersection_pairs']}
  return x
 return small(compact_all(g))

class Acceptance:
 def __init__(self,data,domain,initial,body=None,root=None):
  self.d=data;self.dm=domain;self.initial=initial;self.body=body or initial;self.root=root
  self.e0=domain.evaluate(initial['V']);self.n0=domain.evaluate(initial['V'],native=True)
  self.ev=self.e0 if body is None else domain.evaluate(body['V'])
  self.nv=self.n0 if body is None else domain.evaluate(body['V'],native=True)
  self.g0=geometry(dict(data,body=initial),initial['V'],initial['V']);self.g=self.g0 if body is None else geometry(dict(data,body=body),body['V'],initial['V'])
  self.im0=image_ring(initial['V'],initial['F_solid'],data['frames'],data['video_cads']);self.im=self.im0 if body is None else image_ring(body['V'],body['F_solid'],data['frames'],data['video_cads'])
  self.dense=DenseGuard(data,initial,CFG['008']['CAD_epsilon_mm']);self.cache={}
  if body is not None:self.dense.accept(body,self.dense.measure(body))
  domain.contact_constraints=lambda V:self.dense.contacts(V,CFG['008']['trust_mm'])
  domain.on_accept=self.commit
 def check(self,V,before,context):
  tb=dict(self.dm.body,V=V);ev=context.get('evaluation')or self.dm.evaluate(V)
  _,why=self.dm.accept(ev,self.ev,self.e0);checks=dict(low=ev['summary'],native='NOT_RUN_REJECTED_LOW',physical='NOT_RUN_REJECTED_LOW')
  # All old vertex identities are preserved by topology adapter; new vertices
  # have their own explicit geometric bound, never a scale/pose fit.
  n=len(self.initial['V'])
  if len(V)>=n and np.linalg.norm(V[:n]-self.initial['V'],axis=1).max()>CFG['008']['total_trust_mm']+1e-9:why.append('TOTAL_TRUST_MM')
  if why:return dict(reasons=why,checks=checks)
  g=geometry(dict(self.d,body=tb),V,self.initial['V'])
  removed=None
  if not np.array_equal(tb['F'],self.body['F']):
   kept={tuple(f)for f in tb['F']};removed=[i for i,f in enumerate(self.body['F'])if tuple(f)not in kept]
  _,gw=geometry_gate(g,self.g,self.g0,tb,self.body,removed,initialbody=self.initial);why+=gw
  checks['physical']=geometry_summary(g)
  if why:return dict(reasons=why,checks=checks)
  dense,raw=self.dense.inspect(tb);checks['independent014']=dense;why+=dense['reasons']
  if why:return dict(reasons=why,checks=checks)
  nv=self.dm.evaluate(V,native=True);_,nw=self.dm.accept(nv,self.nv,self.n0);why+=nw;checks['native']=nv
  im=image_ring(V,tb['F_solid'],self.d['frames'],self.d['video_cads']);why+=ring_image_gate(im,self.im);checks['ring_images']=im
  if not why:self.cache={vh(V):dict(body=tb,ev=ev,nv=nv,g=g,im=im,dense=raw)}
  return dict(reasons=sorted(set(why)),checks=checks)
 def commit(self,V,context):
  r=self.cache.pop(vh(V));self.body=r['body'];self.ev=r['ev'];self.nv=r['nv'];self.g=r['g'];self.im=r['im'];self.dense.accept(self.body,r['dense'])
  print('ACCEPT008',context['stage'],context['iteration'],'objective',self.ev['objective'],flush=True)

def one(item,mode='MAIN'):
 ensure_unfrozen();assert CFG['008']['state']=='FIXED_BEFORE_SCIENTIFIC_RUN'
 suffix=''if mode=='MAIN'else'__'+mode
 out=RUN_ROOT/item['group']/(item['configuration']+suffix)
 if(out/'COMPLETE.json').exists():
  complete=read(out/'COMPLETE.json');assert complete['key']==key008(),'STALE_COMPLETE: new immutable replay directory required'
  asset(complete['final']['path'],complete['final']['sha256']);print('CACHED',out,flush=True);return
 out.mkdir(parents=True,exist_ok=True);start=time.monotonic();d=load(item);initial=dict(d['body']);b=d['bias'].copy();runkey=key008()
 state(out,'P0',initial,b)
 raw=RawDomain(d);anchors=select_anchors(raw);save(out/'ANCHORS.json',anchors)
 objective_cfg=dict(CFG['objective008']);search_cfg=dict(CFG['search008'])
 if mode=='NO_ANCHORS':objective_cfg['anchor_weight']=0.
 dm=Domain(d,anchors,objective_cfg);acc=Acceptance(d,dm,initial)
 screen={k:bool(g['material_ring']['severe_numeric']or image_severe(g,[r for r in acc.im0 if r['case']==k]))for k,g in acc.g0['per_video'].items()}
 save(out/'SCREEN.json',dict(per_video=screen,severe=any(screen.values())))
 save(out/'INPUTS.json',dict(item=item,record003=d['record'],sources=[s['meta']for s in d['sources']],frames=[{k:f[k]for k in ['case','id','index','role','C','K','RGB','Mask']}for f in d['frames']],GT_read=False,b003_immutable=b))
 save(out/'GEOMETRY_P0.json',compact_all(acc.g0));evals=dict(P0=acc.e0,P0_NATIVE=acc.n0);body=initial;history=[];trials=[];growth=dict(status='REJECTED_VIDEO'if any(screen.values())else'PENDING')
 if not any(screen.values()):
  body,history,trials=optimize(initial,dm,acc.check,search_cfg,out/'body',ablation=mode.lower())
 state(out,'P1',body,b);evals.update(P1=acc.ev,P1_NATIVE=acc.nv)
 save(out/'GEOMETRY_P1.json',compact_all(acc.g));save(out/'STAGES.json',history)
 if not any(screen.values()) and mode=='MAIN':
  from topology008 import grow
  parent=body;parent_ev=acc.ev;parent_native=acc.nv
  def topology_opt(tb,folder):
   td=Domain(dict(d,body=tb),anchors,objective_cfg)
   # Topology objective baseline is the generated candidate; P0 quality floors
   # and all physical ceilings remain the actual original/accepted Body.
   local=Acceptance.__new__(Acceptance);local.__dict__=dict(acc.__dict__);local.dm=td;local.body=parent;local.cache={}
   local.ev=td.evaluate(tb['V']);local.nv=td.evaluate(tb['V'],native=True)
   local.dense=DenseGuard(d,initial,CFG['008']['CAD_epsilon_mm']);local.dense.accept(parent,local.dense.measure(parent))
   td.contact_constraints=lambda V:local.dense.contacts(V,CFG['008']['trust_mm']);td.on_accept=local.commit
   cfg=dict(search_cfg,steps_per_stage=CFG['008']['post_boolean_steps_per_stage'])
   result,hh,tt=optimize(tb,td,local.check,cfg,folder/'reoptimize')
   # Mandatory final acceptance compares against parent, not the generated seed.
   ev=td.evaluate(result['V']);nv=td.evaluate(result['V'],native=True)
   _,why=td.accept(ev,parent_ev,acc.e0);_,nw=td.accept(nv,parent_native,acc.n0);why+=nw
   local.ev=parent_ev;local.nv=parent_native;local.body=parent;local.g=acc.g;local.im=acc.im
   local.dense.accept(parent,local.dense.measure(parent))
   chk=local.check(result['V'],parent['V'],dict(evaluation=ev));why+=chk['reasons']
   save(folder/'POST_OPTIMIZATION.json',dict(history=hh,reasons=sorted(set(why)),low=ev,native=nv,checks=chk['checks']))
   return dict(body=result,history=hh,reasons=sorted(set(why)),metrics=dict(objective=ev['objective'],low=ev,native=nv),attempted_steps=len(hh),stages_N=len({x['stage']for x in hh}))
  context=dict(same_topology_completed=True,severe_initial_CAD=False,history=history,attempted_steps=len(history),accepted_relative_improvement=(acc.e0['objective']-acc.ev['objective'])/max(acc.e0['objective'],1e-12),minimum_sufficient_improvement=CFG['008']['topology_minimum_sufficient_improvement'])
  body,growth=grow(d,body,anchors,dm,dict(CFG,topology_context=context),out/'growth',topology_opt)
  if not np.array_equal(body['F'],parent['F'])or not np.array_equal(body['V'],parent['V']):
   dm=Domain(dict(d,body=body),anchors,objective_cfg);evals['P2']=dm.evaluate(body['V']);evals['P2_NATIVE']=dm.evaluate(body['V'],native=True)
 else:growth=dict(status='REJECTED_VIDEO'if any(screen.values())else'ABLATION_BODY_ONLY_SAME_P0')
 evals.setdefault('P2',acc.ev);evals.setdefault('P2_NATIVE',acc.nv)
 state(out,'P2',body,b);save(out/'GROWTH.json',growth);save(out/'EVALUATION.json',evals)
 finalg=geometry(dict(d,body=body),body['V'],initial['V']);save(out/'GEOMETRY_P2.json',compact_all(finalg))
 finalim=image_ring(body['V'],body['F_solid'],d['frames'],d['video_cads']);save(out/'RING_IMAGES.json',dict(P0=acc.im0,final=finalim))
 displacement=np.linalg.norm(body['V'][:len(initial['V'])]-initial['V'],axis=1);changed=bool(displacement.max()>1e-7);added=len(body['F'])-len(initial['F'])
 result=dict(group=item['group'],configuration=out.name,input=item,status='REJECT_VIDEO_SEVERE_RING_CAD'if any(screen.values())else'ACCEPTED_CONNECTED_GEOMETRY'if added>0 else'ACCEPTED_BODY_UPDATE'if changed else'NO_ACCEPTED_UPDATE',mode=mode,source_N=len(b),anchor_N=len(anchors['selected']),optimizer_steps=len(history),accepted_steps=sum(h['accepted']for h in history),candidate_N=len(trials),displacement=dict(max_mm=float(displacement.max()),mean_mm=float(displacement.mean())),added_vertex_N=len(body['V'])-len(initial['V']),added_material_face_N=added,videos=item['videos'],coordinate_frame=item['coordinate_frame'],video_transforms=item['video_transforms'],code_key=runkey,seconds=time.monotonic()-start,GT_read=False,units='mm',HERO_moved=False,b003_changed=False)
 save(out/'BODY_FROZEN.json',dict(mesh=asset(out/'P2.npz'),GT_read=False));save(out/'RESULT.json',result);save(out/'COMPLETE.json',dict(key=runkey,final=asset(out/'P2.npz')));print('DONE008',item['group'],out.name,result['status'],flush=True)

def main():
 p=argparse.ArgumentParser();p.add_argument('--index',type=int);p.add_argument('--mode',default='MAIN',choices=['MAIN','NO_CONSENSUS','NO_LOCAL_SEARCH','NO_ANCHORS']);a=p.parse_args()
 for i,item in enumerate(items()):
  if a.index is not None and i!=a.index:continue
  try:one(item,a.mode)
  except Exception as exc:
   out=RUN_ROOT/item['group']/(item['configuration']+(''if a.mode=='MAIN'else'__'+a.mode));save(out/'FAILURE.json',dict(error=repr(exc),traceback=traceback.format_exc()));raise
if __name__=='__main__':main()
