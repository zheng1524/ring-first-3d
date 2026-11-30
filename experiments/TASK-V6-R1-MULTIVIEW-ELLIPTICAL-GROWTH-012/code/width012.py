"""Spatially broad 011 roots and transverse FIT gap width in physical mm."""
from pathlib import Path
import sys

import cv2
import numpy as np

T12=Path(__file__).resolve().parents[1]
for directory in (T12.parent/'TASK-V6-R1-FAST-BROAD-ROOT-GROWTH-011/code',
                  T12.parent/'TASK-V6-R1-CONTOUR-SPARSE-HERO-GROWTH-007/code'):
    if str(directory) not in sys.path:sys.path.insert(0,str(directory))
from sweep007 import _legacy_jacobian


def spatial_roots(roots,limit=8):
    """Choose root positions by coverage, retaining the first evidence-ranked root."""
    if not roots:return []
    chosen=[0]
    while len(chosen)<min(limit,len(roots)):
        def score(i):
            point=np.asarray(roots[i]['root_mm'],float)
            minimum=min(float(np.linalg.norm(point-np.asarray(roots[j]['root_mm'],float))) for j in chosen)
            support=np.log1p(len(roots[i].get('support_views',[])))
            return minimum+.05*support
        available=[i for i in range(len(roots)) if i not in chosen]
        chosen.append(max(available,key=lambda i:(score(i),-i)))
    return chosen


def transverse_width(root,evidence,near_px=32.):
    """Observed missing-component half-span divided by calibrated cross-axis px/mm."""
    point=np.asarray(root['root_mm'],float)
    direction=np.asarray(root['direction'],float)
    direction/=max(np.linalg.norm(direction),1e-12)
    basis=np.eye(3)[int(np.argmin(abs(direction)))]
    e1=basis-(basis@direction)*direction;e1/=max(np.linalg.norm(e1),1e-12)
    e2=np.cross(direction,e1);e2/=max(np.linalg.norm(e2),1e-12)
    views={view['id']:view for gate in evidence.gates for view in gate.views}
    jacobian=_legacy_jacobian();rows=[]
    for uid in root['support_views']:
        if uid not in views or uid not in evidence.base:continue
        view=views[uid];K=np.asarray(view['K'],float);C=np.asarray(view['C'],float)
        local=(point-C[:3,3])@C[:3,:3]
        if local[2]<=0:continue
        uv=(local@K.T)[:2]/(local@K.T)[2]
        J=jacobian(point,K,C)
        projected=J@direction
        if not np.isfinite(J).all() or np.linalg.norm(projected)<1e-6:continue
        transverse=np.array([-projected[1],projected[0]])/np.linalg.norm(projected)
        pixels_per_mm=float(np.hypot(transverse@(J@e1),transverse@(J@e2)))
        if pixels_per_mm<1e-6:continue
        mask=np.asarray(evidence.base[uid]['R_plus'],bool).astype(np.uint8)
        count,labels,stats,centroids=cv2.connectedComponentsWithStats(mask,8)
        choices=[]
        for comp in range(1,count):
            if stats[comp,cv2.CC_STAT_AREA]<2:continue
            ys,xs=np.where(labels==comp)
            distance=float(np.min(np.linalg.norm(np.c_[xs,ys]-uv,axis=1)))
            if distance<=near_px:choices.append((distance,comp,xs,ys))
        if not choices:continue
        _,comp,xs,ys=min(choices,key=lambda row:row[0])
        transverse_pixels=(np.c_[xs,ys]-uv)@transverse
        half_px=float(np.quantile(np.abs(transverse_pixels),.85))
        estimate=half_px/pixels_per_mm
        if not np.isfinite(estimate) or estimate<=0:continue
        rows.append(dict(view=uid,video=view['video'],component_pixels_N=int(len(xs)),
                         transverse_half_width_px=half_px,
                         transverse_pixel_per_mm=pixels_per_mm,
                         semiaxis_estimate_mm=float(estimate)))
    if not rows:
        return dict(status='WIDTH_NOT_EVALUABLE',view_N=0,semiaxis_estimate_mm=None,
                    interval_mm=None,per_view=[])
    estimates=np.asarray([row['semiaxis_estimate_mm'] for row in rows])
    center=float(np.median(estimates))
    lower=float(max(.05,np.quantile(estimates,.25)*.7))
    upper=float(min(2.5,np.quantile(estimates,.75)*1.5))
    return dict(status='OBSERVED_METRIC_WIDTH',view_N=len(rows),
                semiaxis_estimate_mm=center,interval_mm=[lower,max(lower,upper)],per_view=rows)
