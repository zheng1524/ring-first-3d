"""007 pre-deformation raw axial anchors; no Body or GT used for selection.

Existing TRUSTED source samples are a frozen candidate denominator, not new
uniform point-cloud samples. Regional labels are geometric proxies only.
"""
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree

REGIONS=('TOP_PROXY','SIDE_PROXY','NECK_VISIBLE_SIDE_PROXY')

def source_parent_overlap(a,b):
 aa=set(a['parent_ids']);bb=set(b['parent_ids'])
 return len(aa&bb)/max(1,len(aa|bb))

def select_candidates(candidates,maximum=48,per_source=4):
 """Deterministic sparse stratification and parent-correlation balanced votes."""
 rows=[dict(r,selected=False,weight=0.,rejection_reasons=list(r['rejection_reasons']))for r in candidates]
 buckets=defaultdict(list)
 for r in rows:
  if not r['rejection_reasons']:
   buckets[(r['video'],r['direction_bin'],r['region'])].append(r)
 for rr in buckets.values():rr.sort(key=lambda r:(-r['quality'],r['source_index'],r['sample_index']))
 used=Counter();chosen=[]
 # Round-robin visits videos/directions/regions before taking repeat votes.
 while len(chosen)<maximum:
  progressed=False
  for key in sorted(buckets):
   eligible=[r for r in buckets[key]if not r['selected'] and used[r['source_index']]<per_source]
   if not eligible:continue
   # Prefer unused sources, then spread locations within each source.
   def rank(r):
    old=[x for x in chosen if x['source_index']==r['source_index']]
    distance=min((np.linalg.norm(np.asarray(r['world'])-x['world'])for x in old),default=10.)
    return (used[r['source_index']],-min(distance,1.)*r['quality'],r['source_index'],r['sample_index'])
   r=min(eligible,key=rank);r['selected']=True;used[r['source_index']]+=1;chosen.append(r);progressed=True
   if len(chosen)==maximum:break
  if not progressed:break
 # Correlation degree uses only selected eligible sources; held sources never vote.
 source={r['source_index']:r for r in chosen};degree={}
 for i,r in source.items():degree[i]=sum(x['video']==r['video'] and source_parent_overlap(r,x)>=.5 for x in source.values())
 videos=sorted({r['video']for r in chosen})
 for video in videos:
  rr=[r for r in chosen if r['video']==video]
  # One capped source budget, discounted for shared Target/Support parents.
  source_quality={i:np.mean([r['quality']for r in rr if r['source_index']==i])/degree[i]for i in {r['source_index']for r in rr}}
  total=sum(source_quality.values())
  for r in rr:
   same=[x for x in rr if x['source_index']==r['source_index']]
   r['weight']=float(source_quality[r['source_index']]/total/len(videos)*r['quality']/sum(x['quality']for x in same));r['correlated_source_degree']=degree[r['source_index']]
 for r in rows:
  if not r['selected'] and not r['rejection_reasons']:r['rejection_reasons']=['SOURCE_BUDGET'if used[r['source_index']]>=per_source else'STRATIFIED_TOTAL_BUDGET']
 counts=Counter(reason for r in rows for reason in r['rejection_reasons'])
 return dict(selected=chosen,candidates=rows,coverage=dict(candidate_N=len(rows),selected_N=len(chosen),source_N=len(source),video_N=len(videos),by_video=dict(Counter(r['video']for r in chosen)),by_region={k:sum(r['region']==k for r in chosen)for k in REGIONS},missing_regions=[k for k in REGIONS if not any(r['region']==k for r in chosen)],rejection_counts=dict(counts)),protocol=dict(maximum=maximum,per_source=per_source,Body_used=False,GT_used=False,HOLDOUT_used=False,region_semantics='Raw-depth quantiles along the working base normal, otherwise mean optical axis; proxies, never verified anatomy',source_vote='per-source normalized; parent Jaccard >=0.5 degree discount; video totals equal',unselected_rows_retained=True))

def _image(path):
 import cv2
 out=cv2.imread(str(path),0)
 if out is None:raise ValueError('ANCHOR_MASK_UNREADABLE:'+str(path))
 return out

def _source_mask(s):
 files=s['meta'].get('source_files',[])
 paths=[x['path']for x in files if Path(x['path']).stem.endswith('_mask')]
 if len(paths)!=1:raise ValueError('SOURCE_MASK_IDENTITY_UNAVAILABLE:'+s['meta']['source_id'])
 return _image(paths[0]),paths[0]

def _labels(mask,uv):
 uv=np.asarray(uv);finite=np.isfinite(uv).all(1);px=np.zeros(uv.shape,dtype=int);px[finite]=np.rint(uv[finite]).astype(int)
 inside=finite&(px[:,0]>=0)&(px[:,0]<mask.shape[1])&(px[:,1]>=0)&(px[:,1]<mask.shape[0]);out=np.full(len(uv),-1,int);out[inside]=mask[px[inside,1],px[inside,0]]
 return out

def _local(D,uv):
 """Native 5x5 plane residual: allows local slope, rejects depth discontinuities."""
 residual=np.full(len(uv),np.inf);normal_gradient=np.zeros((len(uv),2));available=np.zeros(len(uv),bool)
 for k,(x,y)in enumerate(np.rint(uv).astype(int)):
  if not(2<=x<D.shape[1]-2 and 2<=y<D.shape[0]-2):continue
  patch=D[y-2:y+3,x-2:x+3];yy,xx=np.mgrid[-2:3,-2:3];good=np.isfinite(patch)&(patch>0)
  if good.sum()<20:continue
  A=np.c_[xx[good],yy[good],np.ones(good.sum())];coef=np.linalg.lstsq(A,patch[good],rcond=None)[0];e=patch[good]-A@coef
  residual[k]=max(float(np.percentile(abs(e),90)),float(abs(D[y,x]-coef[2])));normal_gradient[k]=coef[:2];available[k]=True
 return residual,normal_gradient,available

def direction_bins(sources,fit):
 """Greedy 15-degree FIT optical-axis bins, separate for each video."""
 bins=np.full(len(sources),-1,int);centers=defaultdict(list)
 for i,s in enumerate(sources):
  if not fit[i]:continue
  axis=np.asarray(s['C'][:3,2]);case=s['meta']['case'];cc=centers[case]
  angles=[float(np.rad2deg(np.arccos(np.clip(axis@v,-1,1))))for v in cc]
  if angles and min(angles)<15.:bins[i]=int(np.argmin(angles))
  else:bins[i]=len(cc);cc.append(axis.copy())
 return bins

def select_anchors(dm):
 """Select once before deformation from raw sources and FIT observations only.

 dm is the existing 005-compatible Domain. Its source arrays are never edited.
 Returned `selected` is directly consumable through source_index/sample_index.
 """
 from context005 import project,rays,cast,corrected_points
 from source005 import source_fit_mask
 fit=source_fit_mask(dm.frames,dm.sources);angular_bins=direction_bins(dm.sources,fit);prepared={};rows=[]
 frames=[f for f in dm.frames if f['role']=='FIT'];frame_masks={f['Mask']:_image(f['Mask'])for f in frames}
 base=dm.data.get('base',{});plane=np.asarray(base.get('plane',[]),float)
 useplane=plane.shape==(4,) and np.isfinite(plane).all() and np.linalg.norm(plane[:3])>1e-8
 axis=plane[:3]/np.linalg.norm(plane[:3])if useplane else -np.mean([s['C'][:3,2]for i,s in enumerate(dm.sources)if fit[i]],axis=0)if fit.any()else np.array([0.,0.,1.])
 if np.linalg.norm(axis)<1e-8:axis=np.array([0.,0.,1.])
 axis=axis/np.linalg.norm(axis)
 for i,s in enumerate(dm.sources):
  if not fit[i]:continue
  X=corrected_points(s['rays'],s['D'],dm.b0[i]);mask,maskpath=_source_mask(s)
  path=s['meta']['source']['native_depth'];native=np.load(path);D=np.array(native['depth_mm']);native.close()
  local,gradient,local_ok=_local(D,s['uv']);labels=_labels(mask,s['RGB_uv'])
  # Exact native-pixel -> source RGB affine, verified against frozen samples.
  A=np.c_[s['uv'],np.ones(len(s['uv']))];M=np.linalg.lstsq(A,s['RGB_uv'],rcond=None)[0]
  if len(A)>=3 and not np.allclose(A@M,s['RGB_uv'],atol=1e-5):raise ValueError('NATIVE_RGB_PIXEL_CONTRACT_MISMATCH')
  parents=[int(s['meta']['raw_target']),*[int(x)for x in s['meta']['support']]]
  prepared[i]=dict(X=X,mask=mask,maskpath=maskpath,D=D,local=local,local_ok=local_ok,gradient=gradient,labels=labels,M=M,parent_ids=parents)
 heights=np.concatenate([p['X'][np.isfinite(p['X']).all(1)]@axis for p in prepared.values()])if prepared else np.empty(0)
 low,high=np.quantile(heights,[1/3,2/3])if len(heights)else (0.,0.)
 for i,s in enumerate(dm.sources):
  m=s['meta'];parents=[int(m['raw_target']),*[int(x)for x in m['support']]];direction=np.asarray(s['C'][:3,2]);direction_bin=int(angular_bins[i]);X=corrected_points(s['rays'],s['D'],dm.b0[i]);depth=np.asarray(s['D'])-dm.b0[i]
  if not fit[i]:
   for k in range(len(depth)):rows.append(dict(source_index=i,sample_index=k,source_id=m['source_id'],video=m['case'],direction_bin=direction_bin,region='UNASSESSED_HELD_SOURCE',raw_D=float(s['D'][k]),b003=float(dm.b0[i]),corrected_axial_Z=float(depth[k]),world=X[k].tolist(),parent_ids=parents,quality=0.,rejection_reasons=['TARGET_SUPPORT_TOUCH_HOLDOUT']))
   continue
  p=prepared[i];cad=cast(dm.cadscenes[m['case']],s['rays'])[0];positive=np.zeros(len(depth),int);contra=np.zeros(len(depth),int)
  for f in frames:
   uv,z=project(X,f['K'],f['C']);label=_labels(frame_masks[f['Mask']],uv);cz=cast(dm.cadscenes[f['case']],rays(uv,f['K'],f['C']))[0];visible=(z>0)&(z<cz-.05);positive+=(visible&(label==1));contra+=(visible&(label==0))
  # Independent original depth agreements; behind a surface is occlusion/unknown.
  agree=np.zeros(len(depth),int);contradict=np.zeros(len(depth),int)
  for j,other in prepared.items():
   if i==j:continue
   sm=dm.sources[j];overlap=source_parent_overlap(dict(parent_ids=parents),other)if sm['meta']['case']==m['case']else 0.
   angle=float(np.rad2deg(np.arccos(np.clip(direction@sm['C'][:3,2],-1,1))))
   if overlap>=.5 or angle<5.:continue
   uv,z=project(X,sm['K'],sm['C']);px=np.rint(uv).astype(int);inside=np.isfinite(uv).all(1)&(z>0)&(px[:,0]>=0)&(px[:,0]<other['D'].shape[1])&(px[:,1]>=0)&(px[:,1]<other['D'].shape[0]);obs=np.full(len(z),np.nan);obs[inside]=other['D'][px[inside,1],px[inside,0]]-dm.b0[j]
   label=_labels(other['mask'],np.c_[uv,np.ones(len(uv))]@other['M']);cz=cast(dm.cadscenes[sm['meta']['case']],rays(uv,sm['K'],sm['C']))[0];valid=inside&(label==1)&np.isfinite(obs)&(obs>0)&(obs<cz-.05)&(z<cz-.05)
   agree+=valid&(abs(z-obs)<=.3);contradict+=valid&(z<obs-.5)
  trusted_fraction=min(1.,float(m.get('trusted_candidate_N',1))/max(1,m.get('candidate_N',1)));source_quality=.5+.5*trusted_fraction
  for k in range(len(depth)):
   why=[];height=float(X[k]@axis);region='TOP_PROXY'if height>=high else'NECK_VISIBLE_SIDE_PROXY'if height<=low else'SIDE_PROXY'
   if not np.isfinite(X[k]).all()or not np.isfinite(depth[k])or depth[k]<=0:why.append('NONFINITE_OR_NONPOSITIVE_DEPTH')
   if not(depth[k]<cad[k]-.05):why.append('RING_OCCLUDED')
   if p['labels'][k]!=1:why.append('SOURCE_NOT_FOREGROUND')
   if base.get('apply')and useplane and X[k]@plane[:3]+plane[3]<.05*np.linalg.norm(plane[:3]):why.append('BASE_OR_BACKGROUND_SIDE')
   if not p['local_ok'][k]:why.append('LOCAL_GEOMETRY_UNAVAILABLE')
   elif p['local'][k]>.15:why.append('LOCAL_DEPTH_DISCONTINUITY')
   if positive[k]==0:why.append('NO_FIT_FOREGROUND_CONFIRMATION')
   if contra[k]>=2 and contra[k]>positive[k]:why.append('MULTIVIEW_BACKGROUND_CONTRADICTION')
   if contradict[k]>=2 and contradict[k]>agree[k]:why.append('INDEPENDENT_DEPTH_CONTRADICTION')
   quality=source_quality*np.exp(-min(p['local'][k],10.)/.15)*(.5+.5*min(agree[k],2)/2)*(.5+.5*positive[k]/max(1,positive[k]+contra[k]))
   rows.append(dict(source_index=i,sample_index=k,source_id=m['source_id'],video=m['case'],direction_bin=direction_bin,region=region,raw_D=float(s['D'][k]),b003=float(dm.b0[i]),corrected_axial_Z=float(depth[k]),world=X[k].tolist(),parent_ids=parents,quality=float(max(quality,1e-8)),rejection_reasons=why,local_plane_p90_mm=float(p['local'][k]),FIT_foreground_views=int(positive[k]),FIT_background_views=int(contra[k]),independent_depth_agreement_N=int(agree[k]),independent_depth_contradiction_N=int(contradict[k]),original_face_id=int(s.get('original_face_id',np.full(len(depth),-1))[k]),native_pixel_id=int(s.get('native_pixel_id',np.arange(len(depth)))[k]),source_mask=p['maskpath'],axis_height_mm=height))
 result=select_candidates(rows);result['protocol'].update(axis=axis.tolist(),axis_origin='WORKING_BASE_NORMAL'if useplane else'FIT_SOURCE_MEAN_OPTICAL_AXIS',raw_height_tertiles_mm=[float(low),float(high)],local_native_window=5,local_plane_p90_max_mm=.15,independent_depth_agreement_mm=.3,foreground_depth_contradiction_mm=.5,minimum_independent_angle_deg=5.,direction_stratum_deg=15.,CAD_clearance_mm=.05,base_clearance_mm=.05)
 return result
