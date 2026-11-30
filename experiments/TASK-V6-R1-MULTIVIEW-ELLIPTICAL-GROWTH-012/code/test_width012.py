from types import SimpleNamespace

import numpy as np

from width012 import spatial_roots, transverse_width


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
