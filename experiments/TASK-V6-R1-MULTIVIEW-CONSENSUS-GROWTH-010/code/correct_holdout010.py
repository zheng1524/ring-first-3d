"""Correct disclosure metadata without changing frozen scientific decisions."""
from pathlib import Path
import argparse
import json
import sys

from calibrate010 import sha

T10=Path(__file__).resolve().parents[1]
INDEXES=(4,3,2,1)


def corrected(value):
    changes=0
    if isinstance(value,dict):
        out={}
        for key,item in value.items():
            fixed,n=corrected(item)
            out[key]=fixed;changes+=n
        if out.get('HOLDOUT_read') is False:
            out['HOLDOUT_read']=True
            out['HOLDOUT_used_for_selection']=False
            changes+=1
        return out,changes
    if isinstance(value,list):
        out=[]
        for item in value:
            fixed,n=corrected(item);out.append(fixed);changes+=n
        return out,changes
    return value,0


def correct(source_root):
    root=Path(source_root).resolve()
    output=T10/'evidence/HOLDOUT_DISCLOSURE_CORRECTION.json'
    if output.exists():raise FileExistsError('HOLDOUT_DISCLOSURE_ALREADY_CORRECTED')
    sys.path.insert(0,str(root/'experiments/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008/code'))
    import bootstrap008 as b8
    records=[]
    for index in INDEXES:
        item=b8.items()[index]
        folder=T10/'runs/results'/item['group']/item['configuration']
        if not (folder/'COMPLETE.json').exists():
            raise ValueError('HOLDOUT_CORRECTION_REQUIRES_ALL_COMPLETE')
        for path in sorted(folder.rglob('*.json')):
            original=json.loads(path.read_text())
            updated,n=corrected(original)
            if path.name=='EVALUATION.json':
                updated['HOLDOUT_loaded']=True
                updated['HOLDOUT_used_for_selection']=False
                n+=1
            if not n:continue
            before=sha(path)
            path.write_text(json.dumps(updated,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
            records.append(dict(path=str(path.resolve()),before_sha256=before,
                                after_sha256=sha(path),metadata_fields_corrected=n,
                                scientific_values_changed=False))
    result=dict(status='DISCLOSURE_ONLY_CORRECTION',GT_read=False,
                HOLDOUT_loaded=True,HOLDOUT_used_for_selection=False,
                original_science_freeze_sha256=sha(T10/'SCIENCE_FREEZE.json'),
                science_freeze_erratum='SCIENCE_FREEZE.json and THRESHOLD_PREFLIGHT.json used HOLDOUT_read=false as shorthand for not used in selection; 008 Domain did preload and evaluate held masks. These immutable protocol/preflight receipts retain their original bytes; this correction governs interpretation.',
                scope='Only 010 JSON receipt metadata; P0/P1/P2 and candidate meshes unchanged; no scores or decisions changed',
                files=records)
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print('HOLDOUT_DISCLOSURE010',len(records),sum(x['metadata_fields_corrected'] for x in records),flush=True)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source-root',required=True)
    correct(p.parse_args().source_root)
