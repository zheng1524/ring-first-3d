"""Observation gate: correlated frames do not vote as independent directions."""
import unittest
import numpy as np

from consensus010 import direction_bins, frame_change, assess


class DirectionConsensus010(unittest.TestCase):
    def test_adjacent_frames_are_one_vote_and_single_frame_wobble_can_repair(self):
        frames = [dict(id='a', video='v', axis=np.array([0., 0., 1.])),
                  dict(id='b', video='v', axis=np.array([.03, 0., 1.])),
                  dict(id='c', video='v', axis=np.array([-.03, 0., 1.])),
                  dict(id='d', video='v', axis=np.array([.5, 0., .866]))]
        bins = direction_bins(frames, radius_deg=15.)
        self.assertEqual(sorted(len(x['views']) for x in bins), [1, 3])
        rows = [dict(id=x['id'], video='v', net_fraction=y, fn_reduction_fraction=max(y, 0),
                     fp_increase_fraction=max(-y, 0), iou_delta=y)
                for x, y in zip(frames, [.018, .017, -.011, .012])]
        result = assess(rows, bins, tau=.015, hard_fp=.04)
        self.assertEqual(result['positive_direction_bins_N'], 2)
        self.assertEqual(result['status'], 'FINAL_CONSENSUS_PASS')

    def test_independent_reverse_directions_count_as_counterevidence(self):
        frames = [dict(id='a', video='v', axis=np.array([0., 0., 1.])),
                  dict(id='b', video='v', axis=np.array([.5, 0., .866])),
                  dict(id='c', video='v', axis=np.array([-.5, 0., .866]))]
        bins = direction_bins(frames, radius_deg=15.)
        rows = [dict(id=f['id'], video='v', net_fraction=x,
                     fn_reduction_fraction=max(x, 0), fp_increase_fraction=max(-x, 0),
                     iou_delta=x) for f, x in zip(frames, [.02, -.023, -.021])]
        result = assess(rows, bins, tau=.015, hard_fp=.04)
        self.assertEqual(result['status'], 'HARD_MULTIDIRECTION_COUNTEREVIDENCE')
        self.assertEqual(result['negative_direction_bins_N'], 2)

    def test_known_background_fp_is_hard_even_with_positive_other_bin(self):
        frames = [dict(id='a', video='v', axis=np.array([0., 0., 1.])),
                  dict(id='b', video='v', axis=np.array([.5, 0., .866]))]
        bins = direction_bins(frames, radius_deg=15.)
        rows = [dict(id='a', video='v', net_fraction=.03, fn_reduction_fraction=.03,
                     fp_increase_fraction=0., iou_delta=.03),
                dict(id='b', video='v', net_fraction=-.041, fn_reduction_fraction=0.,
                     fp_increase_fraction=.041, iou_delta=-.02)]
        self.assertEqual(assess(rows, bins, tau=.015, hard_fp=.04)['status'],
                         'HARD_KNOWN_BACKGROUND_FP')

    def test_known_pixel_change_and_new_face_attribution(self):
        target = np.array([[1, 1, 0], [1, 0, 0]], bool)
        known = np.array([[1, 1, 1], [1, 0, 1]], bool)
        old = np.array([[1, 0, 0], [0, 0, 0]], bool)
        new = np.array([[1, 1, 1], [0, 1, 0]], bool)
        visible_new_face = np.array([[0, 1, 1], [0, 1, 0]], bool)
        row = frame_change('a', 'v', old, new, target, known, visible_new_face)
        self.assertEqual(row['FN0'], 2)
        self.assertEqual(row['FN1'], 1)
        self.assertEqual(row['FP_added'], 1)
        self.assertEqual(row['new_face_FN_recovered'], 1)
        self.assertEqual(row['new_face_FP_added'], 1)
        self.assertEqual(row['unknown_new_face_pixels'], 1)


if __name__ == '__main__':
    unittest.main()
