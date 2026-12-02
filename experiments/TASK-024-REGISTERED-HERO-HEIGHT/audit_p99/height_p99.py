"""Exact maximum over vertices referenced by trusted triangles, in millimetres."""
import numpy as np

def measure(V,F,plane):
 V=np.asarray(V,float);F=np.asarray(F,int);p=np.asarray(plane,float)
 if p.shape!=(4,) or not np.isfinite(p).all() or np.linalg.norm(p[:3])<1e-10:raise ValueError('INVALID_BASE_PLANE')
 p=p/np.linalg.norm(p[:3]);used=np.unique(F)
 if not len(used) or not np.isfinite(V[used]).all():raise ValueError('EMPTY_OR_NONFINITE_TRUSTED_SURFACE')
 h=V[used]@p[:3]+p[3];i=int(used[np.argmax(h)]);maximum=float(np.max(h))
 return dict(height_mm=maximum,vertex_id=i,point_mm=V[i].tolist(),foot_mm=(V[i]-maximum*p[:3]).tolist(),plane=p.tolist(),vertex_p99_height_mm=float(np.percentile(h,99)),below_base_vertex_fraction=float(np.mean(h<0)))

def select_height(heights,jump_mm=.3):
 """P99 fallback only when the upper tail has a literal >0.3 mm empty interval."""
 h=np.sort(np.asarray(heights,float))
 if not len(h) or not np.isfinite(h).all():raise ValueError('INVALID_HEIGHT_SAMPLES')
 q=float(np.percentile(h,99));tail=np.r_[q,h[h>q]];delta=np.diff(tail)
 k=int(np.argmax(delta)) if len(delta) else 0;gap=float(delta[k]) if len(delta) else 0.;use=gap>jump_mm
 return dict(height_mm=q if use else float(h[-1]),raw_max_height_mm=float(h[-1]),p99_height_mm=q,max_minus_p99_mm=float(h[-1]-q),tail_gap_mm=gap,tail_gap_interval_mm=tail[k:k+2].tolist() if len(delta) else [q,q],above_gap_vertex_N=len(tail)-k-1 if len(delta) else 0,jump_threshold_mm=jump_mm,use_p99=use,height_method='P99_AFTER_TAIL_JUMP' if use else 'MAX_NO_TAIL_JUMP')
