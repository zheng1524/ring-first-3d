from intervention016 import depth_tie_decision

def test_body_depth_can_resolve_equal_contours():
    assert depth_tie_decision('BODY',dict(before_px=0.,after_px=0.),dict(before_mm=.08,after_mm=.01))

def test_missing_depth_or_worse_contour_cannot_win():
    assert not depth_tie_decision('BODY',dict(before_px=0.,after_px=0.),dict(before_mm=.08,after_mm=float('nan')))
    assert not depth_tie_decision('BODY',dict(before_px=0.,after_px=.2),dict(before_mm=.08,after_mm=.01))
    assert not depth_tie_decision('STALK',dict(before_px=0.,after_px=0.),dict(before_mm=.08,after_mm=.01))
