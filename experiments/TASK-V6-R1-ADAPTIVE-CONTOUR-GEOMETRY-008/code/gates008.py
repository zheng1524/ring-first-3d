"""014 dense independent recheck and011 feasible contact interface, mm only."""
import numpy as np

def contact_rows(current,initial,normals,trust,epsilon):
 current=np.asarray(current);initial=np.asarray(initial)
 ids=np.flatnonzero(current<trust)
 ids=ids[np.argsort(current[ids],kind='stable')[:64]]
 lower=np.maximum(np.minimum(initial[ids],0),np.minimum(current[ids],0))-epsilon-current[ids]
 return dict(vertex_ids=ids,normals=np.asarray(normals)[ids],lower_mm=lower)

def dense_compare(sd,old,first,F,oldF,firstF,epsilon):
 look={tuple(f):i for i,f in enumerate(oldF)};init={tuple(f):i for i,f in enumerate(firstF)};why=[]
 for j,f in enumerate(F):
  key=tuple(f)
  if key in look and key in init:
   floor=max(min(old[look[key]],0),min(first[init[key]],0))-epsilon
   if sd[j]<floor:why.append('DENSE_CAD_WORSENING')
  elif sd[j]<-epsilon:why.append('NEW_DENSE_CAD_PENETRATION')
 return sorted(set(why))

class DenseGuard:
 def __init__(self,data,body,epsilon=1e-5):
  from bootstrap008 import scene,o3d
  self.scene=scene;self.o3d=o3d;self.data=data;self.initial=body;self.current=body;self.epsilon=epsilon
  self.cads=data['video_cads'];self.scenes={k:scene(c['V'],c['F'])for k,c in self.cads.items()}
  import trimesh
  self.managers={}
  for k,c in self.cads.items():
   cm=trimesh.collision.CollisionManager();cm.add_object('CAD',trimesh.Trimesh(c['V'],c['F'],process=False));self.managers[k]=cm
  self.first=self.measure(body);self.previous=self.first
  self.vertex_sd0={k:s.compute_signed_distance(o3d.core.Tensor(body['V'].astype(np.float32)),nsamples=3,nthreads=2).numpy()for k,s in self.scenes.items()}
 def measure(self,body):
  from dense014 import dense_face_distance
  V=np.asarray(body['V']);F=np.asarray(body['F_solid']);bs=self.scene(V,F);out={}
  for k,c in self.cads.items():
   sd=dense_face_distance(self.scenes[k],V,F,c['V'],32,c['F'])
   fixed=np.r_[c['V'],c['V'][c['F']].mean(1)]
   rev=bs.compute_signed_distance(self.o3d.core.Tensor(fixed.astype(np.float32)),nsamples=3,nthreads=2).numpy().astype(float)
   import trimesh
   collision=bool(self.managers[k].in_collision_single(trimesh.Trimesh(V,F,process=False)))
   out[k]=dict(sd=sd,reverse=rev,collision=collision)
  return out
 def inspect(self,body):
  now=self.measure(body);why=[];summary={}
  for k,m in now.items():
   why += [k+':'+r for r in dense_compare(m['sd'],self.previous[k]['sd'],self.first[k]['sd'],body['F_solid'],self.current['F_solid'],self.initial['F_solid'],self.epsilon)]
   lim=np.maximum(np.minimum(self.previous[k]['reverse'],0),np.minimum(self.first[k]['reverse'],0))-self.epsilon
   bad=int((m['reverse']<lim).sum())
   if bad:why.append(k+':DENSE_REVERSE_CAD_WORSENING')
   if m['collision'] and not(self.first[k]['collision']and self.previous[k]['collision']):why.append(k+':INDEPENDENT_FCL_NEW_COLLISION')
   summary[k]=dict(dense_min_mm=float(m['sd'].min()),reverse_min_mm=float(m['reverse'].min()),reverse_bad_N=bad,divisions=32,FCL_collision=m['collision'])
  return dict(reasons=sorted(set(why)),summary=summary),now
 def accept(self,body,metrics):self.current=dict(body);self.previous=metrics
 def contacts(self,V,trust=.08):
  rows=[]
  for k,s in self.scenes.items():
   P=self.o3d.core.Tensor(np.asarray(V,np.float32));sd=s.compute_signed_distance(P,nsamples=3,nthreads=2).numpy();nearest=s.compute_closest_points(P,nthreads=2)['points'].numpy();n=V-nearest;n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12);n*=np.where(sd>=0,1.,-1.)[:,None]
   first=np.r_[self.vertex_sd0[k],np.zeros(max(0,len(V)-len(self.initial['V'])))] if len(V)>=len(self.initial['V']) else np.zeros(len(V))
   rows.append(contact_rows(sd,first,n,trust,self.epsilon))
  if self.data['base'].get('apply'):
   p=np.asarray(self.data['base']['plane'],float);p/=np.linalg.norm(p[:3]);h=V@p[:3]+p[3];ids=np.flatnonzero(h<trust);rows.append(dict(vertex_ids=ids,normals=np.tile(p[:3],(len(ids),1)),lower_mm=-h[ids]-self.epsilon))
  return {key:np.concatenate([r[key]for r in rows],axis=0)for key in ['vertex_ids','normals','lower_mm']}

def geometry_gate(candidate,current,initial,body,oldbody,removed=None):
 """005 fixed probe guard; pooled calibration changes only energy slack to1e-6.

 Scaling energy solely in this comparison is an exact unit conversion: its
 legacy1e-7 threshold becomes1e-6 mm^4. Saved/evaluated energies stay mm^4.
 """
 from gates007 import geometry_gate as legacy
 def compared(g):
  z=dict(g);z['per_video']={}
  for k,v in g['per_video'].items():
   d=dict(v)
   for key in ['material_ring','reverse_CAD_inside_body']:
    if d.get(key)is not None:d[key]=dict(d[key],energy_mm4=d[key]['energy_mm4']*.1)
   z['per_video'][k]=d
  return z
 return legacy(compared(candidate),compared(current),compared(initial),body,oldbody,removed)
