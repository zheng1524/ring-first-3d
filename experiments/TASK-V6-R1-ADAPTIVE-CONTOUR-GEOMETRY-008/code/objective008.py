"""008 thin objective adapter: 002 visibility, 013 signed regions, 001 consensus.
No case semantics enter this module. Native RGB pixels are the contour unit;
world positions/axial depths are mm. FIT/HOLDOUT and all source arrays are frozen.
"""
from pathlib import Path
import importlib.util
import numpy as np
import torch
import torch.nn.functional as TF

DEFAULTS=dict(long_side=192,contour_weight=.5,anchor_weight=.12,anchor_sigma_mm=.2,
 pixel_scale=20.,correspondence_budget=512,missing_contour_cost=.5,
 reliable_iou=.8,reliable_iou_drop=.01,reliable_boundary_increase_px=1.,
 worst_iou_drop=.03,worst_boundary_increase_px=3.,consensus_cos_min=0.,
 consensus_min_ratio=.02,consensus_max_residual=.6,consensus_min_views=2,
 consensus_min_angle_deg=10.,depth_consensus_min_confirmations=2,
 objective_tolerance=1e-8)

def resize_K(K,old_shape,new_shape):
 K=np.array(K,float).copy();sy=new_shape[0]/old_shape[0];sx=new_shape[1]/old_shape[1]
 K[0]*=sx;K[1]*=sy;K[0,2]+=(sx-1)/2;K[1,2]+=(sy-1)/2
 return K

def region_terms(alpha,target,known):
 """013 separate positive/negative regions; fixed observed pixel denominators."""
 fg=target*known;bg=(1-target)*known
 return (((1-alpha)**2*fg).sum()/fg.sum().clamp_min(1),
         (alpha**2*bg).sum()/bg.sum().clamp_min(1))

def balanced_weights(frames):
 """005 geometric direction density discount; equal video mass, never names."""
 if not frames:return np.empty(0)
 ids=[f['case'] for f in frames];w=np.zeros(len(frames),float)
 # Insertion order is invariant under identity renaming.
 for key in dict.fromkeys(ids):
  idx=[i for i,x in enumerate(ids)if x==key]
  axes=np.array([frames[i]['C'][:3,2]for i in idx]);axes/=np.maximum(np.linalg.norm(axes,axis=1)[:,None],1e-12)
  d=np.maximum(1,(axes@axes.T>.94).sum(1));a=1/d;w[idx]=a/a.sum()/len(set(ids))
 return w

def solve_consensus(jacobians,residuals):
 J=np.asarray(jacobians,float).reshape(-1,3);r=np.asarray(residuals,float).reshape(-1)
 if not len(r):return dict(delta=np.zeros(3),rank=0,singular_ratio=0.,relative_residual=1.)
 s=np.linalg.svd(J,compute_uv=False);d=np.linalg.lstsq(J,r,rcond=None)[0]
 return dict(delta=d,rank=int(np.linalg.matrix_rank(J)),singular_ratio=float(s[-1]/max(s[0],1e-12)),relative_residual=float(np.linalg.norm(J@d-r)/max(np.linalg.norm(r),1e-12)))

def direction_spread(active,axes):
 """Maximum angle of participating directions at each vertex; duplicate views=0."""
 active=np.asarray(active,bool);axes=np.asarray(axes,float).copy();spread=np.zeros(active.shape[1])
 if not len(axes):return spread
 axes/=np.maximum(np.linalg.norm(axes,axis=1)[:,None],1e-12)
 for i in range(len(axes)):
  for j in range(i):
   angle=float(np.rad2deg(np.arccos(np.clip(axes[i]@axes[j],-1,1))))
   ids=active[i]&active[j];spread[ids]=np.maximum(spread[ids],angle)
 return spread

def depth_consensus_mask(F,rows,assignments,vertex_N,min_confirmations=2):
 """Raw007 confirmation counts require independent parents and >=5degree angle.
 Only actual current axial intersections unlock their triangle's axial gradient.
 """
 mask=np.zeros(vertex_N,bool);eligible=[]
 for k,row in enumerate(rows):
  if (row.get('independent_depth_agreement_N',0)>=min_confirmations and
      row.get('independent_depth_contradiction_N',0)==0 and assignments['valid'][k]):
   eligible.append(k);mask[F[assignments['face'][k]]]=True
 return mask,dict(eligible_anchor_N=len(eligible),anchor_indices=eligible,
                  min_independent_confirmations=min_confirmations,
                  confirmation_angle_lower_bound_deg=5.,parent_overlap_upper_bound=.5)

def _historical_jacobian():
 """Load exact 001 function without executing its experiment CLI imports."""
 import ast
 root=Path(__file__).resolve().parents[3]
 path=root/'src/ring_first_3d/mainline/lineage/experiments/TASK-E4-MULTIVIEW-STRUCTURAL-UPDATE-001/code/body_update.py'
 tree=ast.parse(path.read_text());node=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='projection_jacobian')
 scope={'np':np};exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),scope)
 return scope['projection_jacobian']

class Domain:
 def __init__(self,data,anchors,config=None):
  import cv2
  from scipy.ndimage import binary_dilation
  from context005 import scene,cast,rays
  from projection_gate import ProjectionGate
  from model005 import raster,tt
  self.cfg={**DEFAULTS,**(config or {})};self.data=data;self.body=data['body'];self.V0=np.asarray(self.body['V']).copy();self.F=np.asarray(self.body['F_solid']);self.cap=np.asarray(self.body['inferred_base_faces'],bool)
  self.frames=data['frames'];self.sources=data['sources'];self.b0=np.asarray(data['bias']).copy();self.anchors=anchors;self.rows=[];self.pin=np.zeros(len(self.V0),bool)
  if self.cap.any():self.pin[np.unique(self.F[self.cap])]=True
  inactive=np.asarray(self.body.get('inactive_old_vertex_ids',[]),dtype=int)
  if len(inactive):self.pin[inactive]=True
  self.pin_mask=self.pin;self.frame_fit=np.array([f['role']=='FIT'for f in self.frames]);self.fit_fw=np.zeros(len(self.frames));self.fit_fw[self.frame_fit]=balanced_weights([f for f in self.frames if f['role']=='FIT'])
  self.cadscenes={k:scene(c['V'],c['F'])for k,c in data['video_cads'].items()};self.native=[];self.small=[];self.projection=[];self.last_parts={};self.assignments=None;self.generation=0;self._initial={};self.jacobian=_historical_jacobian()
  for row in anchors['selected']:
   a=dict(row);a['ray']=np.asarray(self.sources[a['source_index']]['rays'][a['sample_index']]);self.rows.append(a)
  for f in self.frames:
   labels=cv2.imread(f['Mask'],0)
   if labels is None:raise FileNotFoundError(f['Mask'])
   h,w=labels.shape;known=~binary_dilation(labels==2,iterations=3)
   def make(shape):
    hh,ww=shape;lab=cv2.resize(labels,(ww,hh),interpolation=cv2.INTER_NEAREST);kn=cv2.resize(known.astype(np.uint8),(ww,hh),interpolation=cv2.INTER_NEAREST)>0;K=resize_K(f['K'],(h,w),shape)
    uv=np.stack(np.meshgrid(np.arange(ww),np.arange(hh)),-1).reshape(-1,2);cad_z=cast(self.cadscenes[f['case']],rays(uv,K,f['C']))[0].reshape(hh,ww)
    return dict(K=K,shape=shape,target=tt(lab==1).float(),known=tt(kn).float(),cad_z=tt(cad_z).float(),labels=lab)
   scale=min(1.,self.cfg['long_side']/max(h,w));self.small.append(make((max(1,round(h*scale)),max(1,round(w*scale)))));self.native.append(make((h,w)))
  for case in dict.fromkeys(f['case']for f in self.frames if f['role']=='FIT'):
   vv=[];ww={}
   for j,f in enumerate(self.frames):
    if f['role']!='FIT'or f['case']!=case:continue
    uid=f['case']+'/'+f['id'];vv.append(dict(id=uid,video=case,role='FIT',K=f['K'],C=f['C'],labels=self.native[j]['labels']));ww[uid]=float(self.fit_fw[j])
   self.projection.append(ProjectionGate(vv,data['video_cads'][case],ww))
  self.refresh(self.V0)

 def refresh(self,V):
  self.assignments={};self.generation+=1
  for gate in self.projection:self.assignments.update(gate.rebuild(dict(V=np.asarray(V),F=self.F)))
  self.anchor_map=self.anchor_assignments(np.asarray(V));return self.assignments

 def snapshot_correspondences(self):
  """Reference snapshot: refresh replaces dictionaries, never edits them in place."""
  return self.assignments,self.anchor_map,self.generation

 def restore_correspondences(self,state):
  self.assignments,self.anchor_map,self.generation=state

 def anchor_assignments(self,V):
  from context005 import scene,o3d,cast
  if not self.rows:return dict(face=np.empty(0,int),valid=np.empty(0,bool),z=np.empty(0))
  ss=scene(V,self.F);rr=np.array([a['ray']for a in self.rows]);ans=ss.cast_rays(o3d.core.Tensor(rr.astype(np.float32)),nthreads=1);z=ans['t_hit'].numpy();fid=ans['primitive_ids'].numpy().astype(np.int64);safe=np.clip(fid,0,len(self.F)-1);valid=np.isfinite(z)&(z>0)&(fid<len(self.F))&~self.cap[safe]
  for k,a in enumerate(self.rows):
   s=self.sources[a['source_index']];cz=cast(self.cadscenes[s['meta']['case']],rr[k:k+1])[0][0];valid[k]&=z[k]<cz-.05
  X=np.array([a['world']for a in self.rows]);cl=ss.compute_closest_points(o3d.core.Tensor(X.astype(np.float32)),nthreads=1);bc=cl['primitive_uvs'].numpy()
  return dict(face=fid,valid=valid,z=np.where(valid,z,np.inf),closest_face=cl['primitive_ids'].numpy().astype(np.int64),closest_bary=np.c_[1-bc.sum(1),bc])

 def _contour(self,q,j):
  """002 normal + SDF Huber, 001 fixed-budget denominator, rejected mass kept."""
  from ring_first_3d.contour_guided.correspondence import project_torch
  f=self.frames[j];a=self.assignments[f['case']+'/'+f['id']];p=a['pairs'];keep=p['accepted'];loss=q.sum()*0;budget=self.cfg['correspondence_budget'];scale=self.cfg['pixel_scale']
  di=p['direction'];hv=q.new_empty(0)
  if keep.any():
   ix=torch.as_tensor(self.F[p['face'][keep]],device=q.device);bar=q.new_tensor(p['bary'][keep]);X=(q[ix]*bar[:,:,None]).sum(1);uv=project_torch(X,f['K'],f['C']);target=q.new_tensor(p['target_uv'][keep]);normal=q.new_tensor(p['target_normal'][keep]);nr=((uv-target)*normal).sum(1)/scale
   h,w=self.native[j]['shape'];grid=torch.stack([2*uv[:,0]/(w-1)-1,2*uv[:,1]/(h-1)-1],1);S=q.new_tensor(a['sdf'])[None,None];sv=TF.grid_sample(S,grid[None,None],padding_mode='border',align_corners=True)[0,0,0]/scale
   hv=TF.huber_loss(nr,torch.zeros_like(nr),reduction='none')+.25*TF.huber_loss(sv,torch.zeros_like(sv),reduction='none')
  for d in (0,1):
   sel=di[keep]==d;n=int(sel.sum());valid_cost=hv[torch.as_tensor(sel,device=q.device)].sum()if n else q.sum()*0
   # Missing and rejected slots remain in the fixed 2 x 512 sample budget.
   loss=loss+.5*(valid_cost+max(0,budget-n)*self.cfg['missing_contour_cost'])/budget
  return loss

 def _view_loss(self,q,j,native=False):
  from model005 import raster
  sm=self.native[j]if native else self.small[j];f=self.frames[j];a,z=raster(q,self.F,sm['K'],f['C'],sm['shape']);cz=sm['cad_z'].to(q.device);vis=torch.where(torch.isfinite(cz),torch.sigmoid((cz-z-.05)/.03),torch.ones_like(z));a=a*vis
  rp,rm=region_terms(a,sm['target'].to(q.device),sm['known'].to(q.device));region=.5*(rp+rm);contour=self._contour(q,j)if f['role']=='FIT'else q.sum()*0
  return region+self.cfg['contour_weight']*contour,dict(region=region,R_plus_loss=rp,R_minus_loss=rm,contour=contour)

 def loss(self,q,native=False):
  from objective007 import sparse_axial_loss
  total=q.sum()*0;per=[]
  for j,f in enumerate(self.frames):
   if f['role']!='FIT':continue
   val,part=self._view_loss(q,j,native);total+=self.fit_fw[j]*val;per.append(dict(id=f['case']+'/'+f['id'],weight=float(self.fit_fw[j]),**{k:float(v.detach())for k,v in part.items()}))
  anchor=sparse_axial_loss(q,self.F,self.rows,self.anchor_map,self.cfg['anchor_sigma_mm'])if self.rows else q.sum()*0
  total+=self.cfg['anchor_weight']*anchor;self.last_parts=dict(per_view=per,anchor_loss=float(anchor.detach()),objective=float(total.detach()),correspondence_generation=self.generation,correspondences_frozen_during_derivative=True)
  return total

 def evaluate(self,V,native=False):
  from model005 import tt
  from objective007 import anchor_statistics
  self.refresh(V)
  with torch.no_grad():total=float(self.loss(tt(V),native));parts=self.last_parts.copy()
  frames=[]
  for j,f in enumerate(self.frames):
   if f['role']=='FIT':
    a=self.assignments[f['case']+'/'+f['id']];s=dict(a['stats']);p=a['pairs'];s.update(correspondence_fixed_N=2*self.cfg['correspondence_budget'],correspondence_accepted_by_direction=[int((p['accepted']&(p['direction']==d)).sum())for d in (0,1)])
   else:
    from ring_first_3d.synthetic.raster import ray_map
    from projection_gate import stats
    sm=self.native[j];rr=ray_map(V,self.F,f['K'],f['C'],sm['shape']);pred=rr['valid']&(rr['z']>0)&(rr['z']<sm['cad_z'].numpy()-.05);s=stats(pred,sm['labels']==1,sm['known'].numpy()>0)
   s.update(id=f['case']+'/'+f['id'],case=f['case'],frame=f['id'],role=f['role'],weight=float(self.fit_fw[j]),native_shape=self.native[j]['shape']);frames.append(s)
  anch=anchor_statistics(self.anchor_map['z'],self.rows,self.cfg['anchor_sigma_mm']);out=dict(objective=total,summary=dict(objective=total,FIT_N=int(self.frame_fit.sum()),FIT_weight_sum=float(self.fit_fw.sum())),frames=frames,per_view=parts['per_view'],anchors=anch,native=bool(native),parts=parts)
  key=bool(native)
  if key not in self._initial and np.array_equal(np.asarray(V),self.V0):self._initial[key]=out
  return out

 def accept(self,new,old,initial=None):
  base=initial or self._initial.get(bool(new['native'])) or old;why=[];cfg=self.cfg
  if not np.isfinite(new['objective'])or new['objective']>old['objective']+cfg['objective_tolerance']:why.append('CONSISTENT_OBJECTIVE')
  ref={f['id']:f for f in base['frames']}
  for n in new['frames']:
   if n['role']!='FIT':continue
   p=ref[n['id']];di=p['IoU']-n['IoU'];db=n['Boundary_MAE_px']-p['Boundary_MAE_px']
   if di>cfg['worst_iou_drop']+1e-12 or db>cfg['worst_boundary_increase_px']+1e-12:why.append(n['id']+':WORST_FRAME_CAP')
   if p['IoU']>=cfg['reliable_iou']and(di>cfg['reliable_iou_drop']+1e-12 or db>cfg['reliable_boundary_increase_px']+1e-12):why.append(n['id']+':RELIABLE_P0_FLOOR')
  if self.cfg['anchor_weight']>0 and new['anchors']['missing_N']>old['anchors']['missing_N']:why.append('FIXED_ANCHOR_MISSING')
  return not why,why

 def consensus(self,V):
  """001 per-view derivatives + multiview projection Jacobian consistency.
  This describes common 3D directions; no two-video requirement. The Jacobian
  residual solve includes long-distance missing candidates only as diagnostics.
  """
  from model005 import tt,project_torch
  V=V.detach().cpu().numpy()if isinstance(V,torch.Tensor)else np.asarray(V)
  self.refresh(V);q=tt(V).requires_grad_(True);grad=[];ids=[];evidence={};view_stats=[]
  for j,f in enumerate(self.frames):
   if f['role']!='FIT':continue
   val,parts=self._view_loss(q,j);g=torch.autograd.grad(val,q)[0].detach().numpy();grad.append(g*self.fit_fw[j]);uid=f['case']+'/'+f['id'];ids.append(uid);p=self.assignments[uid]['pairs'];accepted=p['accepted'];relevant=(accepted|p['growth_candidate'])&(p['face']>=0)&np.isfinite(p['bary']).all(1)
   for k in np.flatnonzero(relevant):
    fi=int(p['face'][k]);b=p['bary'][k];X=b@V[self.F[fi]];uv,_=project_torch(tt(X[None]),f['K'],f['C']);r=p['target_uv'][k]-uv.detach().numpy()[0];vertex=int(self.F[fi,np.argmax(b)]);evidence.setdefault(vertex,[]).append(dict(J=self.jacobian(X,f['K'],f['C']),r=r,view=uid,video=f['case'],direction=int(p['direction'][k]),missing=bool(p['growth_candidate'][k]),face=fi))
   view_stats.append(dict(id=uid,gradient_norm=float(np.linalg.norm(g)),R_plus_N=self.assignments[uid]['stats']['R_plus_N'],R_minus_N=self.assignments[uid]['stats']['R_minus_N'],accepted_N=int(accepted.sum())))
  G=np.asarray(grad);summed=G.sum(0)if len(G)else np.zeros_like(V);length=np.linalg.norm(G,axis=2).sum(0)if len(G)else np.zeros(len(V));agreement=np.linalg.norm(summed,axis=1)/np.maximum(length,1e-15);active=(np.linalg.norm(G,axis=2)>1e-12).sum(0)if len(G)else np.zeros(len(V));delta=np.zeros_like(V);rank=np.zeros(len(V),int);res=np.ones(len(V));ratio=np.zeros(len(V));support=np.zeros(len(V),int);missing_support=np.zeros(len(V),int);records=[]
  for vertex,rows in evidence.items():
   byview={}
   for row in rows:byview.setdefault(row['view'],[]).append(row)
   JJ=[np.mean([x['J']for x in rr],axis=0)for rr in byview.values()];rr=[np.mean([x['r']for x in r],axis=0)for r in byview.values()];sol=solve_consensus(JJ,rr);delta[vertex]=sol['delta'];rank[vertex]=sol['rank'];res[vertex]=sol['relative_residual'];ratio[vertex]=sol['singular_ratio'];support[vertex]=len(byview);missing_support[vertex]=len({x['view']for x in rows if x['missing']})
   records.append(dict(vertex=vertex,views=list(byview),jacobians=np.asarray(JJ),residuals_px=np.asarray(rr),**sol,missing_views=int(missing_support[vertex])))
  axes=np.array([f['C'][:3,2]for f in self.frames if f['role']=='FIT']);gactive=np.linalg.norm(G,axis=2)>1e-12;spread=direction_spread(gactive,axes)
  jactive=np.zeros((len(ids),len(V)),bool);lookup={uid:i for i,uid in enumerate(ids)}
  for vertex,rows in evidence.items():
   for row in rows:jactive[lookup[row['view']],vertex]=True
  jspread=direction_spread(jactive,axes)
  mask=(jspread>=self.cfg['consensus_min_angle_deg'])&(support>=self.cfg['consensus_min_views'])&(ratio>=self.cfg['consensus_min_ratio'])&(res<=self.cfg['consensus_max_residual'])&~self.pin
  # Gradient agreement uses actual participating views, not phenotype or video count.
  gradmask=(spread>=self.cfg['consensus_min_angle_deg'])&(active>=self.cfg['consensus_min_views'])&(agreement>=.5)&~self.pin
  contourmask=mask|gradmask
  depthmask=np.zeros(len(V),bool);depthreceipt=dict(eligible_anchor_N=0,reason='ANCHORS_DISABLED_OR_EMPTY');anchorgrad=np.zeros_like(V)
  if self.cfg['anchor_weight']>0 and self.rows:
   from objective007 import sparse_axial_loss
   depthmask,depthreceipt=depth_consensus_mask(self.F,self.rows,self.anchor_map,len(V),self.cfg['depth_consensus_min_confirmations']);depthmask&=~self.pin
   anchorloss=self.cfg['anchor_weight']*sparse_axial_loss(q,self.F,self.rows,self.anchor_map,self.cfg['anchor_sigma_mm'])
   anchorgrad=torch.autograd.grad(anchorloss,q)[0].detach().numpy()
  filtered=summed*contourmask[:,None]+anchorgrad*depthmask[:,None]
  return dict(per_view_gradients=G,view_ids=ids,view_stats=view_stats,vertex_direction=delta,consensus_mask=contourmask|depthmask,contour_consensus_mask=contourmask,depth_consensus_mask=depthmask,filtered_vertex_gradient=filtered,anchor_gradient=anchorgrad,depth_consensus_receipt=depthreceipt,gradient_direction_span_deg=spread,jacobian_direction_span_deg=jspread,jacobian_consensus_mask=mask,gradient_agreement=agreement,active_views=active,jacobian_rank=rank,jacobian_singular_ratio=ratio,residual_consistency=res,support_views=support,missing_support_views=missing_support,records=records,correspondence_generation=self.generation)

 def per_view_gradients(self,V):return self.consensus(V)
