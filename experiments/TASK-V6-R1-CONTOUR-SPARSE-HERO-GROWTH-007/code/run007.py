"""Frozen003 -> sparse raw anchors -> contour Body/Sweep -> freeze Body -> HERO."""
from bootstrap007 import *
from objective007 import SparseDomain,Domain
from anchors007 import select_anchors
from run005 import geometry,compact_all,image_ring,image_severe
from gates007 import geometry_gate,ring_image_gate
import argparse,time,traceback

def state(out,name,body,b):np.savez_compressed(out/(name+'.npz'),**dict(body,b=b))

def one(item,control=False):
 ensure_unfrozen();out=T7/'runs/results'/item['group']/(item['configuration']+('_CONTOUR_ONLY'if control else''))
 if(out/'COMPLETE.json').exists():
  r=read(out/'COMPLETE.json');assert r['key']==key007(),'STALE_COMPLETE';print('CACHED',out,flush=True);return
 assert not(out/'BODY_FROZEN.json').exists(),'Partial frozen prediction; use explicit resume/post process'
 out.mkdir(parents=True,exist_ok=True);start=time.monotonic();runkey=key007();d=load(item);initial=d['body'];V=np.array(initial['V']);b=d['bias'].copy();raw=Domain(d)
 g0=geometry(d,V,V);im0=image_ring(V,initial['F_solid'],d['frames'],d['video_cads']);screen={case:bool(g['material_ring']['severe_numeric']or image_severe(g,[r for r in im0 if r['case']==case]))for case,g in g0['per_video'].items()};rejected=any(screen.values())
 anchors=select_anchors(raw);save(out/'ANCHORS.json',anchors);dm=SparseDomain(d,anchors,control);ev=dm.evaluate(V,b);evals={'P0':ev};currentg=g0;curim=im0;body=dict(initial);stages=[];totalsteps=0
 save(out/'INPUTS.json',dict(record003=d['record'],item=item,frames=[{k:f[k]for k in ['case','id','index','role','C','K','RGB','Mask']}for f in d['frames']],sources=[s['meta']for s in d['sources']],GT_read=False))
 state(out,'P0',body,b);save(out/'GEOMETRY_P0.json',compact_all(g0));save(out/'SCREEN.json',dict(per_video=screen,severe=rejected,images=im0))
 def gates(q,trialbody,tdm,oldbody,removed=None):
  ne=tdm.evaluate(q,b);ng=geometry(dict(d,body=trialbody),q,initial['V']);ni=image_ring(q,trialbody['F_solid'],d['frames'],d['video_cads']);_,why=tdm.gate(ne,ev);_,gw=geometry_gate(ng,currentg,g0,trialbody,oldbody,removed);why+=gw+ring_image_gate(ni,curim)
  if np.linalg.norm(q[:len(initial['V'])]-initial['V'],axis=1).max()>CFG['007']['body_bound_mm']:why.append('BODY_DISPLACEMENT_BOUND')
  return ne,ng,ni,sorted(set(why))
 if not rejected:
  for block in range(CFG['recast_blocks']):
   name='B'+str(block+1);proposal,params,steps,corr=dm.optimize(V,b);totalsteps+=len(steps);np.savez_compressed(out/(name+'_GRAPH.npz'),**params);save(out/(name+'_STEPS.json'),steps);trials=[];accepted=False
   state(out,name+'_PROPOSAL',dict(body,V=proposal),b)
   for alpha in CFG['007']['candidate_alphas']:
    q=V+alpha*(proposal-V);tb=dict(body,V=q);ne,ng,ni,why=gates(q,tb,dm,body)
    if np.linalg.norm(q-V,axis=1).max()<1e-7:why.append('NO_CHANGE')
    accepted=not why;trials.append(dict(alpha=alpha,accepted=accepted,reasons=why,summary=ne['summary'],anchors=ne['anchors'],geometry=compact_all(ng)))
    if accepted:V=q;body=tb;ev=ne;currentg=ng;curim=ni;break
   stages.append(dict(stage=name,steps=len(steps),accepted=accepted,trials=trials));state(out,name,body,b);print('BODY',item['group'],out.name,name,accepted,'disp',float(np.linalg.norm(V-initial['V'],axis=1).max()),flush=True)
 state(out,'P1',body,b);evals['P1']=ev;save(out/'GEOMETRY_P1.json',compact_all(currentg));growth=dict(status='NOT_IP'if '_Ip_'not in item['group']else'REJECTED_VIDEO',proposals=[])
 if not rejected and '_Ip_'in item['group']:
  from sweep007 import propose_growth
  def factory(tb):return SparseDomain(dict(d,body=tb),anchors,control)
  proposals,growth=propose_growth(dm,V,b,anchors,out/'sweep',control=control,domain_factory=factory)
  growth['gate_trials']=[];chosen=None
  for k,p in enumerate(proposals):
   tb=p['body'];tdm=factory(tb);removed=p['mapping']['replaced_material_face_ids'];ne,ng,ni,why=gates(tb['V'],tb,tdm,body,removed)
   why+=p.get('pre_rejections',[])
   growth['gate_trials'].append(dict(candidate=k,accepted=not why,reasons=why,summary=ne['summary'],anchors=ne['anchors'],geometry=compact_all(ng)))
   if not why and(chosen is None or ne['summary']['objective']<chosen[1]['summary']['objective']):chosen=(p,ne,ng,ni,tdm,k)
  totalsteps+=growth.get('optimizer_steps',sum(p.get('steps',0)if isinstance(p.get('steps',0),int)else len(p['steps'])for p in proposals))
  if chosen:
   p,ev,currentg,curim,dm,k=chosen;body=p['body'];V=body['V'];growth.update(status='ACCEPTED_CONNECTED_BSPLINE_SWEEP',selected_candidate=k);save(out/'GROWTH_MAPPING.json',p['mapping']);save(out/'SWEEP_SELECTED.json',{key:val for key,val in p.items()if key not in ['body','mapping']})
  elif proposals:growth['status']='ALL_SWEEP_CANDIDATES_REJECTED'
 save(out/'GROWTH.json',growth);state(out,'P2',body,b);evals['P2']=ev;save(out/'EVALUATION.json',evals);save(out/'STAGES.json',stages);save(out/'GEOMETRY_P2.json',compact_all(currentg));save(out/'RING_IMAGES.json',dict(P0=im0,final=curim))
 # Raw complete-HERO remains reporting-only; never veto a Body using rejected patches.
 raw_final=Domain(dict(d,body=body));raw_final.miss=[x.copy()for x in raw.miss];save(out/'RAW_HERO_EVALUATION.json',dict(P0=raw.evaluate(initial['V'],b),final=raw_final.evaluate(V,b),scope='all original samples including conflicting sources, reporting only'))
 save(out/'BODY_FROZEN.json',dict(mesh=asset(out/'P2.npz'),GT_read=False,post_alignment_feedback=False))
 if not rejected:
  # alignment006 imports bootstrap006 lazily; redirect to 007 context without
  # executing006 bootstrap (which would change the output boundary).
  sys.modules['bootstrap006']=sys.modules['bootstrap007']
  from alignment006 import propose
  fields,params,al=propose(raw_final,V,b);save(out/'HERO_ALIGNMENT.json',dict(al,parameters=params,scope='post-frozen-Body display/interface only; no correctness evidence'));np.savez_compressed(out/'HERO_FIELDS.npz',**{str(i):x for i,x in enumerate(fields)})
 else:save(out/'HERO_ALIGNMENT.json',dict(status='SEVERE_CAD_FAILURE_NO_ALIGNMENT'))
 asset(out/'P2.npz',read(out/'BODY_FROZEN.json')['mesh']['sha256']);disp=np.linalg.norm(V[:len(initial['V'])]-initial['V'],axis=1)
 result=dict(group=item['group'],configuration=out.name,input=item,status='REJECT_VIDEO_SEVERE_RING_CAD'if rejected else'ACCEPTED_CONNECTED_SWEEP'if len(V)>len(initial['V'])else'ACCEPTED_BODY_UPDATE'if disp.max()>1e-7 else'NO_ACCEPTED_UPDATE',control=control,source_N=len(b),anchor_N=len(anchors['selected']),optimizer_steps=totalsteps,displacement=dict(max_mm=float(disp.max()),mean_mm=float(disp.mean())),added_vertex_N=len(V)-len(initial['V']),added_material_face_N=len(body['F'])-len(initial['F']),videos=item['videos'],coordinate_frame=item['coordinate_frame'],video_transforms=item['video_transforms'],code_key=runkey,seconds=time.monotonic()-start,GT_read=False,units='mm')
 save(out/'RESULT.json',result);assert runkey==key007(),'CODE_CHANGED_DURING_RUN';save(out/'COMPLETE.json',dict(key=runkey,files=[asset(p)for p in sorted(out.rglob('*'))if p.is_file()and p.name!='COMPLETE.json']));print('DONE',item['group'],out.name,result['status'],flush=True)

def main():
 p=argparse.ArgumentParser();p.add_argument('--group');p.add_argument('--configuration');p.add_argument('--control',action='store_true');a=p.parse_args()
 for item in items():
  if a.group and a.group not in item['group']:continue
  if a.configuration and a.configuration!=item['configuration']:continue
  if a.control and not any(x in item['group']for x in ['Ip_10.3','Ip_12.0']):continue
  try:one(item,a.control)
  except Exception as e:
   folder=T7/'runs/results'/item['group']/(item['configuration']+('_CONTOUR_ONLY'if a.control else''));save(folder/'FAILURE.json',dict(error=repr(e),traceback=traceback.format_exc()));raise
if __name__=='__main__':main()
