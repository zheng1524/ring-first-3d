"""Small, tested adapters for connected surface neighborhoods and fixed evidence."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

def geodesic_distances(V,F,seed):
    edges=np.unique(np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),axis=1),axis=0)
    w=np.linalg.norm(V[edges[:,0]]-V[edges[:,1]],axis=1)
    graph=coo_matrix((np.r_[w,w],(np.r_[edges[:,0],edges[:,1]],np.r_[edges[:,1],edges[:,0]])),shape=(len(V),len(V))).tocsr()
    return dijkstra(graph,directed=False,indices=int(seed))

def balanced_mean(rows,key):
    if not rows:return float('nan')
    return float(np.mean([np.mean([np.mean([r[key] for r in rows if r['video']==v and r['bin']==b]) for b in sorted({r['bin'] for r in rows if r['video']==v})]) for v in sorted({r['video'] for r in rows})]))

def window_changes(before,after,target,known,roi):
    added=after&~before&known;lost=before&~after&known
    return dict(filled_polyp_px=int((added&target&roi).sum()),new_background_px=int((added&~target&roi).sum()),
                lost_polyp_px=int((lost&target&roi).sum()),removed_background_px=int((lost&~target&roi).sum()),
                neighbor_lost_polyp_px=int((lost&target&~roi).sum()),neighbor_new_background_px=int((added&~target&~roi).sum()))

def depth_turn(direction,terms,max_degrees=20.):
    d=np.asarray(direction,float);d=d/np.linalg.norm(d)
    if not terms:return d.copy()
    move=sum(float(t['weight'])*float(t['error'])*np.asarray(t['axis']) for t in terms)/sum(t['weight'] for t in terms)
    move-=move@d*d
    n=np.linalg.norm(move)
    if n<1e-12:return d.copy()
    move*=min(1.,np.tan(np.deg2rad(max_degrees))/n)
    return (d+move)/np.linalg.norm(d+move)

def identity_ledger(original):
    rows=[dict(r) for r in original]
    assert len({r['original_frame_ID'] for r in rows})==len(rows), 'DUPLICATE_ORIGINAL_FRAME'
    lookup={(r['video'],r['frame_id']):r for r in rows if r.get('frame_id')}
    return rows,lookup

def _basis(root):
    d=np.asarray(root['direction'],float);d=d/np.linalg.norm(d);b=np.eye(3)[np.argmin(abs(d))];e=b-(b@d)*d;e/=np.linalg.norm(e)
    return d,e,np.cross(d,e)

def parameter_direction(root,p):
    d,e,f=_basis(root);v=d+np.tan(np.deg2rad(p['yaw_deg']))*e+np.tan(np.deg2rad(p['pitch_deg']))*f
    return v/np.linalg.norm(v)

def turned_parameters(root,p,after):
    d,e,f=_basis(root);a=np.asarray(after,float);a/=np.linalg.norm(a);v=parameter_direction(root,p)
    axis=np.cross(d,a);s=np.linalg.norm(axis);c=float(np.clip(d@a,-1,1))
    if s>1e-12:
        axis/=s;v=v*c+np.cross(axis,v)*s+axis*(axis@v)*(1-c)
    if v@d<=0:raise ValueError('HERO_TURN_OUTSIDE_ORIGINAL_CHART')
    return dict(p,yaw_deg=float(np.degrees(np.arctan2(v@e,v@d))),pitch_deg=float(np.degrees(np.arctan2(v@f,v@d))))

def finite_number(x):
    return isinstance(x,(float,int,np.number)) and bool(np.isfinite(x))

def local_gain(local):
    return float(local['before_px']-local['after_px']) if finite_number(local.get('before_px')) and finite_number(local.get('after_px')) else 0.
