"""File-free, scale-one shape evaluator; caller must freeze predictions first.

Inputs are already identity/unit/cap-verified arrays. This module does not locate
or read any GT files. Material-domain shape scores and explicitly comparable
closed-solid volume scores are separate. No video/Ring absolute-pose claim.
"""
import itertools
import numpy as np
import trimesh
import open3d as o3d


def cube_rotations():
 out=[]
 for perm in itertools.permutations(range(3)):
  for signs in itertools.product((-1.,1.),repeat=3):
   R=np.eye(3)[:,perm]*np.array(signs)[None,:]
   if np.linalg.det(R)>.5:out.append(R)
 return out

def _sample(V,F,n,seed):
 V=np.asarray(V,float);F=np.asarray(F,int);tri=V[F]
 area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)/2
 if not np.isfinite(tri).all() or area.sum()<=0:raise ValueError('INVALID_SURFACE')
 rng=np.random.default_rng(seed);ids=rng.choice(len(F),size=n,p=area/area.sum());u=rng.random((n,2));su=np.sqrt(u[:,0]);bary=np.c_[1-su,su*(1-u[:,1]),su*u[:,1]]
 return (tri[ids]*bary[:,:,None]).sum(1)

def _scene(V,F):
 m=o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(np.asarray(V,float)),o3d.utility.Vector3iVector(np.asarray(F,int)))
 sc=o3d.t.geometry.RaycastingScene(nthreads=1);sc.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(m));return sc

def _closest(scene,P):return scene.compute_closest_points(o3d.core.Tensor(np.asarray(P,np.float32)),nthreads=1)['points'].numpy().astype(float)

def _basis(P):
 center=P.mean(0);_,_,vh=np.linalg.svd(P-center,full_matrices=False);B=vh.T
 if np.linalg.det(B)<0:B[:,-1]*=-1
 return center,B

def _rigid(A,B):
 a=A.mean(0);b=B.mean(0);U,_,VH=np.linalg.svd((A-a).T@(B-b));D=np.eye(3);D[-1,-1]=np.linalg.det(VH.T@U.T);R=VH.T@D@U.T
 T=np.eye(4);T[:3,:3]=R;T[:3,3]=b-R@a;return T

def _domains(pred,gt):
 return np.asarray(pred['V'],float),np.asarray(pred['F'],int),np.asarray(gt['V'],float),np.asarray(gt.get('F_material',gt['F']),int)

def align_shape(pred,gt,*,samples=6000,iterations=60,seed=5005):
 """24 equal-budget PCA/cube starts; symmetric true-triangle closest ICP."""
 V,F,G,H=_domains(pred,gt);P=_sample(V,F,samples,seed);Q=_sample(G,H,samples,seed+1);ps=_scene(V,F);gs=_scene(G,H);cp,Bp=_basis(P);cq,Bq=_basis(Q)
 rows=[];best=None
 for start,cube in enumerate(cube_rotations()):
  R=Bq@cube@Bp.T;T=np.eye(4);T[:3,:3]=R;T[:3,3]=cq-R@cp
  for step in range(iterations):
   R=T[:3,:3];t=T[:3,3];Pw=P@R.T+t;nearG=_closest(gs,Pw);nearP=_closest(ps,(Q-t)@R)@R.T+t
   update=_rigid(np.r_[Pw,nearP],np.r_[nearG,Q]);T=update@T
   if np.linalg.norm(update[:3,:3]-np.eye(3))+np.linalg.norm(update[:3,3])<1e-7:break
  R=T[:3,:3];t=T[:3,3];Pw=P@R.T+t;da=np.linalg.norm(Pw-_closest(gs,Pw),axis=1);Ql=(Q-t)@R;db=np.linalg.norm(Ql-_closest(ps,Ql),axis=1);score=float((np.mean(da**2)+np.mean(db**2))/2)
  rows.append(dict(start=start,iterations=step+1,symmetric_MSE_mm2=score,T=T.tolist(),scale=1.))
  if best is None or score<best[0]:best=(score,T.copy(),start)
 T=best[1];assert np.allclose(T[:3,:3].T@T[:3,:3],np.eye(3),atol=1e-8) and abs(np.linalg.det(T[:3,:3])-1)<1e-8
 return T,dict(method='symmetric_point_to_true_triangle_rigid_ICP',scale=1.,starts=24,samples_per_surface=samples,max_iterations=iterations,seed=seed,selected_start=best[2],selection='lowest symmetric sampled point-to-triangle MSE; identical method for all states',candidates=rows)

def _distance_summary(d):
 return dict(N=len(d),median_mm=float(np.median(d)),mean_mm=float(np.mean(d)),p95_mm=float(np.percentile(d,95)),max_mm=float(np.max(d)))

def _volume(pred,gt,T,comparable):
 if not comparable:return dict(status='NOT_EVALUABLE_CAP_SEMANTICS',reason='Caller did not verify comparable cap/solid definitions')
 P=np.asarray(pred['V'])@T[:3,:3].T+T[:3,3];Q=np.asarray(gt['V']);PF=np.asarray(pred.get('F_solid',pred['F']));QF=np.asarray(gt['F']);pm=trimesh.Trimesh(P,PF,process=False);gm=trimesh.Trimesh(Q,QF,process=False)
 if not pm.is_watertight or not gm.is_watertight:return dict(status='NOT_EVALUABLE_OPEN_SOLID',prediction_watertight=bool(pm.is_watertight),GT_watertight=bool(gm.is_watertight))
 validity={};reasons=[]
 for name,V,F,m in [('PREDICTION',P,PF,pm),('GT',Q,QF,gm)]:
  mesh=o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(V),o3d.utility.Vector3iVector(F));pairs=np.asarray(mesh.get_self_intersecting_triangles()).reshape(-1,2)
  nonadjacent=sum(not np.intersect1d(F[a],F[b]).size for a,b in pairs)
  validity[name]=dict(watertight=True,winding_consistent=bool(m.is_winding_consistent),self_intersection_pairs_N=int(nonadjacent),self_intersection_engine='Open3D actual nonadjacent triangles')
  if not m.is_winding_consistent:reasons.append(name+'_WINDING_INCONSISTENT')
  if nonadjacent:reasons.append(name+'_SELF_INTERSECTION')
 if reasons:return dict(status='NOT_EVALUABLE_INVALID_SOLID',reasons=reasons,validity=validity)
 vp=abs(float(pm.volume));vg=abs(float(gm.volume));out=dict(status='EVALUABLE',pred_volume_mm3=vp,GT_volume_mm3=vg,volume_ratio=vp/vg if vg else None,abs_volume_error_mm3=abs(vp-vg),validity=validity)
 # A GT-only voxel domain is fixed across all states/methods. No clipping is hidden.
 lo=Q.min(0);hi=Q.max(0);padding=(hi-lo).max()*.5;lo=lo-padding;hi=hi+padding
 if np.any(P<lo-1e-8) or np.any(P>hi+1e-8):return dict(out,IoU_status='NOT_EVALUABLE_PRED_OUTSIDE_FIXED_GT_DOMAIN',IoU_32cube=None)
 axes=[lo[i]+(np.arange(32)+.5)*(hi[i]-lo[i])/32 for i in range(3)];X=np.stack(np.meshgrid(*axes,indexing='ij'),axis=-1).reshape(-1,3).astype(np.float32);xp=o3d.core.Tensor(X)
 a=_scene(P,PF).compute_occupancy(xp,nthreads=1,nsamples=3).numpy()>.5;b=_scene(Q,QF).compute_occupancy(xp,nthreads=1,nsamples=3).numpy()>.5
 return dict(out,IoU_status='EVALUABLE_COARSE_32_CUBE',IoU_32cube=float((a&b).sum()/max(1,(a|b).sum())),voxel_N=len(X),voxel_size_mm=((hi-lo)/32).tolist(),voxel_bounds_mm=[lo.tolist(),hi.tolist()],voxel_union_N=int((a|b).sum()))

def shape_metrics(pred,gt,T,*,samples=6000,seed=5005,volume_comparable=False):
 V,F,G,H=_domains(pred,gt);T=np.asarray(T,float);R=T[:3,:3];t=T[:3,3]
 if T.shape!=(4,4) or not np.allclose(R.T@R,np.eye(3),atol=1e-7) or abs(np.linalg.det(R)-1)>1e-7:raise ValueError('EVALUATION_TRANSFORM_MUST_BE_SE3_SCALE_ONE')
 P=_sample(V,F,samples,seed)@R.T+t;Q=_sample(G,H,samples,seed+1);da=np.linalg.norm(P-_closest(_scene(G,H),P),axis=1);Ql=(Q-t)@R;db=np.linalg.norm(Ql-_closest(_scene(V,F),Ql),axis=1);both=np.r_[da,db]
 scores={}
 for threshold in (.25,.5,1.):
  precision=float(np.mean(da<=threshold));coverage=float(np.mean(db<=threshold));scores[str(threshold)]=dict(threshold_mm=threshold,prediction_precision=precision,GT_coverage=coverage,F_score=2*precision*coverage/(precision+coverage) if precision+coverage else 0.)
 return dict(pred_to_GT=_distance_summary(da),GT_to_pred=_distance_summary(db),symmetric_median_mm=float(np.median(both)),symmetric_p95_mm=float(np.percentile(both,95)),symmetric_mean_mm=float(np.mean(both)),thresholds=scores,volume=_volume(pred,gt,T,volume_comparable),units='mm',scale=1.,shape_domain='prediction material F versus GT F_material if supplied, otherwise GT F; no inferred prediction cap in shape distance',pose_scope='rigid-aligned shape only, not absolute video/Ring/body pose',sampling=dict(kind='uniform triangle area',N_each=samples,seed=seed,missing_surfaces='GT-to-pred distances keep full supplied GT denominator'))

def evaluate_shape(pred,gt,*,fixed_P0_T=None,volume_comparable=False,samples=6000,iterations=60,seed=5005):
 T,alignment=align_shape(pred,gt,samples=samples,iterations=iterations,seed=seed)
 result=dict(T=T,alignment=alignment,independent=shape_metrics(pred,gt,T,samples=samples,seed=seed,volume_comparable=volume_comparable),fixed_P0=None)
 if fixed_P0_T is not None:result['fixed_P0']=dict(T=np.asarray(fixed_P0_T),metrics=shape_metrics(pred,gt,fixed_P0_T,samples=samples,seed=seed,volume_comparable=volume_comparable))
 return result
