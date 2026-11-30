"""Reuse the frozen 009 shape evaluator after 010 prediction freeze."""
from pathlib import Path
import argparse
import sys

T10=Path(__file__).resolve().parents[1]


def evaluate(source_root):
    root=Path(source_root).resolve()
    t9=root/'experiments/TASK-V6-R1-RESTORE-EVIDENCE-DRIVEN-GROWTH-009'
    t8=root/'experiments/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008'
    sys.path.insert(0,str(t9/'code'))
    sys.path.insert(0,str(t8/'code'))
    import gt009
    gt009.T9=T10
    gt009.T8=t8
    return gt009.evaluate()


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--source-root',required=True)
    evaluate(parser.parse_args().source_root)
