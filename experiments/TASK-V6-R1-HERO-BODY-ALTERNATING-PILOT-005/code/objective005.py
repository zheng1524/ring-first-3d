"""Fixed-domain observation checks and differentiable low-frequency mesh objective."""
from context005 import *
from model005 import tt,project_torch,axial_intersections,raster
import torch,cv2
from source005 import source_fit_mask,source_fit_weights
from scipy.spatial import cKDTree
CFG=read(T5/'config.json')
def robust(x):return np.sqrt(1+x*x)-1
def robust_t(x):return torch.sqrt(1+x*x)-1

def view_weights(frames):
 if not frames:return np.empty(0)
 cases=sorted({f['case']for f in frames});w=[]
 for f in frames:
  others=[x for x in frames if x['case']==f['case']];degree=sum(float(f['C'][:3,2]@x['C'][:3,2])>.94 for x in others);w.append(1/max(1,degree))
 w=np.array(w)
 for case in cases:
  ids=np.array([f['case']==case for f in frames]);w[ids]/=w[ids].sum()*len(cases)
 return w

def visible_edge_points(V,F,C,K,cadscene):
 """Actual mesh silhouette edges, sampled in world coordinates, visibility checked."""
 tri=V[F];norm=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);front=np.einsum('ij,ij->i',norm,C[:3,3]-tri.mean(1))>0
 mesh=trimesh.Trimesh(V,F,process=False);adj=mesh.face_adjacency;ed=mesh.face_adjacency_edges
 ee=ed[front[adj[:,0]]!=front[adj[:,1]]]
 if not len(ee):return np.empty((0,2),int),np.empty(0),np.empty((0,2))
 e=np.repeat(ee,5,axis=0);u=np.tile(np.linspace(.05,.95,5),len(ee));X=V[e[:,0]]*(1-u[:,None])+V[e[:,1]]*u[:,None];uv,z=project(X,K,C);rr=rays(uv,K,C)
 hit=cast(scene(V,F),rr)[0];cz=cast(cadscene,rr)[0];good=np.isfinite(hit)&(abs(hit-z)<.03)&(z<cz-CFG['CAD_tolerance_mm'])&(z>0)
 return e[good],u[good],uv[good]

class Domain:
 def __init__(self,data):
  self.data=data;self.body=data['body'];self.V0=np.array(self.body['V']);self.F=np.array(self.body['F_solid']);self.cap=np.array(self.body['inferred_base_faces'],bool);self.cadscene=scene(data['cad']['V'],data['cad']['F']);self.cadscenes={case:scene(cad['V'],cad['F'])for case,cad in data['video_cads'].items()};self.frames=data['frames'];self.sources=data['sources'];self.b0=data['bias'];self.fw=view_weights(self.frames)
  self.sw=weights(self.sources)if self.sources else np.empty(0)
  self.source_fit=source_fit_mask(self.frames,self.sources);self.fit_sw=source_fit_weights(self.frames,self.sources)
  self.frame_fit=np.array([f['role']=='FIT'for f in self.frames]);self.fit_fw=np.zeros(len(self.frames));self.fit_fw[self.frame_fit]=view_weights([f for f in self.frames if f['role']=='FIT'])
  self.miss=[];self.small=[]
  for i,s in enumerate(self.sources):
   s['cad_z005']=cast(self.cadscenes[s['meta']['case']],s['rays'])[0];z=(self.V0-s['C'][:3,3])@s['C'][:3,2];worst=np.maximum(abs(z.min()+self.b0[i]-s['D']),abs(z.max()+self.b0[i]-s['D']))+CFG['growth_displacement_bound_mm']+CFG['a1_delta_bound_mm'];self.miss.append(robust(worst/CFG['hero_sigma_mm'])+1)
   assert np.allclose(s['rays'][:,3:]@s['C'][:3,2],1,atol=1e-6),'NOT_NATIVE_AXIAL_RAYS'
  for f in self.frames:
   f['cad_z005']=cast(self.cadscenes[f['case']],f['rays'])[0];labels=cv2.imread(f['Mask'],0);h,w=labels.shape;scale=CFG['mask_long_side']/max(h,w);hh,ww=int(round(h*scale)),int(round(w*scale));K=f['K'].copy();K[0]*=ww/w;K[1]*=hh/h;small=cv2.resize(labels,(ww,hh),interpolation=cv2.INTER_NEAREST)
   uv=np.stack(np.meshgrid(np.arange(ww),np.arange(hh)),axis=-1).reshape(-1,2);cz=cast(self.cadscenes[f['case']],rays(uv,K,f['C']))[0].reshape(hh,ww)
   self.small.append(dict(K=K,shape=(hh,ww),target=tt(small==1).float(),known=tt(small!=2).float(),cad_z=tt(cz).float()))
  self.pin=np.zeros(len(self.V0),bool)
  if self.cap.any():self.pin[np.unique(self.F[self.cap])]=True
  self.initial_eval=None
 def correspondences(self,V,b):
  bs=scene(V,self.F);out=[];bound=[]
  for i,s in enumerate(self.sources):
   ans=bs.cast_rays(o3d.core.Tensor(s['rays'].astype(np.float32)),nthreads=1);z=ans['t_hit'].numpy();fid=ans['primitive_ids'].numpy().astype(np.int64);uv=ans['primitive_uvs'].numpy();safe=np.clip(fid,0,len(self.F)-1);valid=np.isfinite(z)&(fid<len(self.F))&~self.cap[safe]&(z<s['cad_z005']-.05)
   out.append(dict(face_id=fid,bary=np.c_[1-uv.sum(1),uv],valid=valid,axial_z=z))
  for f in self.frames:
   e,t,uv=visible_edge_points(V,self.F,f['C'],f['K'],self.cadscenes[f['case']]);row={}
   for kind in ['P','Q']:
    target=np.asarray(f.get('boundary_'+kind,[])).reshape(-1,2)
    if len(target)and len(uv):
     dist,ids=cKDTree(uv).query(target);row[kind]=dict(edge=e[ids],t=t[ids],target=target,dist=dist)
    elif len(target):row[kind]=dict(edge=None,target=target,dist=np.full(len(target),max(cv2.imread(f['Mask'],0).shape)))
   bound.append(row)
  return out,bound
 def evaluate(self,V,b,hero=True):
  corr,bound=self.correspondences(V,b);bs=scene(V,self.F);frames=[];depth=[];objective=0.;fitpq=[]
  for j,(f,bc) in enumerate(zip(self.frames,bound)):
   z,fid=cast(bs,f['rays']);pred=np.isfinite(z)&(z>0)&(z<f['cad_z005']-.05);target=f['target'].astype(bool);mis=(pred!=target).astype(float);mask=float(np.sum(mis*f['grid_weight'])/max(1e-12,np.sum(f['grid_weight'])));pq={}
   for kind,x in bc.items():
    if x['edge']is None:err=x['dist']
    else:
     X=V[x['edge'][:,0]]*(1-x['t'][:,None])+V[x['edge'][:,1]]*x['t'][:,None];uv,_=project(X,f['K'],f['C']);diff=uv-x['target']
     if kind=='P':err=np.linalg.norm(diff,axis=1)
     else:
      a=(diff*f['Q_normals']).sum(1);err=np.maximum(0,np.maximum(f['Q_lo']-a,a-f['Q_hi']))
    pq[kind]=dict(N=len(err),mean_px=float(np.mean(err)),p95_px=float(np.percentile(err,95)));mask+=CFG['boundary_weight']*float(np.mean(robust(err/CFG['boundary_sigma_px'])))
   frames.append(dict(case=f['case'],frame=f['id'],role=f['role'],fixed_N=len(z),foreground_fixed_N=int(target.sum()),missing_N=int((target&~pred).sum()),IoU=float((target&pred).sum()/max(1,(target|pred).sum())),PQ=pq,mask_loss=mask))
   objective+=self.fit_fw[j]*mask
  for i,(s,a) in enumerate(zip(self.sources,corr)):
   valid=a['valid'];e=abs(a['axial_z'][valid]+b[i]-s['D'][valid]);cost=self.miss[i].copy();cost[valid]=robust(e/CFG['hero_sigma_mm']);val=float(np.mean(cost));depth.append(dict(source_id=s['meta']['source_id'],case=s['meta']['case'],role='FIT'if self.source_fit[i]else'HOLDOUT',fixed_N=len(valid),valid_N=int(valid.sum()),invalid_N=int((~valid).sum()),cap_N=int(np.sum(np.isfinite(a['axial_z'])&self.cap[np.clip(a['face_id'],0,len(self.F)-1)])),MAE_mm=float(e.mean())if len(e)else None,p95_mm=float(np.percentile(e,95))if len(e)else None,complete_loss=val))
   if hero:objective+=CFG['hero_weight']*self.fit_sw[i]*val
  summary=dict(objective=objective,hero_fixed_N=sum(x['fixed_N']for x in depth),hero_invalid_N=sum(x['invalid_N']for x in depth),hero_fit_invalid_N=sum(x['invalid_N']for x in depth if x['role']=='FIT'),hero_MAE_mm=float(np.mean([x['MAE_mm']for x in depth if x['MAE_mm']is not None]))if any(x['MAE_mm']is not None for x in depth)else None)
  for role in ['FIT','HOLDOUT']:
   fs=[x for x in frames if x['role']==role];summary[role+'_IoU']=float(np.mean([x['IoU']for x in fs]))if fs else None;summary[role+'_foreground_missing_N']=sum(x['missing_N']for x in fs)
   vals=[p['mean_px']for x in fs for p in x['PQ'].values()];summary[role+'_PQ_px']=float(np.mean(vals))if vals else None
  return dict(summary=summary,frames=frames,depth=depth)
 def gate(self,new,old):
  a=new['summary'];b=old['summary'];reasons=[]
  if a['objective']>b['objective']+1e-9:reasons.append('COMPLETE_FIT_OBJECTIVE')
  if a['FIT_IoU']<b['FIT_IoU']-CFG['FIT_IoU_decrease_max']:reasons.append('FIT_MASK')
  if a['hero_fit_invalid_N']>b['hero_fit_invalid_N']:reasons.append('HERO_MISSING')
  if a['FIT_foreground_missing_N']>b['FIT_foreground_missing_N']:reasons.append('FOREGROUND_MISSING')
  if a['FIT_PQ_px']is not None and b['FIT_PQ_px']is not None and a['FIT_PQ_px']>b['FIT_PQ_px']+CFG['FIT_PQ_increase_max_px']:reasons.append('FIT_PQ')
  return not reasons,reasons
 def optimize(self,V,b,hero=True,growth_nodes=None):
  """12 Adam steps with fixed A0 visibility, true graph parameters, fresh P3D mask."""
  graph=DeformationGraph(V,self.F,nodes=CFG['nodes'],neighbors=CFG['neighbors']);arap=SmoothARAP(V,self.F);ref=tt(V);w=torch.zeros((len(graph.node_ids),3),dtype=torch.float64,requires_grad=True);t=torch.zeros_like(w,requires_grad=True);opt=torch.optim.Adam([w,t],lr=CFG['learning_rate']);corr,bc=self.correspondences(V,b);log=[]
  pin=torch.tensor(self.pin);support=None
  if growth_nodes is not None:support=tt(growth_nodes)[graph.node_ids,None]
  def vertices():
   ww=w if support is None else w*support;ttt=t if support is None else t*support;q=graph.mesh(ww,ttt);return torch.where(pin[:,None],ref,q)
  for step in range(CFG['Adam_steps_per_block']):
   opt.zero_grad();q=vertices();loss=q.sum()*0;parts=dict(mask=0.,PQ=0.,hero=0.)
   for j,f in enumerate(self.frames):
    if not self.frame_fit[j]:continue
    a,z=raster(q,self.F,self.small[j]['K'],f['C'],self.small[j]['shape']);sm=self.small[j];visibility=torch.where(torch.isfinite(sm['cad_z']),torch.sigmoid((sm['cad_z']-z-.05)/.03),torch.ones_like(z));a=a*visibility;y=sm['target'];known=sm['known'];fg=((a-y)**2*y).sum()/y.sum().clamp_min(1);bg=((a-y)**2*(1-y)*known).sum()/((1-y)*known).sum().clamp_min(1);L=self.fit_fw[j]*(fg+bg)*.5;loss=loss+L;parts['mask']+=float(L.detach())
    for kind,x in bc[j].items():
     if x['edge']is None:continue
     e=torch.tensor(x['edge']);u=tt(x['t']);X=q[e[:,0]]*(1-u[:,None])+q[e[:,1]]*u[:,None];uv,_=project_torch(X,f['K'],f['C']);diff=uv-tt(x['target'])
     if kind=='P':err=torch.linalg.vector_norm(diff,dim=1)
     else:
      d=(diff*tt(f['Q_normals'])).sum(1);err=torch.maximum(torch.zeros_like(d),torch.maximum(tt(f['Q_lo'])-d,d-tt(f['Q_hi'])))
     L=self.fit_fw[j]*CFG['boundary_weight']*robust_t(err/CFG['boundary_sigma_px']).mean();loss=loss+L;parts['PQ']+=float(L.detach())
   if hero:
    for i,(s,a) in enumerate(zip(self.sources,corr)):
     ids=np.flatnonzero(a['valid'])
     if not len(ids)or not self.source_fit[i]:continue
     z=axial_intersections(q,torch.tensor(self.F[a['face_id'][ids]]),tt(s['rays'][ids]));e=z+b[i]-tt(s['D'][ids]);L=CFG['hero_weight']*self.fit_sw[i]*robust_t(e/CFG['hero_sigma_mm']).sum()/len(s['D']);loss=loss+L;parts['hero']+=float(L.detach())
   ar=arap.energies(q,arap.rotations(q))[-1]/max(float(arap.mass.sum()),1e-8);reg=CFG['regularization_graph']*graph.energy(w,t)+CFG['regularization_arap']*ar+CFG['regularization_displacement']*((q-ref)**2).mean();loss=loss+reg;loss.backward();grad=float(torch.linalg.vector_norm(t.grad));torch.nn.utils.clip_grad_norm_([w,t],1.);opt.step()
   with torch.no_grad():w.clamp_(-.08,.08);t.clamp_(-.2,.2)
   log.append(dict(step=step,objective=float(loss.detach()),gradient_translation_norm=grad,**parts,regularizer=float(reg.detach())))
  return vertices().detach().numpy(),dict(rotation=w.detach().numpy(),translation=t.detach().numpy(),node_ids=graph.node_ids,vertex_nodes=graph.vertex_nodes_np,weights=graph.weights_np),log,corr
