"""New connected faces, followed by the original shared Body optimizer."""
from bootstrap006 import *
from topology006 import extrude_stalk,propose_growth
from alignment006 import aligned_data
import objective005 as obj
import run005 as old
from guard006 import gate_topology

def run_growth(out,d,V,b,adm,rawdm,ev,rawcur,currentg,initialg,fields):
 from run006 import Domain006,fullgeom,state
 seeds,audit=propose_growth(rawdm,V,b,limit=4,max_length=.6)
 # A measured-depth-supported seed is preferable to a current-depth proxy.
 seeds.sort(key=lambda x:('HERO'not in x['evidence_kind'],-x['score']))
 info=dict(status='NO_SUPPORTED_OUTWARD_SEED',evidence=audit,attempts=[],accepted=False,anatomical_stalk_restored=False);stepsN=0
 if not seeds:return V,d,adm,ev,rawcur,currentg,info,stepsN
 N=len(V);beforeimages=old.image_ring(V,adm.F,adm.frames,d['video_cads']);origV=rawdm.V0
 for j in range(3):
  # Retry 1: shorten same evidence-backed extrusion; retry 2: alternative root,
  # shorter length and original body vertices fixed to isolate growth freedom.
  seed=seeds[min(1,len(seeds)-1)]if j==2 else seeds[0]
  vector=np.asarray(seed['vector_mm'])*[1.,.5,.25][j]
  body,mapping=extrude_stalk(V,d['body']['F'],d['body']['F_solid'],d['body']['inferred_base_faces'],seed['face_id'],vector,rings=3,tip_scale=.55)
  newd=dict(d,body=dict(d['body'],**body));newadm=Domain006(aligned_data(newd,fields),reference=rawdm);newraw=Domain006(newd,reference=rawdm)
  q0=body['V'].copy();ref=np.r_[origV,q0[N:]]
  state(out,f'GROWTH_SEED_{j}',newd,q0,b);save(out/f'GROWTH_MAPPING_{j}.json',mapping)
  # New faces compare to actual nondegenerate seed; old prefix to original P0.
  if j==2:newadm.pin[:N]=True
  prevnodes=obj.CFG['nodes'];obj.CFG['nodes']=64
  try:q,pars,steps,corr=newadm.optimize(q0,b)
  finally:obj.CFG['nodes']=prevnodes
  stepsN+=len(steps);np.savez_compressed(out/f'GROWTH_GRAPH_{j}.npz',**pars);save(out/f'GROWTH_STEPS_{j}.json',steps)
  attempt=dict(index=j,seed=seed,mapping=mapping,steps=len(steps),retry_reason='INITIAL_NEW_TOPOLOGY'if j==0 else'REDUCED_EXTENSION_SAME_EVIDENCE'if j==1 else'ALTERNATIVE_ROOT_AND_FIXED_OLD_BODY',trials=[],accepted=False)
  # Seed is an explicit candidate; not silently accepted as an optimizer output.
  trials=[('JOINT_OPTIMIZED',q),('HALF_OPTIMIZED',q0+.5*(q-q0)),('SEED_ONLY',q0)]
  for k,(label,candidate)in enumerate(trials):
   g=fullgeom(newd,candidate,ref);e=newadm.evaluate(candidate,b);raw=newraw.evaluate(candidate,b);_,why=newadm.gate(e,ev);_,ggwhy=old.gate_all(g,currentg,initialg);why+=ggwhy
   for case in g['per_video']:why+= [case+':'+r for r in gate_topology(g['per_video'][case],currentg['per_video'][case],initialg['per_video'][case],mapping)]
   if raw['summary']['objective']>rawcur['summary']['objective']+1e-9:why.append('RAW_COMPLETE_OBJECTIVE')
   if np.linalg.norm(candidate[:N]-origV,axis=1).max()>.3:why.append('ORIGINAL_VERTEX_BOUND')
   if np.linalg.norm(candidate[N:]-q0[N:],axis=1).max()>.3:why.append('NEW_VERTEX_OPTIMIZER_BOUND')
   afterim=old.image_ring(candidate,newadm.F,newadm.frames,d['video_cads'])
   for case in d['video_cads']:
    prev=sum(x['front_conflict_N']for x in beforeimages if x['role']=='FIT'and x['case']==case);now=sum(x['front_conflict_N']for x in afterim if x['role']=='FIT'and x['case']==case)
    if now>prev:why.append(case+':RING_IMAGE_OCCLUSION')
   state(out,f'GROWTH_CANDIDATE_{j}_{k}',newd,candidate,b)
   trial=dict(label=label,accepted=not why,reasons=sorted(set(why)),raw=raw['summary'],aligned=e['summary'],geometry=old.compact_all(g),new_vertex_N=len(candidate)-N,new_material_face_N=len(body['F'])-len(d['body']['F']),old_body_max_movement_mm=float(np.linalg.norm(candidate[:N]-V,axis=1).max()))
   attempt['trials'].append(trial)
   if not why:
    attempt['accepted']=True;info.update(status='ACCEPTED_CONNECTED_NEW_GEOMETRY',accepted=True,accepted_candidate=f'GROWTH_CANDIDATE_{j}_{k}.npz',seed_only=(label=='SEED_ONLY'),anatomical_stalk_restored=False,attempts=info['attempts']+[attempt]);state(out,'GROWTH_ACCEPTED',newd,candidate,b)
    print('GROWTH_ACCEPT',out.parent.name,out.name,j,label,flush=True)
    return candidate,newd,newadm,e,raw,g,info,stepsN
  info['attempts'].append(attempt)
  print('GROWTH_REJECT',out.parent.name,out.name,j,sorted({r for t in attempt['trials']for r in t['reasons']}),flush=True)
 info['status']='ALL_NEW_TOPOLOGY_CANDIDATES_REJECTED';return V,d,adm,ev,rawcur,currentg,info,stepsN
