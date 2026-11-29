"""One small route: frozen003 -> screen -> B1/A1/B2 -> optional local growth."""
from objective005 import *
from guards005 import measure_geometry,accept_geometry,compact_geometry
from source005 import propose_sources
import argparse,time,traceback

def geometry(d,V,reference=None):
 b=d['body'];cap=np.asarray(b['inferred_base_faces'],bool);pin=np.zeros(len(V),bool)
 if cap.any():pin[np.unique(b['F_solid'][cap])]=True
 metrics={}
 for case,cad in d['video_cads'].items():
  metrics[case]=measure_geometry(V,b['F'],b['F_solid'],cad['V'],cad['F'],reference_V=reference,base_plane=d['base'].get('plane')if d['base'].get('apply')else None,base_vertex_mask=pin,subdivisions=8)
 result=dict(next(iter(metrics.values())));result['per_video']=metrics;return result

def compact_all(g):
 result=compact_geometry({k:v for k,v in g.items()if k!='per_video'})
 result['per_video']={case:compact_geometry(x)for case,x in g['per_video'].items()};return result

def gate_all(g,old,initial):
 reasons=[]
 for case in g['per_video']:
  ok,why=accept_geometry(g['per_video'][case],old['per_video'][case],initial['per_video'][case]);reasons.extend(case+':'+x for x in why)
 return not reasons,reasons

def image_ring(V,F,frames,cads):
 bs=scene(V,F);css={case:scene(cad['V'],cad['F'])for case,cad in cads.items()};rows=[]
 for f in frames:
  cs=css[f['case']]
  mask=cv2.imread(f['Mask'],0);yy,xx=np.where(mask==2);take=np.arange(0,len(xx),8);uv=np.c_[xx[take],yy[take]]
  if not len(uv):rows.append(dict(case=f['case'],frame=f['id'],role=f['role'],ring_pixels_N=0,evaluable_N=0,front_conflict_N=0));continue
  rr=rays(uv,f['K'],f['C']);bz=cast(bs,rr)[0];cz=cast(cs,rr)[0];valid=np.isfinite(cz);bad=valid&np.isfinite(bz)&(bz<cz-.05)
  rows.append(dict(case=f['case'],frame=f['id'],role=f['role'],ring_pixels_N=len(uv),evaluable_N=int(valid.sum()),front_conflict_N=int(bad.sum()),front_conflict_fraction=float(bad.sum()/max(1,valid.sum()))))
 return rows

def image_severe(geom,images):
 r=geom['material_ring'];bad=[x for x in images if x['role']=='FIT'and x.get('front_conflict_fraction',0)>CFG['Ring_severe_image_fraction']and x['front_conflict_N']>=CFG['Ring_severe_image_min_pixels']]
 return r['max_depth_mm']>.25 and r['area_mm2']>1. and r['largest_component_area_mm2']>1. and len(bad)>=CFG['Ring_severe_image_min_FIT_frames']

def screen():
 rows=[]
 for item in items():
  d=load(item);b=d['body'];g=geometry(d,b['V']);old=dict(np.load(item['original_002_body']['path']));oldd=dict(d,body=old);before=geometry(oldd,old['V'])
  im=image_ring(b['V'],b['F_solid'],d['frames'],d['video_cads']);oldim=image_ring(old['V'],old['F_solid'],d['frames'],d['video_cads']);video_screen={case:dict(severe=gg['material_ring']['severe_numeric']or image_severe(gg,[x for x in im if x['case']==case]),origin='002_PREEXISTING'if before['per_video'][case]['material_ring']['severe_numeric']or image_severe(before['per_video'][case],[x for x in oldim if x['case']==case])else'003_THRESHOLD_CROSSED_OR_NO_SEVERE')for case,gg in g['per_video'].items()};severe=any(x['severe']for x in video_screen.values());name='REJECT_VIDEO_SEVERE_RING_CAD'if severe else'ELIGIBLE_SCREEN'
  row=dict(group=item['group'],configuration=item['configuration'],videos=item['videos'],status=name,severe=severe,video_screen=video_screen,geometry003=compact_all(g),geometry002=compact_all(before),images003=im,images002=oldim,origin='002_PREEXISTING'if before['material_ring']['severe_numeric'] or image_severe(before,oldim)else'003_INTRODUCED_OR_THRESHOLD_CROSSED'if severe else'NO_SEVERE_CONFLICT',GT_read=False)
  rows.append(row);save(T5/'runs/screen'/item['group']/(item['configuration']+'.json'),row)
  print('SCREEN',item['group'],item['configuration'],name,'area',round(g['material_ring']['area_mm2'],3),'depth',round(g['material_ring']['max_depth_mm'],3),flush=True)
 save(T5/'evidence/SCREEN.json',rows)

def choices(screenrows):
 chosen=[]
 for case in read(T5/'CASES.json')['cases']:
  ci=case['configurations'];local=[i for i in ci if i['configuration']!='JOINT'];joint=next((i for i in ci if i['configuration']=='JOINT'),None)
  bad={r['configuration']for r in screenrows if r['group']==case['group'] and r['severe']}
  if joint and not bad:chosen.append((joint,False))
  else:
   for i in local:chosen.append((i,i['configuration']in bad))
 return chosen

def save_state(out,name,d,V,b):
 np.savez_compressed(out/(name+'.npz'),**dict(d['body'],V=V,b=b))

def growth_support(dm,V,b):
 """Sustained unexplained foreground + metric HERO from separated directions.
 Same topology localized graph release; never invent an unseen back surface.
 """
 candidates=[];corr,_=dm.correspondences(V,b);tri=V[dm.F];centers=tri.mean(1);tree=cKDTree(V);supports=[];bs=scene(V,dm.F);mask_cache={f['Mask']:cv2.imread(f['Mask'],0)for f in dm.frames}
 for i,(s,a) in enumerate(zip(dm.sources,corr)):
  if not dm.source_fit[i]:continue
  X=corrected_points(s['rays'],s['D'],b[i]);dist,near=tree.query(X);e=np.full(len(X),np.nan);valid=a['valid'];e[valid]=a['axial_z'][valid]-(s['D'][valid]-b[i]);good=(dist<1.)&((valid&(e>CFG['growth_residual_mm']))|(~valid))&(s['D']-b[i]<s['cad_z005']-.05)
  # Only points confirmed as real foreground in >=2 independent FIT directions.
  for k in np.flatnonzero(good):
   views=[]
   for f in dm.frames:
    if f['role']!='FIT':continue
    uv,z=project(X[k:k+1],f['K'],f['C']);mask=mask_cache[f['Mask']];h,w=mask.shape;x,y=np.rint(uv[0]).astype(int)
    if z[0]>0 and 0<=x<w and 0<=y<h and mask[y,x]==1:
     ray=rays(uv,f['K'],f['C']);bz=cast(bs,ray)[0][0];cz=cast(dm.cadscenes[f['case']],ray)[0][0]
     if z[0]<cz-.05 and (not np.isfinite(bz)or bz-z[0]>.15):views.append((X[k]-f['C'][:3,3])/np.linalg.norm(X[k]-f['C'][:3,3]))
   diverse=any(np.rad2deg(np.arccos(np.clip(a@bb,-1,1)))>=CFG['growth_min_angle_deg']for j,a in enumerate(views)for bb in views[j+1:])
   if diverse:supports.append(dict(source=i,sample=int(k),vertex=int(near[k]),world=X[k],directions=len(views)))
 # Require independent HERO direction support near each released vertex.
 mask=np.zeros(len(V),bool)
 for v in set(r['vertex']for r in supports):
  nearrows=[r for r in supports if np.linalg.norm(V[r['vertex']]-V[v])<1.];indices=sorted({r['source']for r in nearrows});directions=[dm.sources[i]['C'][:3,2]for i in indices]
  parents=[{(dm.sources[i]['meta']['case'],int(k))for k in [dm.sources[i]['meta']['raw_target'],*dm.sources[i]['meta']['support']]}for i in indices]
  distinct=any(np.rad2deg(np.arccos(np.clip(directions[j]@directions[k],-1,1)))>=CFG['growth_min_angle_deg'] and len(parents[j]&parents[k])/max(1,len(parents[j]|parents[k]))<.5 for j in range(len(indices))for k in range(j+1,len(indices)))
  if distinct and len(nearrows)>=CFG['growth_min_samples']:mask[np.linalg.norm(V-V[v],axis=1)<1.5]=True
 mask[dm.pin]=False
 return mask,dict(status='SUPPORTED_LOCAL_RELEASE'if mask.any()else'NO_SUPPORT',supported_vertex_N=int(mask.sum()),foreground_depth_evidence=supports,source_parents=[dict(source_id=s['meta']['source_id'],case=s['meta']['case'],target=s['meta']['raw_target'],support=s['meta']['support'])for s in dm.sources],parent_Jaccard_max=.5,method='same-topology local release; >=2 HERO directions with parent Jaccard<.5 and >=2 FIT image directions; no added back surface')

def one(item,rejected=False,control=False):
 d=load(item);dm=Domain(d);out=T5/'runs/results'/item['group']/(item['configuration']+('_2D_CONTROL'if control else''));out.mkdir(parents=True,exist_ok=True);start_key=key();hero=not control;V=dm.V0.copy();b=dm.b0.copy();start=time.monotonic();save(out/'INPUTS.json',dict(record003=d['record'],cad_by_video={k:dict(identity=v['identity'],transform=v['transform'])for k,v in d['video_cads'].items()},sources=[s['meta']for s in dm.sources],frames=[{k:f[k]for k in ['case','id','index','role','C','K','RGB','Mask']}for f in dm.frames]));g0=geometry(d,V,V);currentg=g0;e0=dm.evaluate(V,b,hero);cur=e0;logs=[];evals={'P0':e0};save_state(out,'P0',d,V,b);save(out/'GEOMETRY_P0.json',compact_all(g0));allsteps=0
 def block(stage,mask=None):
  nonlocal V,cur,currentg,allsteps
  previous_V=V.copy();proposal,pars,steps,corr=dm.optimize(V,b,hero,mask);allsteps+=len(steps);np.savez_compressed(out/(stage+'_GRAPH.npz'),**pars);np.savez_compressed(out/(stage+'_A0.npz'),**{f'{i}_{k}':v for i,a in enumerate(corr)for k,v in a.items()});save(out/(stage+'_STEPS.json'),steps);trials=[];accepted=False
  bound=CFG['growth_displacement_bound_mm']if stage=='P2_GROWTH'else CFG['displacement_bound_mm']
  for alpha in CFG['candidate_alphas']:
   q=V+alpha*(proposal-V);ev=dm.evaluate(q,b,hero);gg=geometry(d,q,dm.V0);ok,why=dm.gate(ev,cur);gok,gwhy=gate_all(gg,currentg,g0);why+=gwhy
   if np.linalg.norm(q-dm.V0,axis=1).max()>bound:why.append('DISPLACEMENT_BOUND')
   if np.linalg.norm(q-V,axis=1).max()<1e-7:why.append('NO_MESH_CHANGE')
   # Real Ring pixels are an independent frozen FIT occlusion gate.
   beforeim=image_ring(V,dm.F,dm.frames,d['video_cads']);afterim=image_ring(q,dm.F,dm.frames,d['video_cads']);oldn=sum(r['front_conflict_N']for r in beforeim if r['role']=='FIT');newn=sum(r['front_conflict_N']for r in afterim if r['role']=='FIT')
   if newn>oldn:why.append('RING_IMAGE_OCCLUSION')
   accepted=not why;trials.append(dict(alpha=alpha,accepted=accepted,reasons=why,metrics=ev['summary'],geometry=compact_all(gg),ring_image_before_N=oldn,ring_image_after_N=newn))
   if accepted:V=q;cur=ev;currentg=gg;break
  logs.append(dict(stage=stage,optimizer='torch.optim.Adam',steps=len(steps),accepted=accepted,trials=trials,translation_max_mm=float(np.linalg.norm(pars['translation'],axis=1).max()),proposal_vertex_displacement_max_mm=float(np.linalg.norm(proposal-previous_V,axis=1).max())))
  save_state(out,stage+'_ACCEPTED',d,V,b)
  print('BLOCK',item['group'],out.name,stage,'accepted',accepted,'obj',cur['summary']['objective'],'maxdisp',float(np.linalg.norm(V-dm.V0,axis=1).max()),flush=True)
 if not rejected:
  block('B1')
  if len(b) and not control:
   proposed,info,arrays=propose_sources(d,b);ev=dm.evaluate(V,proposed,hero);ok,reasons=dm.gate(ev,cur);info.update(body_gate_accepted=ok,body_gate_reasons=reasons,proposed_complete_metrics=ev['summary'])
   if ok:b=proposed;cur=ev
   info['final_b_mm']=b;info['final_delta_from003_mm']=b-dm.b0;save(out/'A1.json',info);np.savez_compressed(out/'A1_CORRESPONDENCES.npz',**arrays)
  else:save(out/'A1.json',dict(status='NO_HERO_OR_2D_CONTROL',final_b_mm=b,final_delta_from003_mm=b-dm.b0))
  block('B2')
 save_state(out,'P1',d,V,b);evals['P1']=cur;save(out/'GEOMETRY_P1.json',compact_all(currentg))
 if not rejected and not control and len(b):
  mask,info=growth_support(dm,V,b);save(out/'GROWTH.json',info)
  if mask.any():
   block('P2_GROWTH',mask);info['status']='ACCEPTED_LOCAL_GROWTH'if logs[-1]['accepted']else'NO_ACCEPTED_UPDATE';save(out/'GROWTH.json',info)
 else:save(out/'GROWTH.json',dict(status='REJECTED_VIDEO'if rejected else'NO_SUPPORT',reason='no valid HERO or same-start 2D control'))
 save_state(out,'P2',d,V,b);evals['P2']=cur;save(out/'GEOMETRY_P2.json',compact_all(currentg));save(out/'EVALUATION.json',evals);save(out/'STAGES.json',logs)
 result=dict(group=item['group'],configuration=item['configuration'],upstream003=item['result'],input=item,coordinate_frame=item['coordinate_frame'],videos=item['videos'],video_transforms=item['video_transforms'],status='REJECT_VIDEO_SEVERE_RING_CAD'if rejected else'ACCEPTED_MESH_UPDATE'if np.linalg.norm(V-dm.V0)>1e-7 else'NO_ACCEPTED_UPDATE',source_N=len(b),hero_enabled=hero,control=control,optimizer_steps=allsteps,base_commit=read(T5/'CASES.json')['base_commit'],code_key=start_key,units='mm',GT_read=False,seconds=time.monotonic()-start,displacement=dict(max_mm=float(np.linalg.norm(V-dm.V0,axis=1).max()),mean_mm=float(np.linalg.norm(V-dm.V0,axis=1).mean())),source_bias003=dm.b0,source_bias_final=b)
 assert key()==start_key,'CODE_CHANGED_DURING_RUN';save(out/'RESULT.json',result);save(out/'COMPLETE.json',dict(key=start_key,files=[asset(p)for p in sorted(out.iterdir())if p.is_file()and p.name!='COMPLETE.json']));return result

def main():
 p=argparse.ArgumentParser();p.add_argument('--screen',action='store_true');p.add_argument('--group');p.add_argument('--control',action='store_true');a=p.parse_args()
 if a.screen:screen();return
 rows=read(T5/'evidence/SCREEN.json');chosen=choices(rows)
 if a.control:chosen=[(i,b)for i,b in chosen if i['group']=='GP_IIa_9.5mm_closed_R10_single_refY']
 for item,reject in chosen:
  if a.group and item['group']!=a.group:continue
  try:one(item,reject,a.control)
  except Exception as exc:
   out=T5/'runs/results'/item['group']/(item['configuration']+('_2D_CONTROL'if a.control else''));save(out/'FAILURE.json',dict(error=repr(exc),traceback=traceback.format_exc()));raise
if __name__=='__main__':main()
