"""New task-authorized fixed-surface objective; all evidence is FIT-only."""
from solid019 import *
from scipy.spatial import cKDTree
from scipy.optimize import least_squares
from scipy.special import expit
import cv2


def surface_features(surface,cameras,cfg):
 V,F=surface['V'],surface['F'];mesh=trimesh.Trimesh(V,F,process=False)
 P,fi,bary=sample_mesh(V,F,cfg['surface_samples'],cfg['seed']);owner=surface['face_source'][fi]
 N=np.array(mesh.face_normals[fi]);camera=cameras[owner,:3,3];flip=np.sum(N*(camera-P),axis=1)<0;N[flip]*=-1
 curvature=np.full((len(P),2),np.nan);noise=np.full(len(P),np.inf);normal=N.copy();reliable=np.zeros(len(P),bool)
 radius=np.linalg.norm(np.ptp(P,axis=0));neighbors=np.zeros((len(P),cfg['curvature_neighbors']),int)
 for source in np.unique(owner):
  ids=np.flatnonzero(owner==source);k=min(cfg['curvature_neighbors'],len(ids));dist,near=cKDTree(P[ids]).query(P[ids],k=k)
  for j,idx in enumerate(ids):
   ix=ids[np.atleast_1d(near[j])];Q=P[ix]-P[idx];_,_,vh=np.linalg.svd(Q-Q.mean(0),full_matrices=False);n=vh[-1];n*=1 if n@(camera[idx]-P[idx])>=0 else -1
   x=Q@vh[0];y=Q@vh[1];z=Q@n;A=np.c_[x*x/2,x*y,y*y/2,x,y,np.ones(len(x))]
   coef=np.linalg.lstsq(A,z,rcond=None)[0];curvature[idx]=np.linalg.eigvalsh([[coef[0],coef[1]],[coef[1],coef[2]]]);noise[idx]=np.sqrt(np.mean((A@coef-z)**2));normal[idx]=n
   ev=curvature[idx];reliable[idx]=(ev.max() < -cfg['curvature_seed_min_per_mm'] and noise[idx]<.12 and dist[j,-1]<.3*radius and abs(ev.max()/ev.min())>.03)
  # Propagate only inside same-source coherent neighborhoods near convex seeds.
  seeds=ids[reliable[ids]]
  if len(seeds):
   d,jj=cKDTree(P[seeds]).query(P[ids]);ref=seeds[jj]
   reliable[ids]|=(d<min(.6,.12*radius))&(np.sum(normal[ids]*normal[ref],axis=1)>.85)&(noise[ids]<.08)&(curvature[ids,1]<.03)
 # Opposing signs at coincident cross-source observations stay unknown.
 conflict=np.zeros(len(P),bool)
 if len(np.unique(owner))>1:
  for source in np.unique(owner):
   ids=np.flatnonzero(owner==source);other=np.flatnonzero(owner!=source);d,j=cKDTree(P[other]).query(P[ids]);conflict[ids]=(d<.3)&(np.sum(normal[ids]*normal[other[j]],axis=1)<.3)
 reliable&=~conflict
 components=trimesh.graph.connected_components(mesh.face_adjacency,nodes=np.arange(len(F)),min_len=1)
 component_id=np.full(len(F),-1,int);areas=[]
 for j,ids in enumerate(components):component_id[ids]=j;areas.append(float(mesh.area_faces[ids].sum()))
 areas=np.array(areas);head_faces=np.zeros(len(F),bool)
 for source in np.unique(surface['face_source']):
  groups=np.unique(component_id[surface['face_source']==source]);best=groups[np.argmax(areas[groups])];head_faces[component_id==best]=True
 head=head_faces[fi]
 # Robust geometric core trims long appendages without using a shape label.
 for _ in range(2):
  Q=P[head];c=np.median(Q,axis=0);cov=np.cov(Q.T)+np.eye(3)*.02;d=np.einsum('ni,ij,nj->n',P-c,np.linalg.inv(cov),P-c);head=head_faces[fi]&(d<=np.percentile(d[head],97))
 return dict(P=P,face=fi,bary=bary,owner=owner,normal=normal,curvature=curvature,local_noise_mm=noise,reliable_inward=reliable,source_conflict=conflict,head=head,face_component=component_id,component_area_mm2=areas,area_weight=np.full(len(P),mesh.area/len(P)),total_area_mm2=np.array(mesh.area),probe=P-cfg['probe_distance_mm']*normal)


def estimate_base(folder,features,cameras,cfg):
 bg=[np.load(folder/(label+'_BACKGROUND.npz'))['P'] for label in ['A','B']];P=np.concatenate(bg);center=np.median(features['P'][features['head']],axis=0)
 plane,ids,fraction=fit_plane(P,center);rows=[]
 for label,points in zip(['A','B'],bg):
  p,ii,frac=fit_plane(points,center);rows.append(dict(source=label,plane=p,inlier_fraction=frac,N=len(points)))
 fallback=plane is None
 if plane is not None:
  if np.median(cameras[:,:3,3]@plane[:3]+plane[3])<0:plane=-plane
  fallback=np.percentile(features['P']@plane[:3]+plane[3],80)<.1
 if fallback:
  n=np.mean(features['normal'][features['head']],axis=0);n/=np.linalg.norm(n)
  plane=np.r_[n,-np.percentile(features['P']@n,3)+cfg['weak_base_margin_mm']];ids=np.array([],int)
 angles=[];offsets=[]
 for r in rows:
  if r['plane'] is not None:
   _,angle,offset=plane_compare(r['plane'],plane,center);angles.append(angle);offsets.append(offset)
 stable=(not fallback and fraction>=.5 and max(angles,default=180)<=cfg['plane_max_angle_deg'] and max(offsets,default=999)<=cfg['plane_max_offset_mm'])
 residual=abs(P@plane[:3]+plane[3]);height=features['P']@plane[:3]+plane[3]
 return dict(plane=plane,status='SUPPORTED_LOCAL_BACKGROUND' if stable else 'WEAK_BASE_ESTIMATE',weak_fallback=fallback,rule='pooled native background RANSAC (.3 mm); orient toward observing cameras; fallback normal from observed surface and low3% foreground support',background_N=len(P),background_inlier_N=len(ids),inlier_fraction=fraction,background_residual_median_mm=float(np.median(residual)),background_residual_p95_mm=float(np.percentile(residual,95)),normal_uncertainty_deg=max(angles,default=float('nan')),offset_uncertainty_mm=max(offsets,default=float('nan')),individual=rows,input_below_plane_area_fraction=float(np.mean(height<-.15)),support_bounds_mm=[P.min(0),P.max(0)],GT_used=False)


def load_fit(folder,cfg):
 frames=read(folder/'FRAMES.json');cad_index=read(folder/'CAD_INDEX.json');views=[];rays=[];target=[];known=[];ringdepth=[]
 for f in frames:
  if f['role']!='FIT':continue
  assert sha(f['Mask'])==f['Mask_sha256'];labels=cv2.imread(f['Mask'],0);assert labels is not None
  K=np.array(f['K']);C=np.array(f['C']);cad=dict(np.load(folder/cad_index[f['case']]))
  ring=ray_map(cad['V'],cad['F'],K,C,labels.shape);unknown=(cv2.dilate((labels==2).astype(np.uint8),np.ones((7,7),np.uint8))>0)|(labels>2)
  stride=cfg['fit_grid_stride'];yy,xx=np.mgrid[0:labels.shape[0]:stride,0:labels.shape[1]:stride];uv=np.c_[xx.ravel(),yy.ravel()]
  D=(np.c_[uv,np.ones(len(uv))]@np.linalg.inv(K).T)@C[:3,:3].T
  rays.append(np.c_[np.broadcast_to(C[:3,3],D.shape),D]);target.append((labels[yy,xx]==1).ravel());known.append((~unknown[yy,xx]).ravel());ringdepth.append(ring['z'][yy,xx].ravel())
  views.append(dict(frame=f,labels=labels,unknown=unknown,ring=ring,cad=cad))
 return dict(views=views,rays=np.concatenate(rays),target=np.concatenate(target),known=np.concatenate(known),ring_depth=np.concatenate(ringdepth))


def ellipsoid_probability(p,Q0,rays,plane,ring_depth):
 c,Q,a=decode(p,Q0);O=(rays[:,:3]-c)@Q/a;D=rays[:,3:]@Q/a;den=np.sum(D*D,axis=1);t=-np.sum(O*D,axis=1)/den
 n=plane[:3];h=rays[:,:3]@n+plane[3];v=rays[:,3:]@n;cross=-h/np.where(abs(v)>1e-12,v,1e-12)
 lo=np.maximum(0,np.where(v>1e-12,cross,0));hi=np.minimum(ring_depth-.01,np.where(v< -1e-12,cross,np.inf));valid=(hi>lo)&~((abs(v)<1e-12)&(h<0))
 tt=np.minimum(np.maximum(t,lo),np.maximum(lo,hi));rho=np.linalg.norm(O+D*tt[:,None],axis=1)
 return expit(-(rho-1)*a.min()/.15)*valid


def mask_weights(target,known,background_weight):
 return np.where(target,1.,background_weight)*known/max(1,int((target&known).sum()))


def fit_body(features,base,fit,cfg,extra_residual=None,start_parameters=None):
 P=features['P'];head=features['head'];ids=np.flatnonzero(head);ids=ids[np.linspace(0,len(ids)-1,min(cfg['fit_samples'],len(ids))).astype(int)]
 points=P[ids];normal=features['normal'][ids];reliable=features['reliable_inward'][ids];probe=features['probe'][ids];plane=np.array(base['plane'])
 p0,Q0=initial_parameters(points);outward=np.mean(normal,axis=0);outward/=np.linalg.norm(outward);p0[:3]-=.25*outward
 local=(points-p0[:3])@Q0;axes=np.maximum(np.percentile(abs(local),97,axis=0)*1.08,.3);p0[6:]=np.log(axes)
 scale=float(np.linalg.norm(np.ptp(points,axis=0)));lo=np.r_[p0[:3]-.55*scale,[-.9]*3,np.log(np.maximum(axes*.25,.12))];hi=np.r_[p0[:3]+.55*scale,[.9]*3,np.log(np.maximum(axes*3.,scale*.6))]
 known=fit['known'];target=fit['target'];fw=mask_weights(target,known,cfg['background_weight'])
 ringpoints=np.concatenate([v['cad']['V'][::max(1,len(v['cad']['V'])//160)] for v in fit['views']]);unit=np.asarray(trimesh.creation.icosphere(subdivisions=2).vertices)
 def residual(p):
  c,Q,a=decode(p,Q0);meta=dict(family='ellipsoid',Q0=Q0);s=signed_body(points,p,meta);si=signed_body(probe,p,meta)
  containment=np.maximum(0,s-cfg['contain_tolerance_mm'])/.15
  inward=np.maximum(0,si)/.15*reliable
  surface=np.clip(s,-2,2)/cfg['surface_sigma_mm']
  prob=ellipsoid_probability(p,Q0,fit['rays'],plane,fit['ring_depth'])
  mask=(prob-target)*np.sqrt(fw*cfg['mask_weight'])
  collision=np.maximum(0,-signed_body(ringpoints,p,meta))/.15
  collision*=((ringpoints@plane[:3]+plane[3])>0)
  gradient=((points-c)@Q/(a*a))@Q.T;gradient/=np.maximum(np.linalg.norm(gradient,axis=1,keepdims=True),1e-12)
  agreement=(1-np.sum(gradient*normal,axis=1))*reliable
  extent=np.linalg.norm(a*(Q.T@plane[:3]));height=c@plane[:3]+plane[3]
  contact=np.array([0.0,max(0,-height-extent+.05)])/.2
  inflation=np.maximum(0,p[6:]-p0[6:])*np.sqrt(cfg['inflation_weight'])
  return np.r_[containment*np.sqrt(cfg['contain_weight']/len(points)),inward*np.sqrt(cfg['inward_weight']/max(1,reliable.sum())),surface*np.sqrt(cfg['surface_weight']/len(points)),agreement*np.sqrt(cfg['normal_weight']/max(1,reliable.sum())),mask,collision*np.sqrt(cfg['ring_weight']/len(collision)),contact,inflation,extra_residual(p,Q0) if extra_residual is not None else np.empty(0)]
 records=[];solutions=[]
 for j in range(cfg['body_starts']):
  p=(p0 if start_parameters is None else np.asarray(start_parameters)).copy()
  if j:p[6:]+=np.log(1.35);p[:3]-=.2*outward
  initial=float(np.sum(residual(p)**2));result=least_squares(residual,np.clip(p,lo+1e-8,hi-1e-8),bounds=(lo,hi),max_nfev=cfg['fit_max_nfev'],diff_step=1e-4,ftol=2e-4,xtol=2e-4,gtol=2e-4,x_scale='jac')
  score=float(np.sum(residual(result.x)**2));records.append(dict(start=j,objective_initial=initial,objective_final=score,nfev=result.nfev,success=result.success,message=str(result.message),parameters=result.x))
  solutions.append(result.x)
 best=int(np.argmin([r['objective_final'] for r in records]));p=solutions[best];body=ellipsoid_mesh(p,Q0,plane)
 return body,dict(p=p,Q0=Q0,initial_parameters=p0,starts=records,selected_start=best,head_sample_N=len(points),scale_mm=scale,method='fixed HERO containment + reliable inward occupancy + surface proximity + FIT silhouette/Ring + expansion regularization; no old body')


def projection_metrics(mesh,views):
 rows=[]
 for v in views:
  f=v['frame'];labels=v['labels'];r=ray_map(mesh['V'],mesh.get('F_solid',mesh['F']),np.array(f['K']),np.array(f['C']),labels.shape)
  ring=v['ring'];vis=r['valid']&(r['z']<ring['z']-.01);known=~v['unknown'];fg=(labels==1)&known;bg=(labels==0)&known
  rows.append(dict(frame=f['case']+'/'+f['id'],role=f['role'],foreground_N=int(fg.sum()),covered_foreground_N=int((vis&fg).sum()),known_background_N=int(bg.sum()),background_outside_N=int((vis&bg).sum()),ring_occluded_N=int((r['valid']&~vis&ring['valid']).sum()),unknown_visible_N=int((vis&~known).sum()),visible_N=int(vis.sum())))
 total={k:sum(r[k] for r in rows) for k in rows[0] if k.endswith('_N')};total['foreground_coverage']=total['covered_foreground_N']/max(1,total['foreground_N']);total['background_per_foreground']=total['background_outside_N']/max(1,total['foreground_N'])
 return dict(total=total,frames=rows)
