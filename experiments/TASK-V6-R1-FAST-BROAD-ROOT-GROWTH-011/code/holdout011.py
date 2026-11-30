"""Independent FIT/HOLDOUT assessment after the global 011 prediction freeze."""
from pathlib import Path
import argparse
import json
import sys

import numpy as np

from gt011 import require_freeze
from run011 import T11,sha,save


def evaluate(source_root):
    frozen=require_freeze()
    for record in frozen['files']:
        if sha(record['path'])!=record['sha256']:
            raise ValueError('011_FROZEN_PREDICTION_CHANGED:'+record['path'])
    root=Path(source_root).resolve()
    for directory in (root/'experiments/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008/code',
                      root/'experiments/TASK-V6-R1-RESTORE-EVIDENCE-DRIVEN-GROWTH-009/code'):
        sys.path.insert(0,str(directory))
    import run009
    from objective008 import Domain
    from objective005 import Domain as RawDomain
    from anchors007 import select_anchors
    rows=[]
    for item in frozen['expected']:
        index=item['index']
        case=run009.b8.items()[index]
        data,states,_=run009.cached_parent(case)
        folder=T11/'runs/results'/case['group']/case['configuration']
        parent=run009.b8.read(run009.T8/'runs/results'/case['group']/case['configuration']/'EVALUATION.json')
        if item['status']=='ACCEPTED_CONNECTED_GROWTH':
            body=dict(np.load(folder/'P2.npz'))
            anchors=select_anchors(RawDomain(data))
            domain=Domain(dict(data,body=body),anchors,run009.b8.CFG['objective008'])
            low=domain.evaluate(body['V'])
            native=domain.evaluate(body['V'],native=True)
        else:
            low=parent['P1'];native=parent['P1_NATIVE']
        result=dict(prediction_freeze_sha256=sha(T11/'PREDICTION_FREEZE.json'),
                    GT_used_for_prediction=False,HOLDOUT_used_for_selection=False,
                    evaluation_after_freeze=True,P0=parent['P0'],
                    P0_NATIVE=parent['P0_NATIVE'],P1=parent['P1'],
                    P1_NATIVE=parent['P1_NATIVE'],P2=low,P2_NATIVE=native)
        save(folder/'EVALUATION_POSTFREEZE.json',result)
        rows.append(dict(index=index,group=case['group'],configuration=case['configuration'],
                         P2_native_objective=native['objective'],
                         FIT_N=sum(x['role']=='FIT' for x in native['frames']),
                         HOLDOUT_N=sum(x['role']=='HOLDOUT' for x in native['frames'])))
        print('011_HOLDOUT',index,rows[-1]['HOLDOUT_N'],flush=True)
    save(T11/'evidence/HOLDOUT_EVALUATION_RECEIPT.json',
         dict(prediction_freeze_sha256=sha(T11/'PREDICTION_FREEZE.json'),
              configurations_N=len(rows),physical_groups_N=len({x['group'] for x in rows}),
              GT_used_for_prediction=False,HOLDOUT_used_for_selection=False,
              results=rows))
    return rows


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source-root',required=True)
    evaluate(p.parse_args().source_root)
