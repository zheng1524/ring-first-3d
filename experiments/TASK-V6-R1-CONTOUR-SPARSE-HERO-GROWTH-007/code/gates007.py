"""Historical nonworsening CAD checks plus exact retained multi-face provenance."""
import numpy as np

def preserved_probes(oldF,newF,cp,op,ip,removed,epsilon=1e-5):
 lookup={tuple(f):i for i,f in enumerate(oldF)};why=[];kept=set()
 if cp.shape[1:]!=op.shape[1:]or op.shape!=ip.shape:return ['PROBE_DOMAIN_CHANGED']
 for j,f in enumerate(newF):
  i=lookup.get(tuple(f))
  if i is None:
   if np.any(cp[j]>epsilon):why.append('NEW_SURFACE_RING_PENETRATION')
  else:
   kept.add(i)
   if np.any(cp[j]>np.minimum(op[i],ip[i])+epsilon):why.append('PRESERVED_RING_WORSENING')
 if set(range(len(oldF)))-kept!=set(removed):why.append('UNDECLARED_REMOVAL')
 return sorted(set(why))

def geometry_gate(candidate,current,initial,body,oldbody,removed=None):
 from run005 import gate_all
 ok,why=gate_all(candidate,current,initial)
 if removed is not None:
  for case,g in candidate['per_video'].items():
   rg=g['material_ring'];old=current['per_video'][case]['material_ring'];first=initial['per_video'][case]['material_ring'];eps=max(1e-5,rg['epsilon_mm'],old['epsilon_mm'],first['epsilon_mm'])
   why += [case+':'+x for x in preserved_probes(oldbody['F'],body['F'],np.asarray(rg['probe_penetration_mm']),np.asarray(old['probe_penetration_mm']),np.asarray(first['probe_penetration_mm']),removed,eps)]
 return not why,sorted(set(why))

def ring_image_gate(new,old):
 previous={(r['case'],r['frame']):r for r in old};return [r['case']+':'+r['frame']+':RING_IMAGE_OCCLUSION'for r in new if r['role']=='FIT'and r['front_conflict_N']>previous[r['case'],r['frame']]['front_conflict_N']]
