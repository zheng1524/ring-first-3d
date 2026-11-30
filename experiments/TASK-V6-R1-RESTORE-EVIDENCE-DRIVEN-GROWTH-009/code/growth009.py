"""Frozen, type-blind local evidence gate for the existing 007/008 growth route."""
import numpy as np


def select_persistent_seeds(faces, p0_audit, p1_seeds, reliable_views,
                            minimum_views=4, minimum_persistent_vertices=4):
    """Retain visible 007 seeds with local P0 evidence and reliable FIT views.

    The 007 extractor already checks actual known mask pixels, observed contour
    distance, CAD visibility, projection rank and direction consistency.  A
    missing-boundary sentinel never appears in its seed evidence rows.
    """
    old = {int(row['vertex']) for row in p0_audit['seed_diagnostics']}
    reliable = set(reliable_views)
    selected, audit = [], []
    for seed in p1_seeds:
        nodes = set(np.asarray(faces)[seed['patch']].ravel().tolist())
        views = set(seed['support_views'])
        persistent = len(nodes & old)
        reasons = []
        if persistent < minimum_persistent_vertices:
            reasons.append('NO_PERSISTENT_LOCAL_MEASURED_GAP')
        if len(views) < minimum_views:
            reasons.append('INSUFFICIENT_RELIABLE_VIEW_COUNT')
        if not views <= reliable:
            reasons.append('UNRELIABLE_FIT_VIEW_IN_SEED')
        audit.append(dict(vertex=int(seed['vertex']), persistent_vertices_N=persistent,
                          support_views_N=len(views), reliable_views_N=len(views & reliable),
                          reasons=reasons))
        if not reasons:
            selected.append(seed)
    return selected, audit


def eligible(context, seeds):
    """The global objective gain is an audit value, never a local veto."""
    reasons = []
    if context.get('severe_initial_CAD', False):
        reasons.append('SEVERE_INITIAL_CAD')
    if not context.get('same_topology_completed', False):
        reasons.append('SAME_TOPOLOGY_SEARCH_NOT_COMPLETED')
    if int(context.get('attempted_steps', 0)) < 1:
        reasons.append('NO_REAL_SAME_TOPOLOGY_OPTIMIZATION')
    if not seeds:
        reasons.append('NO_VALID_SEED')
    return not reasons, reasons
