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


def fit_axis_widths(rows):
    """Fit squared ellipse semiaxes from one transverse constraint per direction bin."""
    grouped={}
    for row in rows:
        grouped.setdefault((row['video'],str(row['direction_bin'])),[]).append(row)
    summaries=[]
    for (video,bin_id),members in sorted(grouped.items()):
        projection=np.median([m['axis_projection_px_per_mm'] for m in members],axis=0)
        half_px=float(np.median([m['transverse_half_width_px'] for m in members]))
        summaries.append(dict(video=video,direction_bin=bin_id,view_N=len(members),
                              axis_projection_px_per_mm=np.asarray(projection,float).tolist(),
                              transverse_half_width_px=half_px))
    if len(summaries)<2:
        return dict(status='AXES_UNDERDETERMINED',axes_mm=None,axis_intervals_mm=None,
                    direction_bin_N=len(summaries),per_bin=summaries)
    A=np.asarray([np.square(row['axis_projection_px_per_mm']) for row in summaries],float)
    y=np.asarray([row['transverse_half_width_px']**2 for row in summaries],float)
    counts={video:sum(row['video']==video for row in summaries) for video in {x['video'] for x in summaries}}
    weights=np.asarray([1./np.sqrt(counts[row['video']]) for row in summaries])
    singular=np.linalg.svd(A*weights[:,None],compute_uv=False)
    condition=float(singular[0]/max(singular[-1],1e-12))
    if singular[-1]<1e-8 or condition>20.:
        return dict(status='AXES_UNDERDETERMINED',axes_mm=None,axis_intervals_mm=None,
                    direction_bin_N=len(summaries),fit_condition=condition,per_bin=summaries)
    squared=np.linalg.lstsq(A*weights[:,None],y*weights,rcond=None)[0]
    if np.any(squared<=0) or not np.isfinite(squared).all():
        return dict(status='AXES_CONTRADICTORY',axes_mm=None,axis_intervals_mm=None,
                    direction_bin_N=len(summaries),fit_condition=condition,per_bin=summaries)
    axes=np.sqrt(squared)
    if np.any((axes<.05)|(axes>2.5)):
        return dict(status='AXES_OUT_OF_SEARCH_RANGE',axes_mm=None,axis_intervals_mm=None,
                    raw_fitted_axes_mm=axes.tolist(),direction_bin_N=len(summaries),
                    fit_condition=condition,per_bin=summaries)
    residual=float(np.sqrt(np.mean(np.square((A@squared-y)/np.maximum(y,1e-9)))))
    if residual>.5:
        return dict(status='AXES_CONTRADICTORY',axes_mm=None,axis_intervals_mm=None,
                    direction_bin_N=len(summaries),fit_condition=condition,
                    relative_width_residual=residual,per_bin=summaries)
    uncertainty=min(.65,max(.30,residual+.2))
    intervals=[[float(max(.05,a*(1.-uncertainty))),float(min(2.5,a*(1.+uncertainty)))] for a in axes]
    return dict(status='MULTIVIEW_AXIS_FIT',axes_mm=np.clip(axes,.05,2.5).tolist(),
                axis_intervals_mm=intervals,direction_bin_N=len(summaries),
                fit_condition=condition,relative_width_residual=residual,per_bin=summaries)


def transverse_width(root,evidence,near_px=32.):
    """Observed missing-component half-span divided by calibrated cross-axis px/mm."""
    point=np.asarray(root['root_mm'],float)
    direction=np.asarray(root['direction'],float)
    direction/=max(np.linalg.norm(direction),1e-12)
    basis=np.eye(3)[int(np.argmin(abs(direction)))]
    e1=basis-(basis@direction)*direction;e1/=max(np.linalg.norm(e1),1e-12)
    e2=np.cross(direction,e1);e2/=max(np.linalg.norm(e2),1e-12)
    views={view['id']:view for gate in evidence.gates for view in gate.views}
    bins={uid:row['bin'] for row in getattr(evidence,'bins',[]) for uid in row['views']}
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
                         direction_bin=bins.get(uid,uid),
                         transverse_half_width_px=half_px,
                         axis_projection_px_per_mm=[float(abs(transverse@(J@e1))),
                                                    float(abs(transverse@(J@e2)))],
                         transverse_pixel_per_mm=pixels_per_mm,
                         semiaxis_estimate_mm=float(estimate)))
    if not rows:
        return dict(status='WIDTH_NOT_EVALUABLE',view_N=0,semiaxis_estimate_mm=None,
                    interval_mm=None,per_view=[])
    estimates=np.asarray([row['semiaxis_estimate_mm'] for row in rows])
    center=float(np.median(estimates))
    lower=float(min(2.5,max(.05,np.quantile(estimates,.25)*.7)))
    upper=float(min(2.5,max(lower,np.quantile(estimates,.75)*1.5)))
    fitted=fit_axis_widths(rows)
    if fitted['axes_mm'] is None:
        fitted['axes_mm']=[float(min(2.5,center))]*2
        fitted['axis_intervals_mm']=[[lower,upper],[lower,upper]]
    return dict(status='OBSERVED_METRIC_WIDTH',view_N=len(rows),
                semiaxis_estimate_mm=center,interval_mm=[lower,upper],
                axis_evidence=fitted,axes_mm=fitted['axes_mm'],
                axis_intervals_mm=fitted['axis_intervals_mm'],per_view=rows)
