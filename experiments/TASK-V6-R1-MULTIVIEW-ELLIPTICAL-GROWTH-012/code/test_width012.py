from types import SimpleNamespace

import numpy as np
import pytest

from width012 import spatial_roots, transverse_width, fit_axis_widths
from search012 import starting_parameters


def test_spatial_diversity_can_include_root_beyond_support_rank_top_five():
    roots=[dict(root_mm=[float(x),0.,0.],support_views=['v']*(8-i))
           for i,x in enumerate((0.,.6,1.2,1.8,2.4,10.,10.6,11.2))]
    selected=spatial_roots(roots,limit=3)
    assert len(selected)==3
    assert any(index>=5 for index in selected)


def test_transverse_gap_width_uses_metric_jacobian_not_raw_pixels():
    mask=np.zeros((41,41),bool);mask[17:24,22:29]=True
    root=dict(root_mm=[0.,0.,3.],direction=[1.,0.,0.],support_views=['view'])
    def evidence(focal):
        K=np.array([[focal,0,20],[0,focal,20],[0,0,1]],float)
        view=dict(id='view',K=K,C=np.eye(4),video='video')
        return SimpleNamespace(base={'view':dict(R_plus=mask)},
                               gates=[SimpleNamespace(views=[view])])
    wide=transverse_width(root,evidence(30.))
    narrow=transverse_width(root,evidence(60.))
    assert wide['status']=='OBSERVED_METRIC_WIDTH'
    assert wide['view_N']==1
    assert wide['semiaxis_estimate_mm']>narrow['semiaxis_estimate_mm']
    assert 1.5<wide['semiaxis_estimate_mm']/narrow['semiaxis_estimate_mm']<2.5


def test_two_direction_jacobians_identify_both_ellipse_axes():
    rows=[dict(direction_bin=0,video='v',transverse_half_width_px=8.,
               axis_projection_px_per_mm=[10.,0.]),
          dict(direction_bin=1,video='v',transverse_half_width_px=4.,
               axis_projection_px_per_mm=[0.,10.])]
    fitted=fit_axis_widths(rows)
    assert fitted['status']=='MULTIVIEW_AXIS_FIT'
    assert fitted['axes_mm']==pytest.approx([.8,.4])
    assert len(fitted['axis_intervals_mm'])==2


def test_out_of_search_range_axis_is_explicitly_unidentified():
    rows=[dict(direction_bin=i,video='v',transverse_half_width_px=half,
               axis_projection_px_per_mm=projection)
          for i,half,projection in ((0,100.,[10.,0.]),(1,40.,[0.,10.]))]
    fitted=fit_axis_widths(rows)
    assert fitted['status']=='AXES_OUT_OF_SEARCH_RANGE'
    assert fitted['axes_mm'] is None


def test_axis_specific_width_evidence_sets_axis_specific_initial_semiaxes():
    parent=dict(V=np.array([[0.,0.,0.],[.1,0.,0.],[0.,.1,0.],[0.,0.,.1]]),
                F=np.array([[0,1,2],[0,1,3],[0,2,3],[1,2,3]]))
    root=dict(patch=[0])
    width=dict(semiaxis_estimate_mm=.6,axes_mm=[.8,.4])
    parameters=starting_parameters(parent,root,width,1.)
    assert parameters['axes_mm'][1][0]/parameters['axes_mm'][1][1]==pytest.approx(2.)
