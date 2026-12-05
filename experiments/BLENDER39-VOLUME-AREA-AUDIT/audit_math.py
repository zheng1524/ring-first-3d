"""Millimetre triangle geometry and design-weighted out-of-design statistics."""
from collections import Counter
import numpy as np

def mesh_metrics(vertices_mm, faces):
    v=np.asarray(vertices_mm,dtype=np.float64); f=np.asarray(faces,dtype=np.int64)
    used=np.unique(f); points=v[used]
    t=v[f]
    area=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)/2
    # A nearby reference avoids cancellation; for closed surfaces the result is translation invariant.
    c=t-points.mean(axis=0)
    signed=float(np.einsum('ij,ij->i',c[:,0],np.cross(c[:,1],c[:,2])).sum()/6)
    directed=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
    undirected=np.sort(directed,axis=1)
    _, inverse, counts=np.unique(undirected,axis=0,return_inverse=True,return_counts=True)
    directions=np.where(directed[:,0]<directed[:,1],1,-1)
    balance=np.bincount(inverse,weights=directions,minlength=len(counts))
    boundary=int(np.sum(counts==1)); nonmanifold=int(np.sum(counts>2))
    inconsistent=int(np.sum((counts==2)&(balance!=0)))
    degenerate=int(np.sum(area<=1e-14))
    # Zero-area triangles contribute zero; flag them but do not repair a closed oriented mesh.
    valid=not (boundary or nonmanifold or inconsistent) and signed>0
    return dict(H_GT_mm=float(np.ptp(points[:,2])),V_GT_mm3=signed if valid else float('nan'),
                S_GT_mm2=float(area.sum()),signed_volume_mm3=signed,
                volume_status='VALID_CLOSED_ORIENTED' if valid else 'NOT_EVALUABLE_TOPOLOGY_OR_ORIENTATION',
                n_vertices=len(v),n_used_vertices=len(used),n_faces=len(f),boundary_edges=boundary,
                nonmanifold_edges=nonmanifold,inconsistent_edges=inconsistent,degenerate_faces=degenerate,
                dimensions_mm=np.ptp(points,axis=0).tolist(),bounds_mm=[points.min(axis=0).tolist(),points.max(axis=0).tolist()])

def training(rows,held_out):
    data=[r for r in rows if r['design_id']!=held_out]
    count=Counter(r['design_id'] for r in data)
    weights=np.array([1/count[r['design_id']] for r in data])
    return data,weights,sorted(count)

def fit_fold(rows,held_out):
    data,w,ids=training(rows,held_out)
    x=np.array([np.log(r['H']/r['D']) for r in data])
    y=np.array([np.log(r['S']/r['D']**2) for r in data])
    X=np.column_stack([np.ones(len(data)),x])
    beta,_,rank,_=np.linalg.lstsq(X*np.sqrt(w[:,None]),y*np.sqrt(w),rcond=None)
    if rank!=2: raise ValueError('NOT_EVALUABLE_RANK_DEFICIENT')
    return float(beta[0]),float(beta[1]),ids

def fit_intercept(rows,held_out):
    data,w,_=training(rows,held_out)
    return float(np.average([np.log(r['S']/r['D']**2) for r in data],weights=w))

def summarize(absolute_errors,ape_pct,designs):
    ae=np.asarray(absolute_errors); pe=np.asarray(ape_pct); d=np.asarray(designs)
    ids=sorted(set(designs))
    return dict(n_groups=len(d),n_designs=len(ids),design_MAE=float(np.mean([ae[d==i].mean() for i in ids])),
                design_MedAPE_pct=float(np.median([np.median(pe[d==i]) for i in ids])),
                group_MAE=float(ae.mean()),group_MedAPE_pct=float(np.median(pe)))
