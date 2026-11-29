"""One ordered pass: 002 result -> supported cut -> relative HERO -> bounded theta."""
from context003 import *
from alignment003 import working_body,align_sources,apply_axial
from scipy.optimize import least_squares
import argparse,time,traceback

def refine(p,b,frames,sources,base,cad):
 plane=np.array(base['plane'])if base.get('apply')else None
 problem=Problem([f for f in frames if f['role']=='FIT'],sources,p,plane,cad)
 radius=np.r_[np.full(3,CONFIG['refine_center_mm']),np.full(3,CONFIG['refine_rot_rad']),np.full(3,CONFIG['refine_log_scale'])];lo=np.maximum(problem.lo,p-radius);hi=np.minimum(problem.hi,p+radius)
 old=sum(problem.values(p,b).values());opt=least_squares(lambda x:problem.residual(x,b),p,bounds=(lo,hi),max_nfev=CONFIG['refine_nfev'],ftol=1e-4,xtol=1e-4,gtol=1e-4,x_scale='jac',diff_step=1e-4)
 alpha=1.;q=opt.x
 while sum(problem.values(q,b).values())>old+1e-9 and alpha>1/32:alpha/=2;q=p+alpha*(opt.x-p)
 after=sum(problem.values(q,b).values());accepted=after<=old+1e-9
 geom,check=working_body(q,base)
 if base.get('apply')and not check.get('apply'):accepted=False
 if not accepted:q=p.copy();after=old
 return q,dict(stage='FIXED_BASE_FIXED_RELATIVE_BIAS_SHORT_THETA',objective_before=old,objective_after=after,accepted=accepted,nfev=opt.nfev,optimizer_success=bool(opt.success),alpha=alpha,parameter_delta=q-p,parameter_radius=radius,components_after=problem.values(q,b),held_used=False)

def signed_body_residual(X,p):
 if not len(X):return np.empty(0)
 c,Q,a=decode(p,np.eye(3));q=(X-c)@Q;v=np.sqrt(np.sum((q/a)**2,axis=1));grad=np.linalg.norm(q/(a*a),axis=1)/np.maximum(v,1e-8)
 return (v-1)/np.maximum(grad,1e-8)

def residual_summary(p0,p1,b0,b1,arrays):
 ix=arrays['source_i'];jx=arrays['source_j'];stats=lambda x:dict(N=len(x),median_mm=float(np.median(x))if len(x)else None,p95_abs_mm=float(np.percentile(abs(x),95))if len(x)else None)
 rows={}
 for label,p,b in [('002',p0,b0),('aligned_fixed_shape',p0,b1),('refined',p1,b1)]:
  X=arrays['Xi']-b[ix,None]*arrays['ri'];Y=arrays['Xj']-b[jx,None]*arrays['rj'];a=signed_body_residual(X,p);c=signed_body_residual(Y,p);rows[label]=dict(shared_shape_residual=stats((a+c)/2),differential_source_residual=stats((a-c)/2),shared_nonellipsoid_N=int(((a*c>0)&(np.minimum(abs(a),abs(c))>.15)).sum()),fixed_N=len(a))
 rows['meaning']='Fixed real overlap pairs; common same-sign residual is retained, not a deformation or GT label. No pointwise attraction is applied to HERO.'
 return rows

def run_one(item):
 data,frames,sources=load_inputs(item);old=data['record'];g=old['group'];name=old['configuration'];out=T/'runs/results'/g/name;out.mkdir(parents=True,exist_ok=True)
 identity=dict(result=asset(item['path']),complete=asset(Path(item['path']).parent/'COMPLETE.json'));key=digest([scientific_key(),identity])
 if (out/'COMPLETE.json').exists() and read(out/'COMPLETE.json').get('key')==key:
  for it in read(out/'COMPLETE.json')['files']:asset(it['path'],it['sha256'])
  return read(out/'RESULT.json')
 start=time.monotonic();p0=np.array(old['p']);by={x['source_id']:x['b_mm']for x in old['bias']};b0=np.array([by[s['meta']['source_id']]for s in sources]);work,base=working_body(p0,data['base']);np.savez_compressed(out/'WORK_BODY.npz',**work,p=p0,b=b0)
 total,bgdelta,alignment,pairs=align_sources(frames,sources,b0,base);np.savez_compressed(out/'OVERLAP.npz',**pairs)
 cad=dict(np.load(old['cad']['path']));p,stage=refine(p0,total,frames,sources,base,cad)
 body,finalbase=working_body(p,base);finalbase.update(original_002_status=data['base']['status'],original_002_apply=bool(data['base'].get('apply')),original_plane=data['base'].get('plane'),plane_revision_count=0)
 V,F=body_mesh(p);np.savez_compressed(out/'FINAL_UNCUT.npz',V=V,F=F,p=p,b=total);np.savez_compressed(out/'BODY.npz',**body,p=p,b=total)
 raw=[];corr=[];idx=[];bgraw=[];bgcorr=[];bgidx=[]
 import base_plane
 for i,s in enumerate(sources):
  raw.append(s['raw_X']);corr.append(corrected_points(s['rays'],s['D'],total[i]));idx.append(np.full(len(s['D']),i));B=s['bg_X'];BC=apply_axial(B,s['C'],bgdelta[i])if len(B)else B;bgraw.append(B);bgcorr.append(BC);bgidx.append(np.full(len(B),i))
  entry=alignment['sources'][i];pl0=None;pl1=None
  if len(B)>=50:
   pl0,_,frac0=base_plane.fit_plane(B,np.median(s['raw_X'],axis=0));pl1,_,frac1=base_plane.fit_plane(BC,np.median(s['raw_X'],axis=0));entry.update(background_local_plane_before=pl0,background_local_plane_after=pl1,background_local_plane_inlier_before=frac0,background_local_plane_inlier_after=frac1)
  if finalbase.get('plane')is not None:
   pl=np.array(finalbase['plane']);entry.update(foreground_fixed_N=len(s['D']),cut_side_before_N=int((s['raw_X']@pl[:3]+pl[3]<0).sum()),cut_side_after_N=int((corr[-1]@pl[:3]+pl[3]<0).sum()),background_base_before_median_mm=float(np.median(B@pl[:3]+pl[3]))if len(B)else None,background_base_after_median_mm=float(np.median(BC@pl[:3]+pl[3]))if len(BC)else None)
 cat=lambda xs,d:np.concatenate(xs)if xs else np.empty((0,d))if d else np.empty(0,int)
 np.savez_compressed(out/'CORRECTED_OBSERVATIONS.npz',raw_X=cat(raw,3),corrected_X=cat(corr,3),source_index=cat(idx,0),bg_raw_X=cat(bgraw,3),bg_corrected_X=cat(bgcorr,3),bg_source_index=cat(bgidx,0))
 alignment['common_shape_residuals']=residual_summary(p0,p,b0,total,pairs);alignment['no_ellipsoid_attraction']=True
 save(out/'ALIGNMENT.json',alignment);save(out/'BASE.json',finalbase);save(out/'STAGES.json',[stage])
 r=copy.deepcopy(old);r.update(status='BASE_FIRST_ALIGNMENT_COMPLETE',upstream_result=identity['result'],upstream_complete=identity['complete'],scientific_key=scientific_key(),cache_key=key,config_sha256=sha(T/'config.json'),p=p,initial_p=p0,base_applied=finalbase['apply'],base_status=finalbase['working_status'],bias=[dict(x,b_mm=float(total[i]),previous_b_mm=float(b0[i]),delta_mm=float(total[i]-b0[i]),background_delta_mm=float(bgdelta[i]),scope=alignment['sources'][i]['scope'])for i,x in enumerate(old['bias'])],method='supported_base_first_then_relative_surface_alignment_then_fixed_bias_theta',stages=[stage],seconds=time.monotonic()-start,source_correction_model='total axial bias D-b on unchanged reference rays; background increment only on supported source background samples',upstream_code_commit=BASE_COMMIT,body_is_working_hypothesis_not_GT=True)
 # Preserve source order exactly: official consumer uses the same index ordering.
 r['original_002_metrics']={k:r.pop(k)for k in ['fit_IoU_mean','held_IoU_mean','depth_invalid_N']if k in r}
 r['initialization']=dict(method='Explicit frozen 002 final mother, supported base-first cut, relative source correction',upstream_result=identity['result'])
 r['current_metrics']='EVALUATION.json; inherited 002 aggregate scores are separately labeled'
 assert [x['source_id']for x in r['bias']]==[s['meta']['source_id']for s in sources]
 save(out/'RESULT.json',r);names=['RESULT.json','WORK_BODY.npz','BODY.npz','FINAL_UNCUT.npz','BASE.json','ALIGNMENT.json','OVERLAP.npz','STAGES.json','CORRECTED_OBSERVATIONS.npz'];save(out/'COMPLETE.json',dict(key=key,files=[asset(out/n)for n in names]))
 print('DONE',g,name,r['base_status'],'sources',len(sources),'pairs',len(pairs['offset']),'delta',float(np.max(abs(total-b0)))if len(total)else 0,round(r['seconds'],2),flush=True);return r

def main():
 pa=argparse.ArgumentParser();pa.add_argument('--groups',nargs='*');pa.add_argument('--configuration');args=pa.parse_args();rows=configuration_rows();done=[];failed=[]
 for item in rows:
  if args.groups and item['group']not in args.groups:continue
  if args.configuration and item['configuration']!=args.configuration:continue
  try:done.append(run_one(item))
  except Exception as exc:
   failure=dict(group=item['group'],configuration=item['configuration'],error=repr(exc),traceback=traceback.format_exc());failed.append(failure);folder=T/'runs/results'/item['group']/item['configuration'];folder.mkdir(parents=True,exist_ok=True);save(folder/'FAILURE.json',failure);print('FAILED',failure,flush=True)
 receipt=T/'runs/results'/args.groups[0]/'GROUP_BATCH.json' if args.groups and len(args.groups)==1 else T/'evidence'/('PILOT_BATCH.json'if args.groups else'FULL_BATCH.json')
 save(receipt,dict(configurations=len(done),results=[dict(group=r['group'],configuration=r['configuration'],cache_key=r['cache_key'])for r in done],failures=failed))
 if failed:raise SystemExit(1)
if __name__=='__main__':main()
