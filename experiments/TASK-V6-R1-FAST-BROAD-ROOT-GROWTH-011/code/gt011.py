"""Postfreeze fixed-scale independent and fixed-P0 GT evaluation."""
from pathlib import Path
import argparse
import json
import sys

T11=Path(__file__).resolve().parents[1]


def require_freeze(root=T11):
    path=Path(root)/'PREDICTION_FREEZE.json'
    if not path.exists():
        raise ValueError('011_PREDICTION_FREEZE_REQUIRED')
    record=json.loads(path.read_text())
    if record['GT_accessed'] is not False or record['configurations_N']!=4:
        raise ValueError('011_INVALID_PREDICTION_FREEZE')
    return record


def evaluate(source_root):
    require_freeze()
    root=Path(source_root).resolve()
    t9=root/'experiments/TASK-V6-R1-RESTORE-EVIDENCE-DRIVEN-GROWTH-009'
    t8=root/'experiments/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008'
    for directory in (t9/'code',t8/'code'):
        sys.path.insert(0,str(directory))
    import gt009
    gt009.T9=T11
    gt009.T8=t8
    return gt009.evaluate()


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source-root',required=True)
    evaluate(p.parse_args().source_root)
