"""Read-only Ring-visible FIT projections using the existing 002 gate."""
from pathlib import Path
import numpy as np

from consensus010 import direction_bins, frame_change, assess, unit


class ProjectionEvidence:
    def __init__(self, data, parent, parent_native, reliable_iou=.8,
                 radius_deg=15., long_side=None):
        import cv2
        from objective008 import resize_K
        from projection_gate import ProjectionGate
        reliable = {row['id'] for row in parent_native['frames']
                    if row['role'] == 'FIT' and row['IoU'] >= reliable_iou
                    and row.get('target_N', 0) > 0}
        center = np.asarray(parent['V'])[np.unique(parent['F'])].mean(0)
        by_video = {}
        metas = []
        for frame in data['frames']:
            uid = frame['case'] + '/' + frame['id']
            if uid not in reliable:
                continue
            labels = cv2.imread(str(frame['Mask']), 0)
            if labels is None:
                raise FileNotFoundError(frame['Mask'])
            h, w = labels.shape
            if long_side is not None:
                scale = min(1., long_side/max(h, w))
                shape = (max(1, round(h*scale)), max(1, round(w*scale)))
                labels = cv2.resize(labels, (shape[1], shape[0]),
                                    interpolation=cv2.INTER_NEAREST)
                K = resize_K(frame['K'], (h, w), shape)
            else:
                K = frame['K']
            view = dict(id=uid, video=frame['case'], role='FIT', labels=labels,
                        K=K, C=frame['C'])
            by_video.setdefault(frame['case'], []).append(view)
            metas.append(dict(id=uid, video=frame['case'],
                              axis=unit(np.asarray(frame['C'])[:3, 3]-center)))
        if not metas:
            raise ValueError('NO_RELIABLE_FIT_VIEW_FOR_CONSENSUS')
        self.gates = [ProjectionGate(views, data['video_cads'][video],
                                     {v['id']: 1/len(views) for v in views})
                      for video, views in by_video.items()]
        self.base = self._rebuild(parent)
        self.bins = direction_bins(metas, radius_deg)
        self.reliable = sorted(reliable)
        self.domain = 'native' if long_side is None else 'long_side_' + str(long_side)

    def _rebuild(self, body):
        result = {}
        for gate in self.gates:
            result.update(gate.rebuild(body, keep_maps=True))
        return result

    def evaluate(self, body, new_face_ids, support_views, tau=.015, hard_fp=.04):
        current = self._rebuild(body)
        faces = np.asarray(sorted(new_face_ids), int)
        support = {x.replace(':', '/') for x in support_views}
        rows = []
        for view in self.reliable:
            first, now = self.base[view], current[view]
            face_map = now['visible_face']
            new_visible = now['predicted'] & np.isin(face_map, faces)
            row = frame_change(view, first['stats']['video'], first['predicted'],
                               now['predicted'], now['target'], ~now['unknown'],
                               new_visible)
            row.update(seed_support=view in support,
                       IoU_P1=first['stats']['IoU'], IoU_candidate=now['stats']['IoU'],
                       Boundary_P1_px=first['stats']['Boundary_MAE_px'],
                       Boundary_candidate_px=now['stats']['Boundary_MAE_px'],
                       Boundary_delta_px=now['stats']['Boundary_MAE_px']
                       - first['stats']['Boundary_MAE_px'])
            rows.append(row)
        result = assess(rows, self.bins, tau=tau, hard_fp=hard_fp)
        result.update(domain=self.domain, frames=rows, GT_read=False,
                      HOLDOUT_read=False, reliable_FIT_views_N=len(rows))
        return result
