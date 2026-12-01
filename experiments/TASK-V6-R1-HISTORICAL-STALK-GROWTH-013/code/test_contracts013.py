import importlib.util
from pathlib import Path
import numpy as np


def api():
    path=Path(__file__).with_name('contracts013.py')
    assert path.exists(), '013 scientific boundary adapter is not implemented'
    spec=importlib.util.spec_from_file_location('contracts013',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def test_holdout_identity_cannot_reenter_as_dxy_fit():
    rows=[dict(video='v',raw_frame=10,role='HOLDOUT',dxy=True,bin=0),
          dict(video='v',raw_frame=10,role='SUPPLEMENT',dxy=True,bin=0),
          dict(video='v',raw_frame=11,role='FIT',dxy=False,bin=0),
          dict(video='v',raw_frame=12,role='FIT',dxy=True,bin=0)]
    selected=api().select_rows(rows)
    assert [r['raw_frame'] for r in selected]==[12]


def test_distinct_video_local_frames_are_not_merged():
    rows=[dict(video=v,raw_frame=1,role='FIT',dxy=True,bin=0) for v in ['a','b']]
    assert len(api().select_rows(rows))==2


def test_local_metric_reports_missing_evidence_instead_of_zero():
    m=api();pred=np.zeros((20,20),bool);target=pred.copy();roi=np.ones_like(pred)
    assert np.isnan(m.local_residual(pred,target,roi,roi))
    pred[5:15,5:15]=True;target[5:15,7:17]=True
    assert m.local_residual(pred,target,roi,roi)>0
    assert m.local_residual(target,target,roi,roi)==0


def test_rejected_or_unvalidated_candidate_cannot_replace_p1():
    p1=object();p2=object();m=api()
    for state in ['REJECTED','PROVISIONAL','TIME_BUDGET_STOP','NOT_EVALUABLE']:
        assert m.formal_body(p1,p2,state) is p1
    assert m.formal_body(p1,p2,'ACCEPTED') is p2
