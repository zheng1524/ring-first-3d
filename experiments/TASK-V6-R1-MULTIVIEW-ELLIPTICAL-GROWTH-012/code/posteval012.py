"""Evaluate frozen 012 meshes on all FIT/HOLDOUT frames and audited Blender GT."""
from pathlib import Path
import argparse
import hashlib
import json
import sys

import numpy as np

from cohort012 import T12, T8_FROZEN, records, verified_case, sha
from run012 import folder_for, read, save, SOURCE_ROOT
import run011


def require_freeze():
    path=T12/'PREDICTION_FREEZE.json'
    if not path.exists():raise ValueError('012_PREDICTION_FREEZE_REQUIRED')
    freeze=read(path)
    if (freeze['GT_accessed'] is not False or freeze['HOLDOUT_used_for_selection'] is not False
            or freeze['configurations_N']!=11 or freeze['physical_groups_N']!=8):
        raise ValueError('012_INVALID_PREDICTION_FREEZE')
    for file in freeze['files']:
        if sha(file['path'])!=file['sha256']:
            raise ValueError('012_FROZEN_FILE_CHANGED:'+file['path'])
    return freeze


def arm_folder(row,arm):
    path=folder_for(arm,dict(group=row['group'],configuration=row['configuration']))
    link=path/'BASELINE_LINK.json'
    return Path(read(link)['result_path']).parent if link.exists() else path


def holdout(source_root=SOURCE_ROOT):
    frozen=require_freeze();env=run011.init_source(str(source_root));rows=[]
    for record in records():
        index=record['index'];item=record['item']
        _,data,_,_,p1,_,_=verified_case(record,env)[0]
        anchors=env['select_anchors'](env['RawDomain'](data))
        domain=env['Domain'](dict(data,body=p1),anchors,env['run009'].b8.CFG['objective008'])
        p1_low=domain.evaluate(p1['V']);p1_native=domain.evaluate(p1['V'],native=True)
        case=dict(index=index,group=item['group'],configuration=item['configuration'],
                  prediction_freeze_sha256=sha(T12/'PREDICTION_FREEZE.json'),
                  GT_used_for_prediction=False,HOLDOUT_used_for_selection=False,
                  P1=p1_low,P1_NATIVE=p1_native,arms={})
        for arm in ('B0','B1','B2'):
            path=arm_folder(frozen['expected'][index],arm)
            p2=dict(np.load(path/'P2.npz'))
            if all(np.array_equal(p2[key],p1[key]) for key in ('V','F','F_solid')):
                low,native=p1_low,p1_native
            else:
                domain2=env['Domain'](dict(data,body=p2),anchors,env['run009'].b8.CFG['objective008'])
                low=domain2.evaluate(p2['V']);native=domain2.evaluate(p2['V'],native=True)
            case['arms'][arm]=dict(P2=low,P2_NATIVE=native,status=frozen['expected'][index]['arms'][arm]['status'])
        destination=T12/'runs/postfreeze'/item['group']/item['configuration']/'FIT_HOLDOUT.json'
        save(destination,case)
        rows.append(dict(index=index,group=item['group'],configuration=item['configuration'],
                         FIT_N=sum(f['role']=='FIT' for f in p1_native['frames']),
                         HOLDOUT_N=sum(f['role']=='HOLDOUT' for f in p1_native['frames']),
                         path=str(destination),sha256=sha(destination)))
        print('012_HOLDOUT',index,rows[-1]['FIT_N'],rows[-1]['HOLDOUT_N'],flush=True)
    save(T12/'evidence/HOLDOUT_EVALUATION_RECEIPT.json',
         dict(prediction_freeze_sha256=sha(T12/'PREDICTION_FREEZE.json'),
              configurations_N=11,physical_groups_N=8,rows=rows))
    return rows


def shape(source_root=SOURCE_ROOT):
    frozen=require_freeze()
    t8=T8_FROZEN
    for directory in (t8/'code',t8.parent/'TASK-V6-R1-RESTORE-EVIDENCE-DRIVEN-GROWTH-009/code'):
        if str(directory) not in sys.path:sys.path.insert(0,str(directory))
    import gt008
    manifest=read(t8/'evidence/GT_MANIFEST.json')
    if manifest['prediction_freeze_sha256']!=frozen['source_008_freeze_sha256']:
        raise ValueError('GT_MANIFEST_FREEZE_MISMATCH')
    receipt008=read(t8/'evidence/GT_EVALUATION_RECEIPT008.json')
    if receipt008['prediction_freeze_sha256']!=frozen['source_008_freeze_sha256']:
        raise ValueError('008_GT_SCORE_RECEIPT_FREEZE_MISMATCH')
    verified_008={str(Path(row['path']).resolve()):row['sha256'] for row in receipt008['files']}
    t11task=T12.parent/'TASK-V6-R1-FAST-BROAD-ROOT-GROWTH-011'
    receipt011=read(t11task/'evidence/GT_EVALUATION_RECEIPT009.json')
    if receipt011['prediction_freeze_sha256']!=frozen['source_011_freeze_sha256']:
        raise ValueError('011_GT_SCORE_RECEIPT_FREEZE_MISMATCH')
    verified_011={str(Path(row['path']).resolve()):row['sha256'] for row in receipt011['files']}
    entries={entry['group']:entry for entry in manifest['entries']}
    local_manifest=T12/'evidence/NEW_GT_MANIFEST012.json'
    if local_manifest.exists():
        additional=read(local_manifest)
        if additional['prediction_freeze_sha256']!=sha(T12/'PREDICTION_FREEZE.json'):
            raise ValueError('012_NEW_GT_MANIFEST_FREEZE_MISMATCH')
        permitted={row['item']['group'] for row in records()}-set(entries)
        for entry in additional['entries']:
            if entry['group'] not in permitted or entry['group'] in entries:
                raise ValueError('012_NEW_GT_IDENTITY_NOT_IN_MISSING_GROUPS')
            if entry['status'].startswith('VERIFIED') and not all(entry.get(key) for key in
                ('mesh_path','sha256','original_blend','unit_factor_to_mm','DXY_evidence','unit_evidence')):
                raise ValueError('012_NEW_GT_IDENTITY_INCOMPLETE')
            entries[entry['group']]=entry
    evaluate_shape,shape_metrics,load_gt=gt008._runtime()
    scores={};rows=[]
    for record in records():
        item=record['item'];index=record['index'];group=item['group'];conf=item['configuration']
        entry=entries.get(group)
        if entry is None:
            entry=dict(group=group,status='NO_VERIFIED_3D_GT',missing_assets=['NO_008_GT_MANIFEST_ENTRY'])
        case=dict(index=index,group=group,configuration=conf,
                  prediction_freeze_sha256=sha(T12/'PREDICTION_FREEZE.json'),
                  GT_identity=entry,GT_used_for_prediction=False,
                  pose_scope='Independent and fixed-P0 SE(3), scale=1; shape only; deployment pose unknown',
                  volume_status='NOT_EVALUABLE_CAP_SEMANTICS',states={})
        if not entry['status'].startswith('VERIFIED'):
            case['status']='NO_VERIFIED_3D_GT'
        else:
            gt008.asset(entry['mesh_path'],entry['sha256'])
            gt008.asset(entry['original_blend']['path'],entry['original_blend']['sha256'])
            gt=load_gt(entry)
            known=[]
            parent_score_path=t8/'runs/results'/group/conf/'GT_SHAPE.json'
            if parent_score_path.exists():
                if verified_008.get(str(parent_score_path.resolve()))!=sha(parent_score_path):
                    raise ValueError('008_GT_SCORE_RECEIPT_HASH_MISMATCH')
                parent_score=read(parent_score_path)
                if parent_score['GT_identity']!=entry:raise ValueError('GT_IDENTITY_CHANGED')
                T0=np.asarray(parent_score['states']['P0']['T'])
                case['states']['P0']=parent_score['states']['P0']
                original_p2=t8/'runs/results'/group/conf/'P2.npz'
                known.append((dict(np.load(original_p2)),parent_score['states']['P2'],'EXACT_008_P2_REUSE'))
            else:
                p0=dict(np.load(Path(record['source_folder'])/'P0.npz'))
                p0_score=evaluate_shape(p0,gt,volume_comparable=False,
                                        samples=6000,iterations=60,seed=5005)
                T0=np.asarray(p0_score['T'])
                p0_score['fixed_P0']=dict(T=T0,metrics=shape_metrics(p0,gt,T0,
                    samples=6000,seed=5005,volume_comparable=False))
                case['states']['P0']=p0_score
            t11=t11task/'runs/results'/group/conf
            if (t11/'GT_SHAPE.json').exists():
                if verified_011.get(str((t11/'GT_SHAPE.json').resolve()))!=sha(t11/'GT_SHAPE.json'):
                    raise ValueError('011_GT_SCORE_RECEIPT_HASH_MISMATCH')
                prior=read(t11/'GT_SHAPE.json')
                if prior['GT_identity']!=entry:raise ValueError('011_GT_IDENTITY_CHANGED')
                known.append((dict(np.load(t11/'P2.npz')),prior['states']['P2'],'EXACT_011_P2_REUSE'))
            p1_path=Path(record['source_folder'])/'P1.npz';p1=dict(np.load(p1_path))
            bodies={'P1':p1}
            for arm in ('B0','B1','B2'):
                bodies[arm]=dict(np.load(arm_folder(frozen['expected'][index],arm)/'P2.npz'))
            for name,body in bodies.items():
                mesh_key=hashlib.sha256(np.ascontiguousarray(body['V']).tobytes()+
                                        np.ascontiguousarray(body['F']).tobytes()+
                                        np.ascontiguousarray(T0).tobytes()+entry['sha256'].encode()).hexdigest()
                if mesh_key not in scores:
                    match=next(((known_score,mode) for known_body,known_score,mode in known
                                if all(np.array_equal(body[key],known_body[key]) for key in ('V','F','F_solid'))),None)
                    if match is not None:
                        score,mode=match
                    else:
                        score=evaluate_shape(body,gt,volume_comparable=False,
                                             samples=6000,iterations=60,seed=5005)
                        score['fixed_P0']=dict(T=T0,metrics=shape_metrics(body,gt,T0,
                            samples=6000,seed=5005,volume_comparable=False))
                        mode='NEW_FROZEN_PREDICTION_EVALUATED'
                    scores[mesh_key]=(score,mode)
                case['states'][name]=scores[mesh_key][0]
                case.setdefault('evaluation_modes',{})[name]=scores[mesh_key][1]
                print('012_GT',index,name,case['states'][name]['independent']['symmetric_mean_mm'],flush=True)
            case['status']='EVALUATED_ALIGNED_SHAPE'
        destination=T12/'runs/postfreeze'/group/conf/'GT_SHAPE.json'
        save(destination,case)
        rows.append(dict(index=index,group=group,configuration=conf,status=case['status'],
                         path=str(destination),sha256=sha(destination)))
    save(T12/'evidence/GT_EVALUATION_RECEIPT.json',
         dict(prediction_freeze_sha256=sha(T12/'PREDICTION_FREEZE.json'),
              source_GT_manifest_sha256=sha(t8/'evidence/GT_MANIFEST.json'),
              new_GT_manifest_sha256=sha(local_manifest) if local_manifest.exists() else None,
              configurations_N=11,physical_groups_N=8,rows=rows))
    return rows


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('stage',choices=('holdout','shape'))
    parser.add_argument('--source-root',default=str(SOURCE_ROOT));args=parser.parse_args()
    (holdout if args.stage=='holdout' else shape)(args.source_root)
