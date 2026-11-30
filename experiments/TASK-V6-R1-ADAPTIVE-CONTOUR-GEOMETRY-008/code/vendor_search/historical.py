"""Exact historical function bodies. See SOURCE_MANIFEST.json."""
import numpy as np
import torch
def tensor(x,dtype):
 return torch.as_tensor(x,dtype=dtype)

def state_equal(a,b):
 if isinstance(a,dict):return a.keys()==b.keys()and all(state_equal(a[k],b[k])for k in a)
 if isinstance(a,(list,tuple)):return len(a)==len(b)and all(state_equal(x,y)for x,y in zip(a,b))
 if torch.is_tensor(a):return torch.equal(a,b)
 return a==b

def local_directions(ch,before,grad):
 g=grad.detach().cpu().numpy();scores=np.linalg.norm(g,axis=1);F=ch.c.F;edges=np.unique(np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1),axis=0);adj=[set()for _ in g]
 for a,b in edges:adj[a].add(b);adj[b].add(a)
 selected=set();out=[]
 for ix in np.argsort(-scores):
  if ix in selected:continue
  core={int(ix)};band=set(core)
  for _ in range(2):band|=set(j for i in list(band)for j in adj[i])
  selected|=band;mask=np.zeros(len(g));mask[list(band)]=1;dg=-.02*grad*tensor(mask[:,None],torch.float64);out.append(('LOCAL_'+str(len(out)),dg))
  if len(out)>=4:break
 return out

def local_normalized(ch,before,grad):
 old=ch.vertices(before).detach()
 result=[]
 for key,d in local_directions(ch,before,grad):
  move=float((ch.vertices(before+d).detach()-old).norm(dim=1).max())
  if move>1e-15:result.append((key+'_TAU_NORMALIZED',d*(ch.tau/move)))
 return result

