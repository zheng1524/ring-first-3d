"""B1-guided foreground axial patch field. Frozen cameras/background, no GT."""
import numpy as np
import torch

def basis(uv,center,scale,centers):
 p=(np.asarray(uv)-center)/scale
 d=((p[:,None]-centers[None])**2).sum(-1)
 k=np.exp(-d/(2*.75**2));return k/np.maximum(k.sum(1,keepdims=True),1e-15)

def apply_field(uv,pars):
 if pars.get('status')=='INSUFFICIENT':return np.zeros(len(uv))
 B=basis(uv,np.asarray(pars['center']),np.asarray(pars['scale']),np.asarray(pars['centers']))
 # Compact support protects unsampled distant foreground from extrapolation.
 p=(np.asarray(uv)-pars['center'])/pars['scale'];taper=np.clip(2-np.max(abs(p),axis=1),0,1)
 return np.clip(pars['scalar_mm']+B@np.asarray(pars['coefficients_mm']),-.2,.2)*taper*pars.get('accepted_scale',1.)

def fit_field(uv,target_delta,valid,allow_patch=True):
 valid=np.asarray(valid,bool)&np.isfinite(target_delta);N=int(valid.sum())
 if N<12:return np.zeros(len(uv)),{'status':'INSUFFICIENT'},dict(status='INSUFFICIENT',valid_N=N,steps=0,Body_target_read=True)
 uv=np.asarray(uv,float);y=np.asarray(target_delta)[valid];lo=uv[valid].min(0);hi=uv[valid].max(0);center=(lo+hi)/2;scale=np.maximum((hi-lo)/2,1e-4)
 centers=np.stack(np.meshgrid([-1.,0.,1.],[-1.,0.,1.]),-1).reshape(-1,2)
 scalar=float(np.clip(np.median(y),-.05,.05));params=dict(center=center,scale=scale,centers=centers,scalar_mm=scalar,coefficients_mm=np.zeros(9),status='SCALAR')
 scalar_field=apply_field(uv,params);before=float(np.mean(abs(y)));trigger=float(np.mean(abs(y-scalar_field[valid])))>.1
 steps=[]
 if allow_patch and trigger:
  B=torch.as_tensor(basis(uv[valid],center,scale,centers),dtype=torch.float64);target=torch.as_tensor(y,dtype=torch.float64)
  coef=torch.zeros(9,dtype=torch.float64,requires_grad=True);opt=torch.optim.Adam([coef],lr=.008)
  for k in range(60):
   opt.zero_grad();delta=torch.clamp(scalar+B@coef,-.2,.2);err=(delta-target)/.2
   smooth=coef.reshape(3,3);reg=.1*(delta/.12).square().mean()+.25*((smooth[1:]-smooth[:-1]).square().mean()+(smooth[:,1:]-smooth[:,:-1]).square().mean())/.12**2
   loss=(torch.sqrt(1+err.square())-1).mean()+reg;loss.backward();opt.step()
   with torch.no_grad():coef.clamp_(-.15,.15)
   steps.append(dict(step=k,objective=float(loss.detach()),regularizer=float(reg.detach())))
  params.update(coefficients_mm=coef.detach().numpy(),status='REGULARIZED_PATCH')
 field=apply_field(uv,params)
 return field,params,dict(status=params['status'],valid_N=N,steps=len(steps),Body_target_read=True,before_MAE_mm=before,scalar_MAE_mm=float(np.mean(abs(y-scalar_field[valid]))),after_MAE_mm=float(np.mean(abs(y-field[valid]))),max_axial_shift_mm=float(abs(field).max()),optimizer_steps=steps)

def propose(dm,V,b):
 """Correspondences explicitly computed from the accepted B1 V, never P0."""
 from bootstrap006 import hashlib,project,cast,rays
 from alignment003 import source_mesh
 corr,_=dm.correspondences(V,b);fields=[];params=[];rows=[]
 for i,(s,a) in enumerate(zip(dm.sources,corr)):
  if not dm.source_fit[i]:
   fields.append(np.zeros(len(s['D'])));params.append({'status':'INSUFFICIENT'});rows.append(dict(source_id=s['meta']['source_id'],status='HELD_SOURCE_UNCHANGED',steps=0));continue
  valid=a['valid'];target=a['axial_z']+b[i]-s['D'];delta,par,info=fit_field(s['uv'],target,valid)
  # Every source ray remains on the same camera pixel. Candidate behind Ring is not moved.
  aligned=s['D']-b[i]+delta;bad=(aligned<=0)|(aligned>=s['cad_z005']-.05)
  if np.any(bad&valid):delta[:]=0;par={'status':'INSUFFICIENT'};info['status']='REJECT_SOURCE_RING_OR_NONPOSITIVE'
  # Check every original trusted HERO mesh vertex, not only 64 sampled rays.
  full=source_mesh(s,b[i]);ids=np.unique(full['F']);X=full['V'][ids];uv,z=project(X,s['K'],s['C']);dz=apply_field(uv,par);cz=cast(dm.cadscenes[s['meta']['case']],rays(uv,s['K'],s['C']))[0]
  alpha=1.
  while np.any(((z+alpha*dz>=cz-.05)&(z<cz-.05))|(z+alpha*dz<=0)) and alpha>0:
   alpha=alpha/2 if alpha>1/16 else 0.
  par['accepted_scale']=alpha;delta*=alpha
  info.update(full_trusted_vertex_N=len(ids),full_mesh_Ring_scale=alpha,full_mesh_max_axial_shift_mm=float(np.max(abs(dz*alpha))))
  fields.append(delta);params.append(par);rows.append(dict(source_id=s['meta']['source_id'],case=s['meta']['case'],FIT_source=True,**info))
 return fields,params,dict(uses_Body_target=True,Body_input_sha256=hashlib.sha256(np.ascontiguousarray(V).tobytes()).hexdigest(),background_unchanged=True,camera_unchanged=True,GT_read=False,sources=rows,steps=sum(r['steps']for r in rows))

def aligned_data(data,fields):
 return dict(data,sources=[dict(s,D=np.asarray(s['D'])+delta)for s,delta in zip(data['sources'],fields)])
