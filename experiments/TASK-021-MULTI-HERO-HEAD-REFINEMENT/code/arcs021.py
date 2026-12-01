"""FIT-selected real head arcs; shared by both rows, never supervise inferred Q."""
from common021 import *
from fit019 import ellipsoid_probability
from ring_first_3d.contour_guided.correspondence import target_boundary
from scipy.spatial import cKDTree
import cv2

dn=dict(np=np,decode=decode)
definitions('src/ring_first_3d/mainline/lineage/experiments/TASK-E4-A1-COARSE-BODY-001/code/models.py',['quadratic_interval','first_depth'],dn)
first_depth=dn['first_depth']

def at(a,uv,default=255):
 xy=np.rint(uv).astype(int);ok=(xy[:,0]>=0)&(xy[:,0]<a.shape[1])&(xy[:,1]>=0)&(xy[:,1]<a.shape[0]);v=np.full(len(xy),default,dtype=a.dtype);v[ok]=a[xy[ok,1],xy[ok,0]];return v

def real_arcs(frame,labels):
 assert sha(frame['curves'])==frame['curves_sha256']
 d=dict(np.load(frame['curves']));uv,n,known=target_boundary(labels,max_samples=100000)
 if not len(uv):return dict(uv=uv,normal=n,Q=d['Q'],suspected=np.empty((0,2))),dict(real_arc_N=0)
 dp=cKDTree(d['P']).query(uv)[0] if len(d['P']) else np.full(len(uv),np.inf)
 dc=cKDTree(d['selected_curve']).query(uv)[0]
 genuine=(dp<=2)&known&(at(labels,uv-2*n)==1)&(at(labels,uv+2*n)==0)
 keep=genuine&(dc<=4)
 return dict(uv=uv[keep],normal=n[keep],Q=d['Q'],suspected=uv[genuine&(dc>4)],unknown=uv[~known]),dict(real_arc_N=int(keep.sum()),observed_P_N=len(d['P']),inferred_Q_N=len(d['Q']),suspected_stalk_or_nonhead_N=int((genuine&(dc>4)).sum()),Ring_unknown_N=int((~known).sum()),inferred_Q_weight=0.)

def rays(uv,f):
 C=np.array(f['C']);K=np.array(f['K']);D=(np.c_[uv,np.ones(len(uv))]@np.linalg.inv(K).T)@C[:3,:3].T;return np.c_[np.broadcast_to(C[:3,3],D.shape),D]

def select(folder,views,headcenter):
 dest=folder/'arcs';dest.mkdir(exist_ok=False);rows=[];arrays=[];sources=read(folder/'registration/SELECTED.json');parents=set(sum([list(map(tuple,s['parents'])) for s in sources],[]));targets={(s['video'],s['target_raw']) for s in sources}
 for i,v in enumerate(views):
  f=v['frame'];assert f['role']=='FIT';a,r=real_arcs(f,v['labels']);assert sha(f['RGB'])==f['RGB_sha256'];rgb=cv2.imread(f['RGB'],0);sharp=float(cv2.Laplacian(rgb,cv2.CV_64F).var());raw=int(f['id'].split('_')[-1]);key=(f['case'],raw)
  r.update(frame=f['case']+'/'+f['id'],original_frame_ID=f['original_frame_ID'],DXY_frozen=f['DXY_frozen'],DXY_algorithm=f['DXY_algorithm'],is_HERO_target=key in targets,is_HERO_parent=key in parents,sharpness=sharp,eligible=r['real_arc_N']>=24,selected=False,view_index=i,curves_sha256=f['curves_sha256'],RGB_sha256=f['RGB_sha256']);rows.append(r);arrays.append(a)
 centers=np.array([v['frame']['C'] for v in views])[:,:3,3];angles=ray_angles(centers,headcenter);eligible=[i for i,r in enumerate(rows) if r['eligible']]
 selected=[]
 if eligible:
  selected=[max(eligible,key=lambda i:(rows[i]['real_arc_N'],rows[i]['sharpness']))]
  while len(selected)<min(5,len(eligible)):
   remain=[i for i in eligible if i not in selected];best=max(remain,key=lambda i:(angles[i,selected].min(),rows[i]['real_arc_N'],rows[i]['sharpness']))
   if len(selected)>=3 and angles[best,selected].min()<7.5:break
   selected.append(best)
 # Connected components of near directions get a common total weight of one.
 groups=[]
 for i in selected:
  touches=[g for g in groups if any(angles[i,j]<7.5 for j in g)]
  merged=[i]+sum(touches,[]);groups=[g for g in groups if g not in touches]+[merged]
 for i in selected:
  rows[i].update(selected=True,direction_weight=1/next(len(g) for g in groups if i in g));np.savez_compressed(dest/('%02d.npz'%i),**arrays[i])
 result=dict(rows=rows,selected_indices=selected,all_ray_angles_deg=angles,selected_ray_angles_deg=angles[np.ix_(selected,selected)],all_max_angle_deg=float(angles.max()),selected_max_angle_deg=float(angles[np.ix_(selected,selected)].max()) if selected else None,direction_clusters=groups,reference_center_mm=headcenter,frame_policy='max observed arc then greedy max-min angle; 3-5, near directions merged at 7.5deg; same rows',arc_policy='P within2px segmentation and boundary within4px selected_curve; normal +/-2px foreground/background; Q weight0')
 save(dest/'SELECTION.json',result);return result

def extra_objective(folder,views,surface,plane,selection,row):
 packs=[];depth_records=[];sc=scene(surface['V'],surface['F'])
 for i in selection['selected_indices']:
  v=views[i];f=v['frame'];a=dict(np.load(folder/'arcs'/('%02d.npz'%i)));ids=np.linspace(0,len(a['uv'])-1,min(96,len(a['uv'])),dtype=int);uv=a['uv'][ids];n=a['normal'][ids];points=np.concatenate([uv,uv-2*n,uv+2*n]);rr=rays(points,f);rd=at(v['ring']['z'],points,default=np.inf);weight=selection['rows'][i]['direction_weight'];target=np.r_[np.full(len(uv),.5),np.full(len(uv),.95),np.full(len(uv),.05)]
  inner=uv-4*n;ir=rays(inner,f);z,_,_=geo.cast(sc,inner,np.array(f['K']),np.array(f['C']));valid=np.isfinite(z)&(z<at(v['ring']['z'],inner,np.inf)-.01)&(at(v['labels'],inner)==1)
  ir=ir[valid];z=z[valid];P=ir[:,:3]+ir[:,3:]*z[:,None];packs.append((rr,rd,target,weight,ir,z,P));depth_records.append(dict(frame=selection['rows'][i]['frame'],arc_loss_N=len(uv),local_HERO_depth_N=len(z),direction_weight=weight))
 save(folder/'arcs'/('DEPTH_'+row+'.json'),depth_records)
 def residual(p,Q0):
  out=[]
  for rr,rd,target,weight,ir,z,P in packs:
   prob=ellipsoid_probability(p,Q0,rr,plane,rd);out.append((prob-target)*np.sqrt(8*weight/max(1,len(target))))
   if len(z):
    zp=first_depth(p,Q0,'ellipsoid',ir);hit=np.isfinite(zp);d=np.zeros(len(z));d[hit]=np.maximum(0,abs(zp[hit]-z[hit])-.3)/.3
    # Misses retain a finite support distance and useful gradient, never become zero evidence.
    d[~hit]=np.maximum(0,signed_body(P[~hit],p,dict(family='ellipsoid',Q0=Q0)))/.3+1
    out.append(np.clip(d,0,20)*np.sqrt(4*weight/len(z)))
  return np.concatenate(out) if out else np.empty(0)
 return residual
