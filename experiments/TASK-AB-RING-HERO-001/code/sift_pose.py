"""TASK 1B: RGB-only incremental calibrated SfM, frozen frames and candidate graph.

Reuses native.rgb.features/mutual. No masks, Ring geometry, frozen poses or HERO
enter the solver. Frozen A-video baseline is read only after the unscaled solve.
"""
from __future__ import annotations
import argparse, hashlib, importlib.util, json, os, sys, traceback
from pathlib import Path
import cv2
import numpy as np
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix
from scipy.spatial.transform import Rotation
ROOT=Path(__file__).resolve().parents[3]
TASK=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from ring_first_3d.mainline.native import rgb as existing_rgb
WS=Path('/home/liu/ring_first_3d_workspace')
HIST=WS/'runs/v6_r1_full_b_001/HIST'
M4=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-R1-M4-002/experiments/TASK-V6-R1-M4-REGISTRATION-MAINLINE-002/runs/FULL_001/groups')
CONFIG=dict(seed=20261020,features=6000,ratio=.72,essential_ransac_px=1.5,
            probability=.999,min_seed_inliers=15,min_seed_positive_fraction=.6,
            min_parallax_deg=.5,pnp_min_inliers=12,pnp_reprojection_px=3.,
            pnp_iterations=1000,positive_fraction=.95,median_reprojection_px=3.,
            p95_reprojection_px=6.,triangulation_max_px=6.,BA_max_tracks=500,
            BA_max_nfev=60,BA_loss='soft_l1',BA_f_scale=1.,holdout_modulo=5,
            anchor_policy='earliest and latest selected A-video frames excluding target B; never replace missing anchors',
            seed_policy='first geometrically valid edge in frozen candidate order; no reordering',
            rgb_only=True,mask_input=False,ring_input=False,hero_input=False)

def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def clean(x):
 if isinstance(x,dict):return {str(k):clean(v) for k,v in x.items()}
 if isinstance(x,(list,tuple)):return [clean(v) for v in x]
 if isinstance(x,np.ndarray):return clean(x.tolist())
 if isinstance(x,np.generic):return clean(x.item())
 if isinstance(x,float) and not np.isfinite(x):return None
 return x

def save(p,x):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(clean(x),indent=2,ensure_ascii=False,allow_nan=False)+'\n')

def project(X,C,K):
 p=(np.asarray(X)-C[:3,3])@C[:3,:3];q=p@K.T
 return q[:,:2]/np.where(abs(q[:,2:])>1e-12,q[:,2:],1e-12),p[:,2]

def triangulate(xy,C,K):
 mats=[K@np.linalg.inv(c)[:3] for c in C];A=[]
 for uv,P in zip(xy,mats):A.extend([uv[0]*P[2]-P[0],uv[1]*P[2]-P[1]])
 _,_,v=np.linalg.svd(A);h=v[-1]
 return h[:3]/h[3] if abs(h[3])>1e-12 else np.full(3,np.nan)

def essential_pose(a,b,K):
 out=dict(status='INSUFFICIENT_MATCHES',pose=None,inliers=0,mask=np.zeros(len(a),bool))
 if len(a)<8:return out
 cv2.setRNGSeed(CONFIG['seed'])
 E,mask=cv2.findEssentialMat(a,b,K,method=cv2.RANSAC,prob=CONFIG['probability'],threshold=CONFIG['essential_ransac_px'])
 if E is None or mask is None:return dict(out,status='ESSENTIAL_FAILED')
 E=E[:3];initial=int(mask.sum());n,R,t,m=cv2.recoverPose(E,a,b,K,mask=mask.copy());C=np.eye(4);C[:3,:3]=R.T;C[:3,3]=-R.T@t.ravel()
 ii=np.flatnonzero(m.ravel()>0);out.update(inliers=int(n),essential_inliers=initial,positive_fraction=float(n/max(initial,1)),mask=m.ravel()>0,E=E)
 if len(ii):
  X=np.array([triangulate([a[k],b[k]],[np.eye(4),C],K) for k in ii]);r0=X/np.linalg.norm(X,axis=1)[:,None];r1=X-C[:3,3];r1/=np.linalg.norm(r1,axis=1)[:,None]
  par=np.degrees(np.arccos(np.clip((r0*r1).sum(1),-1,1)));errs=np.r_[np.linalg.norm(project(X,np.eye(4),K)[0]-a[ii],axis=1),np.linalg.norm(project(X,C,K)[0]-b[ii],axis=1)]
  out.update(parallax_median_deg=float(np.median(par)),median_px=float(np.median(errs)),p95_px=float(np.quantile(errs,.95)))
 passed=n>=CONFIG['min_seed_inliers'] and out['positive_fraction']>=CONFIG['min_seed_positive_fraction'] and out.get('parallax_median_deg',0)>=CONFIG['min_parallax_deg'] and out.get('p95_px',1000)<=CONFIG['p95_reprojection_px']
 out.update(status='PASS' if passed else 'SEED_GEOMETRY_FAILED',pose=C if passed else None)
 return out

def metric_scale(C,a,anchors,baseline):
 distance=np.linalg.norm(C[anchors[0],:3,3]-C[anchors[1],:3,3])
 if not np.isfinite(distance) or distance<=1e-8:raise ValueError('UNIDENTIFIABLE_SCALE_BASELINE')
 scale=baseline/distance;local=np.einsum('ij,njk->nik',np.linalg.inv(C[a]),C);local[:,:3,3]*=scale
 return local,float(scale)

def inventory(case):
 historical=read(ROOT/'experiments/TASK-AB-FROZEN-HERO-REPROJECTION-001/metrics/RESULTS.json')
 frozen=next(x for x in historical if x['case']==case);videos=list(dict.fromkeys([frozen['A_video'],frozen['B_video']]))
 frames=[];edges=[];hashes={};mapping={};camera_paths={};frozen_camera_map={}
 for video in videos:
  run=HIST/video;pool=run/'ORIGINAL_VIEW_POOL.json';pairs=run/'observations/FULL_pairs005.npz';ledger=run/'inputs/ledger005.json';primary=run/'predictions/local005_primary.json'
  for p in [pool,pairs,ledger,primary,run/'config.json',run/'FRONTEND_KERNELS.json']:hashes[str(p)]=sha(p)
  rows=read(pool);assert [int(r['raw_frame']) for r in rows]==sorted(int(r['raw_frame']) for r in rows), 'FRAME_ORDER_DRIFT';off=len(frames)
  for row in rows:
   rgb=Path(row['RGB_path']);assert sha(rgb)==row['RGB_SHA256'],rgb
   record=dict(video=video,raw_frame=row['raw_frame'],id=row['id'],RGB_path=str(rgb),RGB_sha256=sha(rgb),K=row['K'],source_manifest=str(pool),role='original_full_localization_pool')
   mapping[video,int(row['raw_frame'])]=len(frames);frames.append(record)
  ij=np.load(pairs)['ij'];edges.extend(dict(i=int(i)+off,j=int(j)+off,source=str(pairs),kind='within_video') for i,j in ij)
  cam=run/'predictions'/('local005_camera_'+str(read(primary)['primary_version'])+'.npz');hashes[str(cam)]=sha(cam);camera_paths[video]=str(cam)
  pack=np.load(cam);localrows=read(ledger)
  for j,r in enumerate(localrows):frozen_camera_map[video,int(r['raw_frame'])]=pack['c2w'][j]
 if len(videos)>1:
  group=frozen['A_video'].rsplit('_',1)[0];mdir=M4/group;mf=mdir/'FRAMES.json';mp=mdir/'tracks/observations/pairs005.npz';hashes[str(mf)]=sha(mf);hashes[str(mp)]=sha(mp)
  mframes=read(mf);mi=np.load(mp)['ij'];seen={(e['i'],e['j']) for e in edges}
  for i,j in mi:
   u,v=mframes[int(i)],mframes[int(j)]
   if u['case']==v['case']:continue
   ui=mapping[u['case'],int(u['raw_frame'])];vi=mapping[v['case'],int(v['raw_frame'])]
   if (ui,vi) not in seen:edges.append(dict(i=ui,j=vi,source=str(mp),kind='cross_video'));seen.add((ui,vi))
 assert all(np.array_equal(np.asarray(f['K']),np.asarray(frames[0]['K'])) for f in frames), 'K_NOT_FIXED'
 a=mapping[frozen['A_video'],frozen['A_raw']];b=mapping[frozen['B_video'],frozen['B_raw']]
 candidates=[i for i,r in enumerate(frames) if r['video']==frozen['A_video'] and i!=b]
 anchors=[candidates[0],candidates[-1]]
 anchor_poses=[frozen_camera_map.get((frames[i]['video'],frames[i]['raw_frame'])) for i in anchors]
 baseline=None if any(c is None for c in anchor_poses) else float(np.linalg.norm(anchor_poses[0][:3,3]-anchor_poses[1][:3,3]))
 return dict(case=case,frames=frames,candidate_edges=edges,hashes=hashes,A=a,B=b,scale_anchor_indices=anchors,scale_baseline_mm=baseline,scale_camera_sources=camera_paths,
  selected_pair=frozen,config=CONFIG,coordinate_convention='OpenCV x-right y-down z-forward; c2w; unscaled solver then one A-video scale',
  candidate_policy='R1 FULL_pairs005 original matching graph before Ring component restriction; cross-video only exact M4 saved candidate pairs',
  differences=['Ring-first already uses RGB SIFT, masked to exclude Ring/highlight/border and requiring label category equality.', 'RGB-only SIFT receives RGB and zero labels; no ring or tissue masks and no category filtering.', 'Ring-constrained initialization/residual and metric temporal priors removed; fixed K, .72 mutual matching, soft_l1 reprojection retained.', 'No new frames or candidate edges; no B pose, HERO or B Mask enters solver.'])

def matching(inv,out):
 frames=inv['frames'];features=[]
 for frame in frames:
  rgb=cv2.cvtColor(cv2.imread(frame['RGB_path']),cv2.COLOR_BGR2RGB)
  features.append(existing_rgb.features(rgb,np.zeros(rgb.shape[:2],np.uint8)))
 offsets=np.r_[0,np.cumsum([len(x['xy']) for x in features])];par=np.arange(offsets[-1]);members={i:{int(np.searchsorted(offsets,i,side='right')-1)} for i in range(offsets[-1])}
 def find(i):
  while par[i]!=i:par[i]=par[par[i]];i=par[i]
  return i
 diagnostics=[];packs={};seed=None
 for ei,edge in enumerate(inv['candidate_edges']):
  i,j=edge['i'],edge['j'];mm=existing_rgb.mutual(features[i]['des'],features[j]['des']);ids=np.array([[m[0],m[1]] for m in mm],int).reshape(-1,2)
  p=features[i]['xy'][ids[:,0]];q=features[j]['xy'][ids[:,1]]
  ep=essential_pose(p,q,np.asarray(frames[i]['K']));valid=np.zeros(len(mm),bool)
  if len(mm)>=8:
   cv2.setRNGSeed(CONFIG['seed']);F,mask=cv2.findFundamentalMat(p,q,cv2.FM_RANSAC,CONFIG['essential_ransac_px'],CONFIG['probability'])
   if F is not None and F.shape==(3,3) and mask is not None:valid=mask.ravel()>0
  accepted=[]
  for k in np.flatnonzero(valid):
   x=find(offsets[i]+ids[k,0]);y=find(offsets[j]+ids[k,1])
   if x!=y:
    if members[x]&members[y]:continue
    par[y]=x;members[x]|=members.pop(y)
   accepted.append(k)
  d=dict(edge,index=ei,matches=len(mm),F_inliers=int(valid.sum()),track_consistent=len(accepted),**{k:v for k,v in ep.items() if k not in ['pose','mask','E']})
  diagnostics.append(d);packs[f'edge_{ei}_matches']=ids;packs[f'edge_{ei}_A_uv']=p;packs[f'edge_{ei}_B_uv']=q;packs[f'edge_{ei}_F_inliers']=valid;packs[f'edge_{ei}_E_positive']=ep['mask']
  if edge['kind']=='cross_video':
   packs[f'edge_{ei}_E']=ep.get('E',np.full((3,3),np.nan))
 tracks={}
 for i,f in enumerate(features):
  for k,uv in enumerate(f['xy']):
   root=find(offsets[i]+k)
   if len(members.get(root,set()))>=2:tracks.setdefault(root,{})[i]=uv
 xy=np.full((len(tracks),len(frames),2),np.nan)
 for t,(_,obs) in enumerate(sorted(tracks.items())):
  for i,uv in obs.items():xy[t,i]=uv
 seed=training_seed(xy,diagnostics,np.asarray(frames[0]['K']))
 np.savez_compressed(out/'MATCHES.npz',**packs)
 np.savez_compressed(out/'TRACKS.npz',xy=xy,held=np.arange(len(xy))%CONFIG['holdout_modulo']==0)
 save(out/'EDGES.json',diagnostics)
 return xy,seed,diagnostics,features

def training_seed(xy,diagnostics,K):
 """The modulo-five held split is applied before estimating any seed pose."""
 seed=None;train=np.arange(len(xy))%CONFIG['holdout_modulo']!=0
 for e in diagnostics:
  i,j=e['i'],e['j'];use=train & np.isfinite(xy[:,i,0]) & np.isfinite(xy[:,j,0])
  training=essential_pose(xy[use,i],xy[use,j],K)
  e['training_seed_status']=training['status'];e['training_seed_inliers']=training['inliers']
  if seed is None and training['status']=='PASS':seed=(i,j,training['pose']);e['selected_seed']=True
 return seed

def reconstruct(xy,seed,K):
 n=xy.shape[1];C=np.full((n,4,4),np.nan);points={};events=[];held=np.arange(len(xy))%CONFIG['holdout_modulo']==0
 if seed is None:return C,points,dict(status='NO_VALID_INITIAL_PAIR',events=events)
 i,j,pose=seed;C[i]=np.eye(4);C[j]=pose;train=np.flatnonzero(~held)
 def fill_points():
  posed=np.isfinite(C[:,0,0])
  for t in train:
   if t in points:continue
   obs=np.flatnonzero(posed & np.isfinite(xy[t,:,0]))
   if len(obs)<2:continue
   P=triangulate(xy[t,obs],C[obs],K)
   if not np.isfinite(P).all():continue
   errors=[];positive=[]
   for f in obs:
    uv,z=project(P[None],C[f],K);errors.append(np.linalg.norm(uv[0]-xy[t,f]));positive.append(z[0]>0)
   rays=P-C[obs,:3,3];rays/=np.maximum(np.linalg.norm(rays,axis=1)[:,None],1e-12);angle=np.degrees(np.arccos(np.clip((rays@rays.T).min(),-1,1)))
   if all(positive) and max(errors)<=CONFIG['triangulation_max_px'] and angle>=CONFIG['min_parallax_deg']:points[t]=P
 fill_points()
 for roundid in range(n):
  added=0
  for f in range(n):
   if np.isfinite(C[f,0,0]):continue
   tids=[t for t in points if np.isfinite(xy[t,f,0])]
   if len(tids)<CONFIG['pnp_min_inliers']:continue
   X=np.array([points[t] for t in tids]);uv=xy[tids,f]
   cv2.setRNGSeed(CONFIG['seed']);ok,r,t,ins=cv2.solvePnPRansac(X,uv,K,None,iterationsCount=CONFIG['pnp_iterations'],reprojectionError=CONFIG['pnp_reprojection_px'],confidence=CONFIG['probability'],flags=cv2.SOLVEPNP_EPNP)
   if not ok or ins is None or len(ins)<CONFIG['pnp_min_inliers']:continue
   ins=ins.ravel();r,t=cv2.solvePnPRefineLM(X[ins],uv[ins],K,None,r,t);W=np.eye(4);W[:3,:3]=cv2.Rodrigues(r)[0];W[:3,3]=t.ravel();cand=np.linalg.inv(W);pred,z=project(X[ins],cand,K);err=np.linalg.norm(pred-uv[ins],axis=1)
   if (z>0).mean()<CONFIG['positive_fraction'] or np.median(err)>CONFIG['median_reprojection_px'] or np.quantile(err,.95)>CONFIG['p95_reprojection_px']:continue
   C[f]=cand;added+=1;events.append(dict(round=roundid,frame=f,PnP_inliers=len(ins),median_px=float(np.median(err)),p95_px=float(np.quantile(err,.95))));fill_points()
  if not added:break
 good=np.flatnonzero(np.isfinite(C[:,0,0]));tids=sorted(points,key=lambda t:(-np.isfinite(xy[t,good,0]).sum(),t))[:CONFIG['BA_max_tracks']]
 if len(good)>=3 and len(tids)>=15:C,points,ba=bundle_adjust(C,points,tids,xy,K,i,j)
 else:ba=dict(status='INSUFFICIENT_MULTIVIEW',registered=len(good),points=len(tids))
 return C,points,dict(status='SOLVED' if len(good)>=3 else 'INSUFFICIENT_MULTIVIEW',seed=[i,j],events=events,BA=ba)

def bundle_adjust(C,points,tids,xy,K,root,second):
 cameras=np.flatnonzero(np.isfinite(C[:,0,0]));others=[i for i in cameras if i!=root];lookup={c:i for i,c in enumerate(others)};nc=6*len(others);X=np.array([points[t] for t in tids]);fi=[];pi=[];uv=[]
 for k,t in enumerate(tids):
  for f in cameras:
   if np.isfinite(xy[t,f,0]):fi.append(f);pi.append(k);uv.append(xy[t,f])
 fi=np.array(fi);pi=np.array(pi);uv=np.array(uv);nf=len(fi)
 x0=np.r_[np.concatenate([np.r_[Rotation.from_matrix(C[c,:3,:3]).as_rotvec(),C[c,:3,3]] for c in others]),X.ravel()]
 sp=lil_matrix((3*nf+1,len(x0)),dtype=int)
 for k,(f,p) in enumerate(zip(fi,pi)):
  rows=[2*k,2*k+1,2*nf+k];sp[rows,nc+3*p:nc+3*p+3]=1
  if f!=root:sp[rows,6*lookup[f]:6*lookup[f]+6]=1
 sp[-1,6*lookup[second]+3:6*lookup[second]+6]=1
 baseline=np.linalg.norm(C[second,:3,3]-C[root,:3,3])
 def decode(x):
  cur=C.copy();v=x[:nc].reshape(-1,6);cur[others,:3,:3]=Rotation.from_rotvec(v[:,:3]).as_matrix();cur[others,:3,3]=v[:,3:];return cur,x[nc:].reshape(-1,3)
 def residual(x):
  cur,P=decode(x);pc=np.einsum('ni,nij->nj',P[pi]-cur[fi,:3,3],cur[fi,:3,:3]);q=pc@K.T;den=np.where(abs(q[:,2])>.01,q[:,2],.01);feat=(q[:,:2]/den[:,None]-uv).ravel();positive=10*np.maximum(0,.1-pc[:,2]);gauge=100*(np.linalg.norm(cur[second,:3,3]-cur[root,:3,3])-baseline)
  return np.r_[feat,positive,gauge]
 fit=least_squares(residual,x0,jac_sparsity=sp.tocsr(),loss=CONFIG['BA_loss'],f_scale=CONFIG['BA_f_scale'],max_nfev=CONFIG['BA_max_nfev'],diff_step=1e-5,ftol=1e-5,xtol=1e-5,gtol=1e-5)
 cur,P=decode(fit.x);updated=dict(points);updated.update({t:p for t,p in zip(tids,P)})
 return cur,updated,dict(success=bool(fit.success),nfev=fit.nfev,cost=float(fit.cost),train_points=len(tids),train_observations=nf,metric_priors=False,reference_fixed=root,scale_gauge_baseline=baseline)

def diagnostics(xy,C,points,K):
 rows=[];posed=np.isfinite(C[:,0,0]);held=np.arange(len(xy))%CONFIG['holdout_modulo']==0
 for f in range(xy.shape[1]):
  row=dict(frame=f,registered=bool(posed[f]),held_count=0,held_median_px=None,held_p95_px=None,held_positive_fraction=None)
  if posed[f]:
   errs=[];positive=[]
   for t in np.flatnonzero(held & np.isfinite(xy[:,f,0])):
    obs=np.flatnonzero(posed & np.isfinite(xy[t,:,0]) & (np.arange(len(C))!=f))
    if len(obs)<2:continue
    P=triangulate(xy[t,obs],C[obs],K)
    if not np.isfinite(P).all():continue
    uv,z=project(P[None],C[f],K);errs.append(np.linalg.norm(uv[0]-xy[t,f]));positive.append(z[0]>0)
   if errs:row.update(held_count=len(errs),held_median_px=float(np.median(errs)),held_p95_px=float(np.quantile(errs,.95)),held_positive_fraction=float(np.mean(positive)))
  row['valid']=row['registered'] and row['held_count']>=8 and row['held_median_px']<=CONFIG['median_reprojection_px'] and row['held_p95_px']<=CONFIG['p95_reprojection_px'] and row['held_positive_fraction']>=CONFIG['positive_fraction'];rows.append(row)
 return rows

def graph_components(inv,edges):
 adj=[set() for _ in inv['frames']]
 for e in edges:
  if e['F_inliers']>=8:adj[e['i']].add(e['j']);adj[e['j']].add(e['i'])
 remaining=set(range(len(adj)));out=[]
 while remaining:
  stack=[min(remaining)];seen=set()
  while stack:
   n=stack.pop()
   if n in seen:continue
   seen.add(n);stack.extend(adj[n]-seen)
  remaining-=seen;out.append(sorted(seen))
 return out

def match_figure(inv,edges,features,out):
 from matplotlib import pyplot as plt
 cross=[e for e in edges if e['kind']=='cross_video'];selected=cross if cross else edges
 # Fixed first candidate and strongest count for diagnosis, never solver selection.
 chosen=[selected[0]] if selected else []
 if selected and max(selected,key=lambda x:x['F_inliers'])!=chosen[0]:chosen.append(max(selected,key=lambda x:x['F_inliers']))
 data=np.load(out/'MATCHES.npz')
 fig,axs=plt.subplots(max(1,len(chosen)),1,figsize=(12,4*max(1,len(chosen))),squeeze=False)
 for ax,e in zip(axs[:,0],chosen):
  i,j=e['i'],e['j'];a=cv2.cvtColor(cv2.imread(inv['frames'][i]['RGB_path']),cv2.COLOR_BGR2RGB);b=cv2.cvtColor(cv2.imread(inv['frames'][j]['RGB_path']),cv2.COLOR_BGR2RGB);ax.imshow(np.concatenate([a,b],axis=1));p=data[f"edge_{e['index']}_A_uv"];q=data[f"edge_{e['index']}_B_uv"];mask=data[f"edge_{e['index']}_F_inliers"]
  for k in range(min(len(p),150)):
   col='#33dd66' if mask[k] else '#ff3344';ax.plot([p[k,0],q[k,0]+640],[p[k,1],q[k,1]],c=col,alpha=.5,lw=.5)
  ax.set_title(f"{inv['case']} | {inv['frames'][i]['video'].split('_')[-1]}/{inv['frames'][i]['raw_frame']} -> {inv['frames'][j]['video'].split('_')[-1]}/{inv['frames'][j]['raw_frame']} | matches {e['matches']} F inliers {e['F_inliers']} | {e['status']}",fontsize=9);ax.axis('off')
 fig.tight_layout();fig.savefig(out/'MATCH_DIAGNOSTIC.png',dpi=110);plt.close(fig)

def run(case,freeze_only=False):
 out=TASK/'local_results/poses'/case;out.mkdir(parents=True,exist_ok=True)
 inv=inventory(case);manifest=TASK/'provenance'/('POSE_INPUTS_'+case+'.json')
 if freeze_only:save(manifest,inv);return inv
 assert read(manifest)==clean(inv), 'FROZEN_POSE_INPUT_DRIFT'
 input_sha256=sha(manifest)
 cv2.setNumThreads(2);xy,seed,edges,features=matching(inv,out);K=np.asarray(inv['frames'][0]['K']);C,points,solve=reconstruct(xy,seed,K);checks=diagnostics(xy,C,points,K);components=graph_components(inv,edges)
 np.savez_compressed(out/'RAW_UNSCALED.npz',c2w=C,points=np.array(list(points.values())).reshape(-1,3),point_track_ids=list(points))
 a,b=inv['A'],inv['B'];anchors=inv['scale_anchor_indices'];metric=None;scale=None;reason=None
 if not checks[a]['valid'] or not checks[b]['valid']:reason='A_OR_B_FAILED_HELD_RGB_GEOMETRY_GATE'
 elif inv['scale_baseline_mm'] is None:reason='NO_FROZEN_A_ONLY_SCALE_ANCHOR'
 elif not all(checks[k]['valid'] for k in anchors):reason='FIXED_A_SCALE_ANCHOR_UNSOLVED_OR_INVALID'
 else:metric,scale=metric_scale(C,a,anchors,inv['scale_baseline_mm'])
 if metric is not None:np.savez_compressed(out/'CONDITIONAL_METRIC.npz',c2w=metric,scale_mm_per_unit=scale)
 cross=[e for e in edges if e['kind']=='cross_video'];result=dict(case=case,status='SUCCESS_BORROWED_A_SIDE_SCALE' if metric is not None else 'NOT_EVALUABLE',reason=reason,solver=solve,frame_checks=checks,components=components,A=a,B=b,scale_anchor_indices=anchors,scale_anchor_frames=[inv['frames'][k] for k in anchors],frozen_A_baseline_mm=inv['scale_baseline_mm'],scale_mm_per_unit=scale,B_c2w_in_A_mm=None if metric is None else metric[b],raw_unscaled='RAW_UNSCALED.npz',metric_output=None if metric is None else 'CONDITIONAL_METRIC.npz',cross_video_candidates=len(cross),cross_video_F_inliers=sum(e['F_inliers'] for e in cross),cross_video_valid_seed_edges=sum(e['status']=='PASS' for e in cross),frames_attempted=len(C),frames_registered=int(np.isfinite(C[:,0,0]).sum()),frames_validated=sum(r['valid'] for r in checks),source_manifest='../../../provenance/POSE_INPUTS_'+case+'.json',independent_nonring_correspondences='NOT_EVALUABLE_NO_PREEXISTING_VERIFIED_ANNOTATIONS',held_RGB_note='RGB tracks excluded from essential seed, PnP and BA; shared F-RANSAC preprocessing uses all features. Conditional diagnostic, not independent annotated non-ring correspondence',interpretation='same frozen HERO surface pose-only condition; not pure-SIFT end-to-end reconstruction')
 result.update(adapter_sha256=sha(__file__),config_sha256=sha(TASK/'provenance/POSE_CONFIG.json'),input_manifest_sha256=input_sha256,raw_unscaled_sha256=sha(out/'RAW_UNSCALED.npz'))
 if metric is not None:result['metric_sha256']=sha(out/'CONDITIONAL_METRIC.npz')
 save(out/'RESULT.json',result);match_figure(inv,edges,features,out);print(case,result['status'],reason,'registered',result['frames_registered'],'validated',result['frames_validated'],flush=True)
 return result

def main():
 p=argparse.ArgumentParser();p.add_argument('--cases',nargs='*',default=['Ip20_R10_005','IIa14_R5','Is48_R5','Ip62_R5','Ip56_R10_004']);p.add_argument('--freeze-only',action='store_true');a=p.parse_args();save(TASK/'provenance/POSE_CONFIG.json',dict(CONFIG,adapter_sha256=sha(__file__),native_rgb_sha256=sha(existing_rgb.__file__)))
 # Freeze all five inventories before any method execution.
 for c in a.cases:run(c,True)
 if a.freeze_only:return
 results=[]
 for c in a.cases:
  try:results.append(run(c))
  except Exception as e:
   failure=dict(case=c,status='ENGINEERING_FAILURE',reason=repr(e),traceback=traceback.format_exc());save(TASK/'local_results/poses'/c/'RESULT.json',failure);results.append(failure);print(c,failure['traceback'],flush=True)
 save(TASK/'provenance/POSE_RESULTS.json',results)
if __name__=='__main__':main()
