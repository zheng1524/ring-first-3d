import numpy as np
import pytest

from hero012 import relative_gradient_score, trusted_anchor_rows, local_native_gradient, admitted_source_degrees


def rows(offset=0.,slope=.1,source='a'):
    return [dict(source_id=source,video='video',axis_px=float(x),
                 observed_mm=5.+offset+slope*x,candidate_mm=4.+.1*x,
                 quality=1.) for x in (0.,5.,10.)]


def test_relative_gradient_is_invariant_to_constant_source_offset():
    first=relative_gradient_score(rows())
    shifted=relative_gradient_score(rows(offset=2.))
    assert first['status']=='TRUSTED_LOCAL_GRADIENT'
    assert first['penalty']==shifted['penalty']==0.
    assert first['effective_source_N']==1


def test_no_overlap_is_missing_not_zero_residual():
    result=relative_gradient_score([])
    assert result['status']=='NO_TRUSTED_LOCAL_GRADIENT'
    assert result['penalty'] is None
    assert result['effective_source_N']==0


def test_conflicting_independent_sources_are_reported_and_not_fitted():
    result=relative_gradient_score(rows(source='a')+rows(slope=.18,source='b'))
    assert result['status']=='CONFLICTING_HERO_SOURCES'
    assert result['penalty'] is None
    assert len(result['source_conflicts'])==1


def test_budget_pruned_but_quality_passed_native_pixels_remain_eligible():
    anchors={'candidates':[
        dict(sample_index=1,quality=.6,rejection_reasons=['STRATIFIED_TOTAL_BUDGET']),
        dict(sample_index=2,quality=.5,rejection_reasons=['SOURCE_BUDGET']),
        dict(sample_index=3,quality=.9,rejection_reasons=['LOCAL_DEPTH_DISCONTINUITY'])]}
    assert [row['sample_index'] for row in trusted_anchor_rows(anchors)]==[1,2]


def test_readmitted_sources_recompute_parent_correlation_degree():
    admitted=[dict(source_index=1,video='v',parent_ids=[1,2]),
              dict(source_index=2,video='v',parent_ids=[1,2]),
              dict(source_index=3,video='v',parent_ids=[9,10])]
    assert admitted_source_degrees(admitted)=={1:2,2:2,3:1}


def test_reused_native_local_plane_returns_relative_axis_slope():
    yy,xx=np.mgrid[0:9,0:9]
    depth=5.+.1*xx+.2*yy
    result=local_native_gradient(depth,[4.,4.],[1.,0.])
    assert result['status']=='TRUSTED_LOCAL_PLANE'
    assert result['slope_mm_per_px']==pytest.approx(.1)
    depth[4,4]+=2.
    assert local_native_gradient(depth,[4.,4.],[1.,0.])['status']=='LOCAL_DEPTH_DISCONTINUITY'
