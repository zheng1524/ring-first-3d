"""Thin native-R1 adapter to 002 explicit contour and 005 raster/axial kernels."""
from bootstrap007 import *
from objective005 import Domain,tt,robust,robust_t,view_weights,axial_intersections,raster
from projection_gate import ProjectionGate
import torch,cv2

def anchor_statistics(z,rows,sigma=.2):
 z=np.asarray(z);valid=np.isfinite(z)&(z>0);raw=np.array([a['raw_D']-a['b003']for a in rows]);w=np.array([a['weight']for a in rows]);e=z[valid]-raw[valid]
 cost=np.full(len(z),float(robust(20.)));cost[valid]=robust(e/sigma)
 return dict(fixed_N=len(z),valid_N=int(valid.sum()),missing_N=int((~valid).sum()),MAE_mm=float(np.mean(abs(e)))if len(e)else None,P95_mm=float(np.percentile(abs(e),95))if len(e)else None,complete_loss=float(w@cost),signed_residual_mm=np.where(valid,z-raw,np.nan))

def sparse_axial_loss(V,F,rows,assignments,sigma=.2):
 loss=V.sum()*0;ids=np.flatnonzero(assignments['valid'])
 if len(ids):
  z=axial_intersections(V,torch.as_tensor(F[assignments['face'][ids]]),tt([rows[i]['ray']for i in ids]));target=tt([rows[i]['raw_D']-rows[i]['b003']for i in ids]);w=tt([rows[i]['weight']for i in ids]);loss=loss+(robust_t((z-target)/sigma)*w).sum()
 missing=np.flatnonzero(~assignments['valid'])
 # A constant remains in the fixed-domain score. The optimizer gets a nearest-
 # surface surrogate for misses, so thin P0 never makes a valid anchor inert.
 if len(missing)and 'closest_face' in assignments:
  f=torch.as_tensor(F[assignments['closest_face'][missing]]);bary=tt(assignments['closest_bary'][missing]);X=(V[f]*bary[:,:,None]).sum(1);target=tt([np.array(rows[i]['ray'][:3])+np.array(rows[i]['ray'][3:])*(rows[i]['raw_D']-rows[i]['b003'])for i in missing]);w=tt([rows[i]['weight']for i in missing]);loss=loss+(robust_t(torch.linalg.vector_norm(X-target,dim=1)/sigma)*w).sum()
 else:loss=loss+sum(rows[i]['weight']for i in missing)*float(robust(20.))
 return loss

def resize_K(K,old_shape,new_shape):
 K=np.array(K,float).copy();sy=new_shape[0]/old_shape[0];sx=new_shape[1]/old_shape[1]
 K[0]*=sx;K[1]*=sy;K[0,2]+=(sx-1)/2;K[1,2]+=(sy-1)/2
 return K

class SparseDomain(Domain):
 def __init__(self,data,anchors,control=False):
  super().__init__(data);self.anchors=anchors;self.control=control;self.rows=[];self.projection=[];self.last_parts={}
  for row in anchors['selected']:
   a=dict(row);i=a['source_index'];k=a['sample_index'];a['ray']=np.asarray(self.sources[i]['rays'][k]);self.rows.append(a)
  for f,sm in zip(self.frames,self.small):
   oldshape=cv2.imread(f['Mask'],0).shape;sm['K']=resize_K(f['K'],oldshape,sm['shape']);hh,ww=sm['shape'];uv=np.stack(np.meshgrid(np.arange(ww),np.arange(hh)),-1).reshape(-1,2);sm['cad_z']=tt(cast(self.cadscenes[f['case']],rays(uv,sm['K'],f['C']))[0].reshape(hh,ww)).float()
  # Per-video CAD, exact frozen FIT identity, scaled K for the historical renderer.
  fit=[f for f in self.frames if f['role']=='FIT'];ww=view_weights(fit)
  for case in sorted({f['case']for f in fit}):
   views=[];w={}
   for f,weight in zip(fit,ww):
    if f['case']!=case:continue
    labels=cv2.imread(f['Mask'],0);h,wi=labels.shape;s=CFG['007']['contour_long_side']/max(h,wi);hh,nw=int(round(h*s)),int(round(wi*s));K=resize_K(f['K'],(h,wi),(hh,nw));uid=case+'/'+f['id'];views.append(dict(id=uid,video=case,role='FIT',K=K,C=f['C'],labels=cv2.resize(labels,(nw,hh),interpolation=cv2.INTER_NEAREST)));w[uid]=float(weight)
   self.projection.append(ProjectionGate(views,data['video_cads'][case],w))
 def anchor_assignments(self,V):
  if not self.rows:return dict(face=np.empty(0,int),valid=np.empty(0,bool),z=np.empty(0))
  ss=scene(V,self.F);rr=np.array([a['ray']for a in self.rows]);ans=ss.cast_rays(o3d.core.Tensor(rr.astype(np.float32)),nthreads=1);z=ans['t_hit'].numpy();fid=ans['primitive_ids'].numpy().astype(np.int64);safe=np.clip(fid,0,len(self.F)-1);valid=np.isfinite(z)&(z>0)&(fid<len(self.F))&~self.cap[safe]
  for k,a in enumerate(self.rows):valid[k]&=z[k]<self.sources[a['source_index']]['cad_z005'][a['sample_index']]-.05
  X=np.array([a['world']for a in self.rows]);closest=ss.compute_closest_points(o3d.core.Tensor(X.astype(np.float32)),nthreads=1);bc=closest['primitive_uvs'].numpy();return dict(face=fid,valid=valid,z=np.where(valid,z,np.inf),closest_face=closest['primitive_ids'].numpy().astype(np.int64),closest_bary=np.c_[1-bc.sum(1),bc])
 def loss(self,q,b):
  V=q.detach().numpy();loss=q.sum()*0;parts={'mask':0.,'contour':0.,'anchor':0.}
  for j,f in enumerate(self.frames):
   if not self.frame_fit[j]:continue
   a,z=raster(q,self.F,self.small[j]['K'],f['C'],self.small[j]['shape']);sm=self.small[j];vis=torch.where(torch.isfinite(sm['cad_z']),torch.sigmoid((sm['cad_z']-z-.05)/.03),torch.ones_like(z));a=a*vis;y=sm['target'];known=sm['known'];fg=((a-y)**2*y).sum()/y.sum().clamp_min(1);bg=((a-y)**2*(1-y)*known).sum()/((1-y)*known).sum().clamp_min(1);L=self.fit_fw[j]*(fg+bg)*.5;loss=loss+L;parts['mask']+=float(L.detach())
  for gate in self.projection:
   pairs=gate.rebuild(dict(V=V,F=self.F));L=CFG['007']['explicit_contour_weight']*gate.loss(q,self.F,pairs)[0];loss=loss+L;parts['contour']+=float(L.detach())
  if self.rows and not self.control:
   L=CFG['hero_weight']*sparse_axial_loss(q,self.F,self.rows,self.anchor_assignments(V),CFG['hero_sigma_mm']);loss=loss+L;parts['anchor']=float(L.detach())
  self.last_parts=parts;return loss
 def evaluate(self,V,b,hero=True):
  ev=super().evaluate(V,b,hero=False);a=anchor_statistics(self.anchor_assignments(V)['z'],self.rows,CFG['hero_sigma_mm']);ev['anchors']=a;ev['summary']['contour_objective']=ev['summary']['objective'];ev['summary']['objective']+=0 if self.control else CFG['hero_weight']*a['complete_loss'];ev['summary']['anchor_fixed_N']=a['fixed_N'];ev['summary']['anchor_missing_N']=a['missing_N'];return ev
 def gate(self,new,old):
  a=new['summary'];b=old['summary'];why=[]
  if a['objective']>b['objective']+1e-9:why.append('CONTOUR_SPARSE_OBJECTIVE')
  if not self.control and new['anchors']['missing_N']>old['anchors']['missing_N']:why.append('FIXED_ANCHOR_MISSING')
  if not self.control and new['anchors']['complete_loss']>old['anchors']['complete_loss']+1e-9:why.append('FIXED_ANCHOR_COST')
  for n,o in zip(new['frames'],old['frames']):
   if n['role']!='FIT':continue
   ident=n['case']+':'+n['frame']
   if n['IoU']<o['IoU']-CFG['FIT_IoU_decrease_max']:why.append(ident+':FIT_MASK')
   for kind,pq in n['PQ'].items():
    if pq['mean_px']>o['PQ'][kind]['mean_px']+CFG['FIT_PQ_increase_max_px']:why.append(ident+':FIT_'+kind)
  return not why,why
 def optimize(self,V,b,hero=True,growth_nodes=None):
  graph=DeformationGraph(V,self.F,nodes=CFG['nodes'],neighbors=CFG['neighbors']);arap=SmoothARAP(V,self.F);ref=tt(V);w=torch.zeros((len(graph.node_ids),3),dtype=torch.float64,requires_grad=True);t=torch.zeros_like(w,requires_grad=True);opt=torch.optim.Adam([w,t],lr=CFG['learning_rate']);pin=torch.as_tensor(self.pin);logs=[]
  def mesh():return torch.where(pin[:,None],ref,graph.mesh(w,t))
  for step in range(CFG['Adam_steps_per_block']):
   opt.zero_grad();q=mesh();L=self.loss(q,b);ar=arap.energies(q,arap.rotations(q))[-1]/max(float(arap.mass.sum()),1e-8);reg=CFG['regularization_graph']*graph.energy(w,t)+CFG['regularization_arap']*ar+CFG['regularization_displacement']*((q-ref)**2).mean();total=L+reg;total.backward();grad=float(torch.linalg.vector_norm(t.grad));torch.nn.utils.clip_grad_norm_([w,t],1.);opt.step()
   with torch.no_grad():w.clamp_(-.08,.08);t.clamp_(-.4,.4)
   logs.append(dict(step=step,objective=float(total.detach()),gradient_translation_norm=grad,**self.last_parts,regularizer=float(reg.detach()),correspondence_rebuilt=True))
  return mesh().detach().numpy(),dict(rotation=w.detach().numpy(),translation=t.detach().numpy(),node_ids=graph.node_ids),logs,self.anchor_assignments(mesh().detach().numpy())
