"""Direction-balanced known-pixel evidence for connected growth.

This module consumes FIT observations only. Pixel counts are measured on the
same Ring-visible known region and normalized by its observed target area.
"""
import numpy as np


def unit(value):
    vector = np.asarray(value, float)
    return vector / max(float(np.linalg.norm(vector)), 1e-12)


def angle(a, b):
    return float(np.rad2deg(np.arccos(np.clip(unit(a) @ unit(b), -1., 1.))))


def direction_bins(frames, radius_deg=15.):
    """Greedy spherical bins within each video; a cluster has one vote."""
    result = []
    for video in sorted({str(f['video']) for f in frames}):
        for frame in sorted((f for f in frames if str(f['video']) == video),
                            key=lambda f: str(f['id'])):
            axis = unit(frame['axis'])
            choices = [(angle(axis, row['axis']), row) for row in result
                       if row['video'] == video]
            if choices:
                distance, chosen = min(choices, key=lambda pair: pair[0])
            else:
                distance, chosen = float('inf'), None
            if distance <= radius_deg:
                chosen['views'].append(str(frame['id']))
                chosen['_axes'].append(axis)
                chosen['axis'] = unit(np.mean(chosen['_axes'], axis=0))
            else:
                result.append(dict(video=video, views=[str(frame['id'])],
                                   axis=axis, _axes=[axis]))
    for index, row in enumerate(result):
        row.pop('_axes')
        row['bin'] = index
    return result


def frame_change(view_id, video, old, new, target, known, visible_new_face):
    old, new, target, known, visible_new_face = map(
        lambda x: np.asarray(x, bool), (old, new, target, known, visible_new_face))
    if not (old.shape == new.shape == target.shape == known.shape == visible_new_face.shape):
        raise ValueError('PIXEL_DOMAIN_CHANGED')
    foreground = known & target
    background = known & ~target
    n = max(1, int(foreground.sum()))
    fn0 = int((foreground & ~old).sum())
    fn1 = int((foreground & ~new).sum())
    fp0 = int((background & old).sum())
    fp1 = int((background & new).sum())
    old_iou = int((old & foreground).sum()) / max(1, int(((old | target) & known).sum()))
    new_iou = int((new & foreground).sum()) / max(1, int(((new | target) & known).sum()))
    return dict(id=str(view_id), video=str(video), target_N=int(foreground.sum()),
                known_background_N=int(background.sum()), FN0=fn0, FN1=fn1,
                FP0=fp0, FP1=fp1, FN_recovered=fn0-fn1, FP_added=fp1-fp0,
                fn_reduction_fraction=(fn0-fn1)/n,
                fp_increase_fraction=(fp1-fp0)/n,
                net_fraction=(fn0-fn1-fp1+fp0)/n,
                iou_delta=new_iou-old_iou,
                new_face_visible_known_N=int((new & visible_new_face & known).sum()),
                new_face_FN_recovered=int((foreground & ~old & new & visible_new_face).sum()),
                new_face_FP_added=int((background & ~old & new & visible_new_face).sum()),
                old_body_FN_recovered=int((foreground & ~old & new & ~visible_new_face).sum()),
                old_body_FP_added=int((background & ~old & new & ~visible_new_face).sum()),
                old_body_visibility_lost_N=int((old & ~new & known).sum()),
                unknown_new_face_pixels=int((new & visible_new_face & ~known).sum()))


def separated(rows, minimum_deg):
    return any(angle(a['axis'], b['axis']) >= minimum_deg
               for i, a in enumerate(rows) for b in rows[i+1:])


def assess(rows, bins, tau=.015, hard_fp=.04, support_min=.002,
           separation_deg=20.):
    """Final consensus or bounded provisional repair, never per-frame voting."""
    lookup = {row['id']: row for row in rows}
    videos = {row['video'] for row in bins}
    counts = {video: sum(row['video'] == video for row in bins) for video in videos}
    receipt = []
    for row in bins:
        samples = [lookup[view] for view in row['views'] if view in lookup]
        if not samples:
            continue
        value = lambda field: float(np.median([sample[field] for sample in samples]))
        item = dict(bin=row['bin'], video=row['video'], axis=unit(row['axis']).tolist(),
                    views=[x['id'] for x in samples], weight=1/max(1, len(videos))/counts[row['video']],
                    net_fraction=value('net_fraction'),
                    fn_reduction_fraction=value('fn_reduction_fraction'),
                    fp_increase_fraction=value('fp_increase_fraction'),
                    iou_delta=value('iou_delta'),
                    seed_support_views=[x['id'] for x in samples if x.get('seed_support')],
                    unsupported_views=[x['id'] for x in samples if not x.get('seed_support')])
        receipt.append(item)
    positives = [x for x in receipt if x['net_fraction'] >= support_min
                 and x['fn_reduction_fraction'] > 0]
    negatives = [x for x in receipt if x['net_fraction'] < -tau]
    mean = sum(x['weight']*x['net_fraction'] for x in receipt)
    severe = [x['id'] for x in rows if x['fp_increase_fraction'] > hard_fp]
    reasons = []
    if severe:
        reasons.append('HARD_KNOWN_BACKGROUND_FP')
    if len(negatives) >= 2 and separated(negatives, separation_deg):
        reasons.append('HARD_MULTIDIRECTION_COUNTEREVIDENCE')
    if len(positives) < 2 or not separated(positives, separation_deg):
        reasons.append('INSUFFICIENT_SEPARATED_POSITIVE_BINS')
    if mean <= 0:
        reasons.append('NONPOSITIVE_VIDEO_BALANCED_NET')
    if negatives:
        reasons.append('WORST_DIRECTION_BIN_DEGRADATION')
    hard = next((x for x in reasons if x.startswith('HARD_')), None)
    status = hard or ('PROVISIONAL_REPAIR' if reasons else 'FINAL_CONSENSUS_PASS')
    return dict(status=status, reasons=reasons, direction_bins=receipt,
                positive_direction_bins_N=len(positives), negative_direction_bins_N=len(negatives),
                video_balanced_net_fraction=mean,
                worst_direction_net_fraction=min((x['net_fraction'] for x in receipt), default=None),
                severe_FP_views=severe, tau=tau, hard_fp=hard_fp,
                separation_deg=separation_deg, FIT_views_N=len(rows),
                direction_bin_N=len(receipt), video_N=len(videos))
