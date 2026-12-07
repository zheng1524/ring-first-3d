import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'code'))

def test_disagreement_weights_exclusive_and_texture_pixels():
    from difference import compare
    a=np.zeros((1,3,4),np.uint8);b=a.copy()
    a[0,:2,3]=255;b[0,1:,3]=255;b[0,1,:3]=255
    r=compare(a,b)
    assert r['union_pixels']==3 and r['intersection_pixels']==1
    assert r['D_image']==1 and r['shape_disagreement']==2/3
    assert r['intersection_texture_MAE_0_255']==255

def test_identical_predictions_zero_and_empty_not_evaluable():
    from difference import compare
    a=np.zeros((2,3,4),np.uint8)
    assert compare(a,a)['D_image'] is None
    a[0,0]=[12,34,56,255]
    r=compare(a,a);assert r['D_image']==0 and r['shape_disagreement']==0

def test_disagreement_api_has_no_target_image_or_mask():
    from difference import compare
    import inspect
    assert list(inspect.signature(compare).parameters)==['a','b']
