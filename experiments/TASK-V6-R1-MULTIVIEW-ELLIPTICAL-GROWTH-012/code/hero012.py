"""007-qualified native HERO overlap and source-balanced relative surface slopes."""
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
import sys

import numpy as np

T12=Path(__file__).resolve().parents[1]
T7=T12.parent/'TASK-V6-R1-CONTOUR-SPARSE-HERO-GROWTH-007/code'
if str(T7) not in sys.path:sys.path.insert(0,str(T7))
from anchors007 import _local


def _overlap(a,b):
    aa=set(a or []);bb=set(b or [])
    return len(aa&bb)/len(aa|bb) if aa and bb else 0.


def trusted_anchor_rows(anchors):
    """Retain 007 quality-pass pixels even when its 48-anchor budget pruned them."""
    budget_only={'SOURCE_BUDGET','STRATIFIED_TOTAL_BUDGET'}
    return [row for row in anchors['candidates']
            if row.get('quality',0.)>0 and set(row['rejection_reasons'])<=budget_only]


def admitted_source_degrees(rows):
    sources={int(row['source_index']):row for row in rows}
    return {index:sum(other['video']==row['video'] and
                      _overlap(row['parent_ids'],other['parent_ids'])>=.5
                      for other in sources.values())
            for index,row in sources.items()}


def local_native_gradient(depth,uv,axis):
    residual,gradient,available=_local(np.asarray(depth,float),np.asarray(uv,float).reshape(1,2))
    if not available[0]:
        return dict(status='LOCAL_PLANE_UNAVAILABLE',slope_mm_per_px=None)
    if not np.isfinite(residual[0]) or residual[0]>.15:
        return dict(status='LOCAL_DEPTH_DISCONTINUITY',slope_mm_per_px=None,
                    plane_residual_p90_mm=float(residual[0]))
    return dict(status='TRUSTED_LOCAL_PLANE',slope_mm_per_px=float(gradient[0]@np.asarray(axis,float)),
                plane_residual_p90_mm=float(residual[0]))


@lru_cache(maxsize=128)
def native_depth(path):
    with np.load(path) as raw:
        return np.asarray(raw['depth_mm']).copy()


def relative_gradient_score(rows):
    """Compare per-source slope only; source constant depth shifts cancel."""
    grouped=defaultdict(list)
    for row in rows:
        if row.get('quality',0.)>0 and all(np.isfinite(row[k]) for k in ('axis_px','observed_mm','candidate_mm')):
            grouped[row['source_id']].append(row)
    sources=[]
    for name,points in sorted(grouped.items()):
        x=np.asarray([p['axis_px'] for p in points],float)
        if len(points)<2 or np.ptp(x)<2.:continue
        weight=np.asarray([p['quality'] for p in points],float)
        center=np.average(x,weights=weight);denom=float(np.sum(weight*(x-center)**2))
        if denom<=1e-9:continue
        observed=np.asarray([p['observed_mm'] for p in points],float)
        candidate=np.asarray([p['candidate_mm'] for p in points],float)
        obs_slope=float(np.sum(weight*(x-center)*(observed-np.average(observed,weights=weight)))/denom)
        cand_slope=float(np.sum(weight*(x-center)*(candidate-np.average(candidate,weights=weight)))/denom)
        sources.append(dict(source_id=name,video=points[0]['video'],sample_N=len(points),
                            axial_span_px=float(np.ptp(x)),observed_slope_mm_per_px=obs_slope,
                            candidate_slope_mm_per_px=cand_slope,
                            relative_error_per_10px_mm=10.*(obs_slope-cand_slope),
                            parent_ids=points[0].get('parent_ids',[]),
                            correlated_source_degree=max(1,int(points[0].get('correlated_source_degree',1)))))
    if not sources:
        return dict(status='NO_TRUSTED_LOCAL_GRADIENT',penalty=None,
                    effective_source_N=0,source_conflicts=[],sources=[],overlap_sample_N=len(rows))
    conflicts=[]
    for i,a in enumerate(sources):
        for b in sources[i+1:]:
            if a['video']!=b['video'] or _overlap(a['parent_ids'],b['parent_ids'])>=.5:continue
            difference=abs(a['observed_slope_mm_per_px']-b['observed_slope_mm_per_px'])*10.
            if difference>.30:
                conflicts.append(dict(source_a=a['source_id'],source_b=b['source_id'],
                                      observed_slope_difference_per_10px_mm=difference))
    if conflicts:
        return dict(status='CONFLICTING_HERO_SOURCES',penalty=None,
                    effective_source_N=len(sources),source_conflicts=conflicts,
                    sources=sources,overlap_sample_N=len(rows))
    # Each source receives one vote, discounted for its inherited 007 parent correlation.
    weights=np.asarray([1./s['correlated_source_degree'] for s in sources])
    absolute=np.asarray([abs(s['relative_error_per_10px_mm']) for s in sources])
    residual=float(np.average(absolute,weights=weights))
    penalty=float(min(.002,.002*residual/.30))
    return dict(status='TRUSTED_LOCAL_GRADIENT',penalty=penalty,
                effective_source_N=len(sources),source_conflicts=[],sources=sources,
                mean_abs_relative_error_per_10px_mm=residual,
                overlap_sample_N=len(rows))


def candidate_overlap(data,body,mapping,control,anchors):
    """Raycast only original trusted native pixels; require the visible hit to be a new material face."""
    from context005 import scene,cast,project,rays as make_rays
    face_ids=set(int(i) for i in mapping['new_material_face_ids'])
    candidate_scene=scene(body['V'],body['F_solid'])
    by_source=defaultdict(list)
    trusted=trusted_anchor_rows(anchors);degrees=admitted_source_degrees(trusted)
    for row in trusted:
        by_source[int(row['source_index'])].append(
            dict(row,correlated_source_degree=degrees[int(row['source_index'])]))
    ring_scenes={name:scene(cad['V'],cad['F']) for name,cad in data['video_cads'].items()}
    samples=[];diagnostic=dict(quality_pass_native_N=sum(map(len,by_source.values())),
                               new_face_visible_anchor_N=0,ring_excluded_N=0,
                               flat_axis_source_N=0,local_gradient_anchor_N=0,
                               candidate_neighbor_visibility_fail_N=0)
    for source_index,selected in by_source.items():
        source=data['sources'][source_index]
        video=source['meta']['case'];uv=np.asarray(source['uv'])
        depth_map=native_depth(source['meta']['source']['native_depth'])
        root_uv,_=project(np.asarray(control[0:1]),source['K'],source['C'])
        tip_uv,_=project(np.asarray(control[-1:]),source['K'],source['C'])
        direction=(tip_uv-root_uv)[0];length=float(np.linalg.norm(direction))
        if length<2.:diagnostic['flat_axis_source_N']+=1;continue
        direction/=length
        ids=np.asarray([int(row['sample_index']) for row in selected],int)
        rays=np.asarray(source['rays'])[ids]
        depth,faces=cast(candidate_scene,rays)
        ring_depth,_=cast(ring_scenes[video],rays)
        for j,row in enumerate(selected):
            if not np.isfinite(depth[j]) or int(faces[j]) not in face_ids:continue
            diagnostic['new_face_visible_anchor_N']+=1
            observed=float(row['corrected_axial_Z'])
            if not(np.isfinite(observed) and depth[j]>0 and depth[j]<ring_depth[j]-.05 and observed<ring_depth[j]-.05):
                diagnostic['ring_excluded_N']+=1;continue
            local=local_native_gradient(depth_map,uv[ids[j]],direction)
            if local['status']!='TRUSTED_LOCAL_PLANE':continue
            offsets=np.array([-2.,2.]);neighbor_uv=uv[ids[j]][None]+offsets[:,None]*direction[None]
            neighbor_rays=make_rays(neighbor_uv,source['K'],source['C'])
            near_depth,near_face=cast(candidate_scene,neighbor_rays)
            near_ring,_=cast(ring_scenes[video],neighbor_rays)
            if not all(np.isfinite(near_depth)) or not all(int(fid) in face_ids for fid in near_face) or not all(near_depth<near_ring-.05):
                diagnostic['candidate_neighbor_visibility_fail_N']+=1;continue
            diagnostic['local_gradient_anchor_N']+=1
            for k,offset in enumerate(offsets):
                samples.append(dict(source_id=row['source_id'],video=video,
                                    axis_px=float(offset),
                                    observed_mm=observed+float(offset)*local['slope_mm_per_px'],
                                    candidate_mm=float(near_depth[k]),
                                    quality=float(row['quality']),parent_ids=row['parent_ids'],
                                    correlated_source_degree=row.get('correlated_source_degree',1),
                                    native_pixel_id=row['native_pixel_id']))
    outcome=relative_gradient_score(samples)
    outcome.update(diagnostic)
    return outcome
