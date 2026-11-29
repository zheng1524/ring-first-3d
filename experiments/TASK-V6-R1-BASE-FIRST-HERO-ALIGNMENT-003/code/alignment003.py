"""Bounded relative source alignment from fixed real surface correspondences."""
from context003 import *
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
from scipy.ndimage import distance_transform_edt
import cv2

def apply_axial(X,C,b):
 q=(np.asarray(X)-C[:3,3])@C[:3,:3];z=q[:,2]
 if np.any(z<=0):raise ValueError('NONPOSITIVE_NATIVE_AXIAL_DEPTH')
 return C[:3,3]+(q*((z-b)/z)[:,None])@C[:3,:3].T

def working_body(p,base):
 V,F=body_mesh(p);full=dict(V=V,F=F,F_solid=F,inferred_base_faces=np.zeros(len(F),bool),original_face_ID=np.arange(len(F)))
 b=copy.deepcopy(base);b.update(original_002_status=base.get('status'),original_002_apply=bool(base.get('apply')),apply=False,working_status='NO_SUPPORTED_PLANE',plane_revision_count=0)
 supported=bool(base.get('direction_supported')) or base.get('camera_positive_fraction',0)>=.8
 b['working_direction_supported']=supported
 b['working_direction_rule']='Existing oriented background plane: >=80% observing cameras on retained side, or original supported direction; foreground protrusion height is not a direction veto'
 if base.get('plane')is None or not supported:return full,b
 plane=np.array(base['plane'],float)
 if plane.shape!=(4,)or not np.isfinite(plane).all()or np.linalg.norm(plane[:3])<1e-8:return full,b
 plane=normalize(plane);b['plane']=plane
 try:
  geom=clip(V,F,plane)
  if not len(geom['F']) or not len(geom['F_solid']) or not np.isfinite(geom['V']).all():raise ValueError('EMPTY_OR_INVALID_CUT')
  if (geom['V'][np.unique(geom['F_solid'])]@plane[:3]+plane[3]).min()<-1e-6:raise ValueError('WRONG_KEEP_SIDE')
  b.update(apply=True,working_status='BASE_FIRST_WORKING_CUT'if geom['inferred_base_faces'].any()else'PLANE_NO_INTERSECTION',status='WORKING_BASE_NOT_GT',reason='Explicit direction evidence; original foreground cut-side points retained in evaluation')
  return geom,b
 except Exception as exc:
  b.update(working_status='INVALID_CUT_FALLBACK',cut_error=repr(exc));return full,b

def relative_fit(A,offset,row_w,old_b,source_w):
 n=len(old_b);active=np.flatnonzero(np.any(np.abs(A)>1e-10,axis=0))if len(A)else np.array([],int);d=np.zeros(n)
 if not len(active):return d,dict(status='NO_RELATIVE_EVIDENCE',active=[])
 lo=np.maximum(-CONFIG['delta_bound_mm'],-CONFIG['total_bound_mm']-old_b)[active];hi=np.minimum(CONFIG['delta_bound_mm'],CONFIG['total_bound_mm']-old_b)[active]
 def residual(x):
  dd=np.zeros(n);dd[active]=x
  # Complete fixed-domain data plus weak incremental/common priors. No body target.
  return np.r_[(offset+A@dd)/CONFIG['relative_sigma_mm']*np.sqrt(row_w),x/CONFIG['delta_prior_sigma_mm']*np.sqrt(source_w[active])*.12,(source_w@dd)/CONFIG['common_delta_sigma_mm']]
 r0=residual(d[active]);opt=least_squares(residual,np.zeros(len(active)),bounds=(lo+1e-10,hi-1e-10),loss='soft_l1',f_scale=1.,max_nfev=60,ftol=1e-8,xtol=1e-8,gtol=1e-8)
 cost=lambda x:float(np.sum(np.sqrt(1+residual(x)**2)-1))
 accepted=cost(opt.x)<=cost(np.zeros(len(active)))+1e-10
 if accepted:d[active]=opt.x
 return d,dict(status='RELATIVE_OPTIMIZED'if accepted else'REJECTED_OBJECTIVE',active=active,nfev=opt.nfev,objective_before=cost(np.zeros(len(active))),objective_after=cost(d[active]),optimizer_success=bool(opt.success))

def source_mesh(s,b):
 meta=s['meta'];src=meta['source'];mesh=trimesh.load(src['raw_mesh'],process=False);M=np.array(src['T_local_to_common']);V=np.asarray(mesh.vertices)@M[:3,:3].T+M[:3,3];F=np.asarray(mesh.faces);ids=np.load(src['selection'])['trusted_original_face_id'];used=np.unique(F[ids]);CV=V.copy();CV[used]=apply_axial(V[used],s['C'],b)
 q=(V-s['C'][:3,3])@s['C'][:3,:3];rv=(V-s['C'][:3,3])/np.where(abs(q[:,2])>1e-8,q[:,2],1)[:,None]
 return dict(raw=V,V=CV,F=F[ids],all_F=F,ids=ids,r=rv,scene=scene(CV,F[ids]))

def candidate_pairs(sources):
 pairs=set()
 for i,s in enumerate(sources):
  chosen=[]
  for case in sorted({t['meta']['case']for t in sources}):
   js=[j for j,t in enumerate(sources)if j!=i and t['meta']['case']==case and (t['meta']['case'],t['meta']['reference'])!=(s['meta']['case'],s['meta']['reference'])]
   js.sort(key=lambda j:np.linalg.norm(s['C'][:3,3]-sources[j]['C'][:3,3]));chosen+=js[:CONFIG['max_pair_neighbors']]
  for j in chosen:pairs.add(tuple(sorted([i,j])))
 return sorted(pairs)

def foreground_pairs(sources,meshes,b0):
 rows=[];attempts=[]
 for ia,ib in candidate_pairs(sources):
  for i,j in [(ia,ib),(ib,ia)]:
   s,t=sources[i],sources[j];m,n=meshes[i],meshes[j];Xi=corrected_points(s['rays'],s['D'],b0[i]);ri=s['rays'][:,3:]
   ans=n['scene'].cast_rays(o3d.core.Tensor(s['rays'].astype(np.float32)),nthreads=1);z=ans['t_hit'].numpy();fid=ans['primitive_ids'].numpy().astype(np.int64);uv=ans['primitive_uvs'].numpy();normal=ans['primitive_normals'].numpy();good=np.isfinite(z)&(fid>=0)&(fid<len(n['F']))
   safe=np.clip(fid,0,max(0,len(n['F'])-1));tri=n['F'][safe];bw=np.c_[1-uv.sum(1),uv];Xj=(n['raw'][tri]*bw[:,:,None]).sum(1);rj=(n['r'][tri]*bw[:,:,None]).sum(1);Xjc=Xj-b0[j]*rj
   tri_i=m['all_F'][s['original_face_id']];Ni=np.cross(m['V'][tri_i[:,1]]-m['V'][tri_i[:,0]],m['V'][tri_i[:,2]]-m['V'][tri_i[:,0]]);Ni/=np.maximum(np.linalg.norm(Ni,axis=1),1e-10)[:,None]
   normal/=np.maximum(np.linalg.norm(normal,axis=1),1e-10)[:,None]
   q=(Xi-t['C'][:3,3])@t['C'][:3,:3];direction_i=ri/np.linalg.norm(ri,axis=1)[:,None];direction_j=(Xi-t['C'][:3,3]);direction_j/=np.maximum(np.linalg.norm(direction_j,axis=1),1e-10)[:,None]
   angle=np.rad2deg(np.arccos(np.clip((direction_i*direction_j).sum(1),-1,1)))
   good &= (q[:,2]>0)&(np.linalg.norm(Xi-Xjc,axis=1)<=CONFIG['overlap_distance_mm'])&(np.abs((Ni*normal).sum(1))>=CONFIG['normal_dot_min'])&(angle>=CONFIG['min_direction_deg'])
   # Independent camera j must see the same physical patch of source i.
   vj=(Xi-t['C'][:3,3])/np.where(q[:,2]>0,q[:,2],1)[:,None];rr=np.c_[np.tile(t['C'][:3,3],(len(Xi),1)),vj];zi=cast(m['scene'],rr)[0];good &= np.isfinite(zi)&(abs(zi-q[:,2])<=.15)
   ids=np.flatnonzero(good);attempts.append(dict(i=i,j=j,fixed_N=len(Xi),overlap_N=len(ids),used=len(ids)>=CONFIG['min_pair_points']))
   if len(ids)<CONFIG['min_pair_points']:continue
   for k in ids:rows.append(dict(i=i,j=j,source_sample=int(k),target_face=int(n['ids'][safe[k]]),bary=bw[k],Xi=s['raw_X'][k],Xj=Xj[k],ri=ri[k],rj=rj[k],normal=normal[k],direction_deg=angle[k]))
 return rows,attempts

def background_pairs(sources):
 rows=[];attempts=[]
 for i,j in candidate_pairs(sources):
  for i,j in [(i,j),(j,i)]:
   s,t=sources[i],sources[j];P=s['bg_X'];Q=t['bg_X'];k=CONFIG['bg_neighbors']
   if len(P)<k or len(Q)<k:continue
   dist,ids=cKDTree(Q).query(P,k=k);count=0
   for a,near in enumerate(ids):
    qq=Q[near];center=qq.mean(0);_,_,vv=np.linalg.svd(qq-center,full_matrices=False);normal=vv[-1];sigma=np.std((qq-center)@normal);diff=P[a]-center;tangent=diff-(diff@normal)*normal
    if sigma>CONFIG['bg_plane_sigma_mm']or np.linalg.norm(tangent)>CONFIG['bg_tangent_mm']or abs(diff@normal)>CONFIG['overlap_distance_mm']or dist[a,-1]>.8:continue
    qi=(P[a]-s['C'][:3,3])@s['C'][:3,:3];qj=(center-t['C'][:3,3])@t['C'][:3,:3]
    if qi[2]<=0 or qj[2]<=0:continue
    rows.append(dict(i=i,j=j,Xi=P[a],Xj=center,ri=(P[a]-s['C'][:3,3])/qi[2],rj=(center-t['C'][:3,3])/qj[2],normal=normal,source_sample=a,target_neighbors=near,local_plane_sigma_mm=sigma));count+=1
   attempts.append(dict(i=i,j=j,fixed_N=len(P),overlap_N=count))
 return rows,attempts

def equations(rows,sources,b0):
 n=len(sources);A=np.zeros((len(rows),n));e=np.zeros(len(rows));counts=np.zeros(n,int)
 for k,r in enumerate(rows):
  i,j=r['i'],r['j'];normal=np.asarray(r['normal']);A[k,i]=-normal@r['ri'];A[k,j]=normal@r['rj'];e[k]=normal@(r['Xi']-b0[i]*r['ri']-r['Xj']+b0[j]*r['rj']);counts[i]+=1;counts[j]+=1
 sw=weights(sources)if n else np.empty(0);w=np.array([(sw[r['i']]/max(counts[r['i']],1)+sw[r['j']]/max(counts[r['j']],1))/2 for r in rows]);w=w/max(w.sum(),1e-10)
 active=counts>=CONFIG['min_source_points'];A[:,~active]=0
 return A,e,w,sw,counts

def crossview_domain(frames,sources,meshes,b0):
 rows=[]
 for i,s in enumerate(sources):
  X=corrected_points(s['rays'],s['D'],b0[i])
  for f in frames:
   if f['case']==s['meta']['case'] and f['index']==s['meta']['reference']:continue
   uv,z=project(X,f['K'],f['C']);labels=cv2.imread(f['Mask'],0);h,w=labels.shape;good=(z>0)&(uv[:,0]>=0)&(uv[:,0]<w)&(uv[:,1]>=0)&(uv[:,1]<h);r=rays(uv,f['K'],f['C']);hit=cast(meshes[i]['scene'],r)[0];good &= np.isfinite(hit)&(abs(hit-z)<.15)
   xy=np.rint(uv).astype(int);xy[:,0]=np.clip(xy[:,0],0,w-1);xy[:,1]=np.clip(xy[:,1],0,h-1);good &= labels[xy[:,1],xy[:,0]]!=2
   if good.any():
    take=np.flatnonzero(good);uu=uv[take];P=np.asarray(f.get('boundary_P',f['boundary']));Q=np.asarray(f.get('boundary_Q',[])).reshape(-1,2)
    item=dict(i=i,frame=f,ids=take,distance=distance_transform_edt(labels!=1),P_valid=np.zeros(len(take),bool),Q_valid=np.zeros(len(take),bool))
    if len(P):
     dd,jj=cKDTree(P).query(uu);item.update(P_valid=dd<=6.,P_target=P[jj])
    if len(Q):
     dd,jj=cKDTree(Q).query(uu);item.update(Q_valid=dd<=6.,Q_target=Q[jj],Q_normal=np.asarray(f['Q_normals'])[jj],Q_hi=np.asarray(f['Q_hi'])[jj])
    rows.append(item)
 return rows

def crossview_score(domain,sources,b):
 vals=[];outside=[];by={};dxy={}
 for item in domain:
  i=item['i'];s=sources[i];f=item['frame'];ids=item['ids'];X=corrected_points(s['rays'][ids],s['D'][ids],b[i]);uv,z=project(X,f['K'],f['C']);dt=item['distance'];h,w=dt.shape;valid=(z>0)&(uv[:,0]>=0)&(uv[:,0]<w)&(uv[:,1]>=0)&(uv[:,1]<h);xy=np.rint(uv).astype(int);xy[:,0]=np.clip(xy[:,0],0,w-1);xy[:,1]=np.clip(xy[:,1],0,h-1);v=np.where(valid,dt[xy[:,1],xy[:,0]],max(h,w));vals.extend(v);outside.extend(v>1);key=f['role'];by.setdefault(key,[]).extend(v.tolist());dxy.setdefault(key,{'P':[],'Q':[]})
  # Interior surface points are not forced onto the contour. Only protrusion
  # beyond actual P / the Q outer normal interval is penalized on a fixed domain.
  pp=item['P_valid'];qq=item['Q_valid']
  if pp.any():
   err=np.linalg.norm(uv-item['P_target'],axis=1)*(v>0);err[~valid]=max(h,w);dxy[key]['P'].extend(err[pp].tolist())
  if qq.any():
   err=np.maximum(0,np.sum((uv-item['Q_target'])*item['Q_normal'],axis=1)-item['Q_hi']);err[~valid]=max(h,w);dxy[key]['Q'].extend(err[qq].tolist())
 return dict(fixed_N=len(vals),outside_fraction=float(np.mean(outside))if vals else None,mean_outside_px=float(np.mean(vals))if vals else None,by_role={k:dict(N=len(v),outside_fraction=float(np.mean(np.array(v)>1)),mean_outside_px=float(np.mean(v)))for k,v in by.items()},DXY_outer_bounds={role:{k:dict(fixed_N=len(v),mean_excess_px=float(np.mean(v))if v else None,status='EVALUABLE'if v else'NOT_EVALUABLE')for k,v in groups.items()}for role,groups in dxy.items()})

def align_sources(frames,sources,b0,base=None):
 meshes=[source_mesh(s,b0[i])for i,s in enumerate(sources)];fg,attempts=foreground_pairs(sources,meshes,b0);bg,bgattempts=background_pairs(sources)
 A,e,w,sw,counts=equations(fg,sources,b0);delta,solver=relative_fit(A,e,w,b0,sw)
 B,eb,wb,_,bgcounts=equations(bg,sources,np.zeros(len(sources)));bgdelta,bgsolver=relative_fit(B,eb,wb,np.zeros(len(sources)),sw)
 domain=crossview_domain(frames,sources,meshes,b0);before=crossview_score(domain,sources,b0);alpha=1.
 # Gate only FIT frames from other cameras. HOLDOUT never selects a correction.
 beforefit=before['by_role'].get('FIT');reason='FIT_CROSSVIEW_ACCEPT'
 while True:
  after=crossview_score(domain,sources,b0+alpha*delta);fit=after['by_role'].get('FIT')
  ok=beforefit is not None and fit is not None and fit['outside_fraction']<=beforefit['outside_fraction']+CONFIG['crossview_outside_increase'] and fit['mean_outside_px']<=beforefit['mean_outside_px']+.5
  for kind,x in before['DXY_outer_bounds'].get('FIT',{}).items():
   if x['fixed_N']:ok=ok and after['DXY_outer_bounds']['FIT'][kind]['mean_excess_px']<=x['mean_excess_px']+.5
  if ok or alpha==0:break
  alpha=alpha/2 if alpha>1/16 else 0
 if not beforefit:reason='NO_INDEPENDENT_FIT_VIEW_RETAIN_002'
 elif alpha==0:reason='CROSSVIEW_REJECT_RETAIN_002'
 delta*=alpha;total=b0+delta
 shared=(counts>=CONFIG['min_source_points'])&(bgcounts>=CONFIG['min_source_points'])&(abs(bgdelta-delta)<=CONFIG['background_agreement_mm'])&(bgdelta*delta>0)&(abs(bgdelta)>.015)
 finalbg=np.where(shared,delta,0.)
 base_guard=[]
 if base and base.get('apply'):
  plane=np.array(base['plane'])
  for i,s in enumerate(sources):
   P=s['bg_X'];before_base=float(np.mean(abs(P@plane[:3]+plane[3])))if len(P)else None;after_base=float(np.mean(abs(apply_axial(P,s['C'],finalbg[i])@plane[:3]+plane[3])))if len(P)else None
   accepted=before_base is not None and after_base<=before_base+.03
   if not accepted:finalbg[i]=0;shared[i]=False
   base_guard.append(dict(source_id=s['meta']['source_id'],fixed_background_N=len(P),before_MAE_mm=before_base,proposed_after_MAE_mm=after_base,shared_background_accepted=accepted))
 # Shared background update must itself reduce the fixed local-background objective.
 if len(bg) and np.average((eb+B@finalbg)**2,weights=wb)>np.average(eb**2,weights=wb)+1e-12:finalbg[:]=0;shared[:]=False
 stats=lambda x:dict(N=len(x),median_abs_mm=float(np.median(abs(x)))if len(x)else None,p95_abs_mm=float(np.percentile(abs(x),95))if len(x)else None)
 info=dict(solver=solver,background_solver=bgsolver,foreground_attempts=attempts,background_attempts=bgattempts,correspondence_fixed_N=len(fg),attempted_sample_N=sum(r['fixed_N']for r in attempts),overlap_before=stats(e),overlap_after=stats(e+A@delta),background_before=stats(eb),background_after=stats(eb+B@finalbg),crossview_before=before,crossview_after=crossview_score(domain,sources,total),crossview_alpha=alpha,acceptance_reason=reason,plane_revision_count=0,sources=[dict(source_id=s['meta']['source_id'],case=s['meta']['case'],reference=s['meta']['reference'],target=s['meta']['raw_target'],support=s['meta']['support'],previous_b_mm=b0[i],delta_mm=delta[i],total_b_mm=total[i],background_delta_mm=finalbg[i],scope='FOREGROUND_AND_SUPPORTED_BACKGROUND_INCREMENT'if shared[i]else'FOREGROUND_ONLY'if abs(delta[i])>1e-8 else'RETAIN_002',support_N=int(counts[i]),background_support_N=int(bgcounts[i]),near_total_bound=bool(abs(total[i])>.39),near_increment_bound=bool(abs(delta[i])>.145))for i,s in enumerate(sources)])
 info['common_base_background_guard']=base_guard
 # Actual triangle recast on the identical fixed overlap domain. Lost hits stay
 # counted, and are assigned the frozen overlap budget in the complete mean.
 groups={}
 for r in fg:groups.setdefault((r['i'],r['j']),[]).append(r['source_sample'])
 for label,bb in [('before',b0),('after',total)]:
  sc=[m['scene']if label=='before' else scene(apply_axial(m['raw'][np.unique(m['F'])],s['C'],bb[i]),np.searchsorted(np.unique(m['F']),m['F']))for i,(m,s)in enumerate(zip(meshes,sources))]
  errors=[];missing=0
  for (i,j),ids in groups.items():
   ids=np.array(ids,int);z=cast(sc[j],sources[i]['rays'][ids])[0];valid=np.isfinite(z)&(z>0);err=np.full(len(ids),CONFIG['overlap_distance_mm']);err[valid]=abs(z[valid]-(sources[i]['D'][ids][valid]-bb[i]))*np.linalg.norm(sources[i]['rays'][ids][valid,3:],axis=1);missing+=int((~valid).sum());errors.extend(err)
  info['surface_recast_'+label]=dict(fixed_N=len(errors),missing_N=missing,complete_mean_mm=float(np.mean(errors))if errors else None,**{k:v for k,v in stats(np.asarray(errors)).items()if k!='N'},missing_cost_mm=CONFIG['overlap_distance_mm'])
 arrays=dict(A=A,offset=e,weight=w,B_background=B,background_offset=eb,background_weight=wb,source_i=np.array([r['i']for r in fg],int),source_j=np.array([r['j']for r in fg],int),Xi=np.array([r['Xi']for r in fg]).reshape(-1,3),Xj=np.array([r['Xj']for r in fg]).reshape(-1,3),ri=np.array([r['ri']for r in fg]).reshape(-1,3),rj=np.array([r['rj']for r in fg]).reshape(-1,3),normal=np.array([r['normal']for r in fg]).reshape(-1,3),source_sample=np.array([r['source_sample']for r in fg],int),target_face=np.array([r['target_face']for r in fg],int),bary=np.array([r['bary']for r in fg]).reshape(-1,3))
 for name in ['Xi','Xj','ri','rj','normal']:arrays['background_'+name]=np.array([r[name]for r in bg]).reshape(-1,3)
 for name in ['i','j','source_sample']:arrays['background_'+name]=np.array([r[name]for r in bg],int)
 arrays['background_target_neighbors']=np.array([r['target_neighbors']for r in bg],int).reshape(-1,CONFIG['bg_neighbors'])
 return total,finalbg,info,arrays
