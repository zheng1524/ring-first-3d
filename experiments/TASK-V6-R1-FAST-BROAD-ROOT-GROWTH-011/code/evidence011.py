"""P1-to-candidate growth decision and measured first SDF exit."""
from pathlib import Path
import sys

import numpy as np

T11 = Path(__file__).resolve().parents[1]
T10_CODE = T11.parent / 'TASK-V6-R1-MULTIVIEW-CONSENSUS-GROWTH-010' / 'code'
KERNEL = T11.parents[1] / 'src/ring_first_3d/mainline/lineage/experiments'
for directory in (T10_CODE,
                  KERNEL / 'TASK-E4-G01-G03-GROWTH-RECOVERY-001/code',
                  KERNEL / 'TASK-E4-STRUCTURED-BODY-UPDATE-002/code'):
    if str(directory) not in sys.path:
        sys.path.append(str(directory))
from consensus010 import angle
from lengths import measure


def assess_growth(risk, worst_limit=-.02, severe_fp=.04, separation_deg=20.):
    """One uniform decision on independent direction bins and actual new-face FN."""
    frames = {row['id']: row for row in risk['frames']}
    bins = []
    for row in risk['direction_bins']:
        sample = [frames[name] for name in row['views'] if name in frames]
        new_fn = float(np.median([x['new_face_FN_recovered'] for x in sample])) if sample else 0.
        bins.append(dict(row, new_face_FN_median=new_fn,
                         support_state='SUPPORTED' if row.get('seed_support_views')
                         else 'UNSUPPORTED_UNCERTAIN'))
    positive = [row for row in bins if row['net_fraction'] > 0.
                and row['new_face_FN_median'] > 0.]
    separated = any(angle(a['axis'], b['axis']) >= separation_deg
                    for j, a in enumerate(positive) for b in positive[j+1:])
    worst = min((row['net_fraction'] for row in bins), default=float('nan'))
    severe = [row['id'] for row in risk['frames']
              if row['fp_increase_fraction'] > severe_fp]
    reasons = []
    if not separated:
        reasons.append('INSUFFICIENT_INDEPENDENT_NEW_FACE_GAP_RECOVERY')
    if risk['video_balanced_net_fraction'] <= 0.:
        reasons.append('NONPOSITIVE_P1_VIDEO_BALANCED_NET')
    if not np.isfinite(worst) or worst < worst_limit:
        reasons.append('SEVERE_DIRECTION_BIN_DEGRADATION')
    if severe:
        reasons.append('SEVERE_KNOWN_BACKGROUND_FP')
    return dict(status='COARSE_MULTIDIRECTION_PASS' if not reasons else 'PROVISIONAL',
                reasons=reasons, P1_video_balanced_net_fraction=risk['video_balanced_net_fraction'],
                worst_bin_net_fraction=worst,
                positive_new_face_direction_bins_N=len(positive),
                positive_bins_separated=separated, severe_FP_views=severe,
                direction_bins=bins, frames=risk['frames'])


def measure_exposure(control, parent):
    """Delegate first inside-to-outside SDF exit to historical measured geometry."""
    try:
        result = measure(np.asarray(control, float), parent, samples=129)
    except (ValueError, RuntimeError) as exc:
        return dict(status='NOT_EVALUABLE_FIRST_EXIT', reason=str(exc),
                    exposed_stalk_length_mm=None)
    return dict(status='EVALUATED_UNIQUE_FIRST_EXIT', **result)
