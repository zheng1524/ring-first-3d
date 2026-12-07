import sys,json
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'code'))
from parity_common import clean

def test_camera_receipts_are_json_safe_and_missing_stays_null():
    row={'CAD':{'transform':np.eye(4)},'missing':np.float64(np.nan),'pixels':np.int64(4)}
    back=json.loads(json.dumps(clean(row),allow_nan=False))
    assert back['missing'] is None and back['pixels']==4
    assert back['CAD']['transform'][3]==[0.,0.,0.,1.]
