"""Small task-specific identity, local metric and formal-output boundaries."""
import numpy as np


def select_rows(rows):
    """One original frame per video/bin, with global HOLDOUT exclusion."""
    held={(r['video'],r['raw_frame']) for r in rows if r['role']=='HOLDOUT'}
    eligible=[r for r in rows if r['role'] in ('FIT','SUPPLEMENT') and
              (r['video'],r['raw_frame']) not in held and r.get('eligible',True)]
    selected=[];used=set();identities=set()
    for r in sorted(eligible,key=lambda r:(not r['dxy'],r['role']!='FIT',-r.get('P_count',0),r['raw_frame'])):
        identity=(r['video'],r['raw_frame']);key=(r['video'],r['bin'])
        if key not in used and identity not in identities:
            selected.append(r);used.add(key);identities.add(identity)
    return selected


def local_residual(pred,target,roi,known):
    """Symmetric visible-boundary distance in pixels; missing evidence is NaN."""
    from scipy.ndimage import binary_erosion
    from scipy.spatial import cKDTree
    p=np.argwhere(pred & ~binary_erosion(pred) & roi & known)
    t=np.argwhere(target & ~binary_erosion(target) & roi & known)
    if not len(p) or not len(t):return float('nan')
    return float(np.r_[cKDTree(t).query(p)[0],cKDTree(p).query(t)[0]].mean())


def formal_body(parent,candidate,status):
    return candidate if status=='ACCEPTED' else parent
