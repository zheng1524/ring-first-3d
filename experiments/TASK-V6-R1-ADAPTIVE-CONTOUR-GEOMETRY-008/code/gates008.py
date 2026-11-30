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

def mapped_probe_limits(cp,op,ip,F,oldF,firstF,epsilon):
 """All three face domains aligned explicitly; new faces have zero allowance."""
 if cp.shape[1:]!=op.shape[1:]or cp.shape[1:]!=ip.shape[1:]:return ['FIXED_PROBE_DOMAIN_CHANGED']
 if len(cp)!=len(F)or len(op)!=len(oldF)or len(ip)!=len(firstF):return ['FACE_PROBE_IDENTITY_MISMATCH']
 old={tuple(f):i for i,f in enumerate(oldF)};first={tuple(f):i for i,f in enumerate(firstF)};why=[]
 for j,f in enumerate(F):
  key=tuple(f);a=op[old[key]]if key in old else np.zeros(cp.shape[1:]);b=ip[first[key]]if key in first else np.zeros(cp.shape[1:])
  if np.any(cp[j]>np.minimum(a,b)+epsilon):why.append('MAPPED_FIXED_PROBE_NEW_OR_WORSENING_PENETRATION')
 return sorted(set(why))

def geometry_gate(candidate,current,initial,body,oldbody,removed=None,initialbody=None):
 """005 aggregate+reverse checks, always mapped014/007 fixed material probes.

 Energy-only comparison unit conversion makes legacy1e-7 equal1e-6 mm^4;
 all saved metrics retain physical units. No probe tolerance is relaxed.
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
 _,why=legacy(compared(candidate),compared(current),compared(initial),body,oldbody,None)
 if initialbody is None:
  same=all(current['per_video'][k]['material_topology_sha256']==initial['per_video'][k]['material_topology_sha256']for k in current['per_video'])
  if not same:return False,sorted(set(why+['INITIAL_FACE_IDENTITY_REQUIRED']))
  initialbody=oldbody
 for k,g in candidate['per_video'].items():
  c,o,i=[x['per_video'][k]['material_ring']for x in [candidate,current,initial]];epsilon=max(1e-5,c['epsilon_mm'],o['epsilon_mm'],i['epsilon_mm'])
  why += [k+':'+r for r in mapped_probe_limits(np.asarray(c['probe_penetration_mm']),np.asarray(o['probe_penetration_mm']),np.asarray(i['probe_penetration_mm']),body['F'],oldbody['F'],initialbody['F'],epsilon)]
 if removed is not None:
  keys={tuple(f)for f in body['F']};actual={j for j,f in enumerate(oldbody['F'])if tuple(f)not in keys}
  if actual!=set(removed):why.append('UNDECLARED_REMOVAL')
 return not why,sorted(set(why))
