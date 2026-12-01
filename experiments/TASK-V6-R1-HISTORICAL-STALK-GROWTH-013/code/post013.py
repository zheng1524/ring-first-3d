"""Freeze first, then reuse verified 012 common-frame/GT baselines."""
from context013 import *
import argparse,time,subprocess


def freeze():
    destination=T/'PREDICTION_FREEZE.json'
    if destination.exists():raise FileExistsError('PREDICTIONS_ALREADY_FROZEN')
    results=[];files=[];source_rows=[]
    for i in range(11):
        out=folder(i);r=read(out/'RESULT.json');sr=read(out/'SOURCE.json')
        assert r['index']==i and r['GT_read'] is False and r['HOLDOUT_used_for_selection'] is False
        assert r['P2_sha256']==sha(out/'P2.npz')
        p1=dict(np.load(Path(sr['source_folder'])/'P1.npz'));p2=dict(np.load(out/'P2.npz'))
        if r['status']!='ACCEPTED_CONNECTED_GROWTH':
            for key in ('V','F','F_solid','inferred_base_faces'):assert np.array_equal(p1[key],p2[key]),'UNACCEPTED_REPLACED_P1'
        else:
            assert r['acceptance']['status']=='ACCEPTED' and not r['acceptance']['reasons']
            assert r['acceptance']['FCL']['status']=='PASS'
        for f in sorted(out.rglob('*')):
            if f.is_file() and f.suffix in ('.json','.npz','.csv'):
                files.append(dict(path=str(f),sha256=sha(f),bytes=f.stat().st_size))
        results.append(dict(index=i,group=r['group'],configuration=r['configuration'],status=r['status'],P2_sha256=r['P2_sha256']))
        source_rows.append(dict(index=i,group=r['group'],configuration=r['configuration'],source_folder=sr['source_folder'],
            P1_sha256=sr['P1_sha256'],source012_path=sr['source012_path'],source012_sha256=sr['source012_sha256'],
            coordinate_frame=sr['coordinate_frame'],coordinate_status=sr['coordinate_status'],SCREEN=sr['screen_decision'],
            source_008_code_key=sr['source_008_code_key'],final_status=r['status']))
    code=[]
    for p in sorted((T/'code').glob('*.py')):code.append(dict(path=str(p),sha256=sha(p)))
    imported=[]
    for m in list(sys.modules.values()):
        name=getattr(m,'__file__',None)
        if not name:continue
        p=Path(name).resolve()
        if p.suffix=='.py' and ('ring_first' in str(p) or '/new-polyp-dxy/' in str(p)) and T not in p.parents and p.exists():
            imported.append(dict(path=str(p),sha256=sha(p)))
    assert len(results)==11 and len({r['group'] for r in results})==8
    save(destination,dict(status='FROZEN',created_epoch=time.time(),commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=W,text=True).strip(),
         source012_prediction_freeze_sha256=sha(T12/'PREDICTION_FREEZE.json'),expected=results,files=files,code=code,imported_code=imported,
         GT_accessed=False,HOLDOUT_used_for_prediction=False,physical_groups_N=8,configurations_N=11))
    table(T/'evidence/SOURCES.csv',source_rows)
    print('013_FROZEN',sha(destination),len(files),flush=True)


def require_freeze():
    frozen=read(T/'PREDICTION_FREEZE.json')
    for f in frozen['files']:
        if sha(f['path'])!=f['sha256']:raise ValueError('FROZEN_ASSET_CHANGED:'+f['path'])
    return frozen


def verified_prior(index,kind):
    receipt=read(T12/'evidence'/('HOLDOUT_EVALUATION_RECEIPT.json' if kind=='FIT_HOLDOUT' else 'GT_EVALUATION_RECEIPT.json'))
    assert receipt['prediction_freeze_sha256']==sha(T12/'PREDICTION_FREEZE.json')
    row=next(r for r in receipt['rows'] if r['index']==index)
    assert sha(row['path'])==row['sha256']
    return read(row['path']),row


def evaluate():
    frozen=require_freeze();native_rows=[];gt_rows=[];receipt_rows=[]
    for i in range(11):
        out=folder(i);r=read(out/'RESULT.json');prior,pr=verified_prior(i,'FIT_HOLDOUT')
        src=read(out/'SOURCE.json');p1=dict(np.load(Path(src['source_folder'])/'P1.npz'));p2=dict(np.load(out/'P2.npz'))
        unchanged=all(np.array_equal(p1[k],p2[k]) for k in ('V','F','F_solid'))
        if unchanged:pn=prior['P1_NATIVE'];new=pn
        else:
            s,_=source(i);data=s[1];anchors=ENV['select_anchors'](ENV['RawDomain'](data))
            domain=ENV['Domain'](dict(data,body=p2),anchors,ENV['run009'].b8.CFG['objective008'])
            pn=prior['P1_NATIVE'];new=domain.evaluate(p2['V'],native=True)
        comparison=dict(index=i,status=r['status'],P1_NATIVE=pn,P2_NATIVE=new,source012=pr,
                        evaluation_mode='EXACT_P1_REUSE' if unchanged else 'NEW_FROZEN_P2_NATIVE',
                        prediction_freeze_sha256=sha(T/'PREDICTION_FREEZE.json'))
        save(T/'postfreeze'/str(i)/'FIT_HOLDOUT.json',comparison)
        newby={f['id']:f for f in new['frames']}
        armby={arm:{f['id']:f for f in prior['arms'][arm]['P2_NATIVE']['frames']} for arm in ('B0','B1','B2')}
        for f in pn['frames']:
            n=newby[f['id']];rr=dict(index=i,group=r['group'],configuration=r['configuration'],id=f['id'],role=f['role'],
                P1_IoU=f['IoU'],P2_IoU=n['IoU'],P1_boundary_px=f['Boundary_MAE_px'],P2_boundary_px=n['Boundary_MAE_px'],
                paired_original_frame=True,DXY_new_frame=False)
            for arm in armby:
                a=armby[arm][f['id']];rr.update({arm+'_IoU':a['IoU'],arm+'_boundary_px':a['Boundary_MAE_px']})
            native_rows.append(rr)
        oldgt,gtr=verified_prior(i,'GT_SHAPE');entry=oldgt['GT_identity'];scores=dict(P0=oldgt['states'].get('P0'),P1=oldgt['states'].get('P1'))
        if unchanged:scores['P2']=scores['P1']
        elif entry['status'].startswith('VERIFIED'):
            import gt008
            evaluate_shape,shape_metrics,load_gt=gt008._runtime()
            assert sha(entry['mesh_path'])==entry['sha256'];assert sha(entry['original_blend']['path'])==entry['original_blend']['sha256']
            gt=load_gt(entry);score=evaluate_shape(p2,gt,volume_comparable=False,samples=6000,iterations=60,seed=5005)
            T0=np.asarray(scores['P0']['T']);score['fixed_P0']=dict(T=T0,metrics=shape_metrics(p2,gt,T0,samples=6000,seed=5005,volume_comparable=False));scores['P2']=score
        else:scores['P2']=None
        save(T/'postfreeze'/str(i)/'GT_SHAPE.json',dict(index=i,GT_identity=entry,states=scores,source012=gtr,
             prediction_freeze_sha256=sha(T/'PREDICTION_FREEZE.json'),pose_scope=oldgt['pose_scope'],volume_status='NOT_EVALUABLE_CAP_SEMANTICS',
             evaluation_mode='EXACT_P1_REUSE' if unchanged else 'NEW_FROZEN_P2'))
        gr=dict(index=i,group=r['group'],configuration=r['configuration'],GT_status=entry['status'],status=r['status'],GT_pose='shape-only rigid alignment; deployment unknown')
        for state in ('P1','P2'):
            score=scores[state]
            if score:
                for threshold,metrics in score['independent'].get('thresholds',{}).items():
                    for metric,value in metrics.items():
                        if isinstance(value,(int,float)):gr[state+'_independent_'+metric+'_'+threshold+'mm']=value
                for key,value in score['independent'].items():
                    if isinstance(value,(int,float)):gr[state+'_independent_'+key]=value
                for key,value in score.get('fixed_P0',{}).get('metrics',{}).items():
                    if isinstance(value,(int,float)):gr[state+'_fixed_P0_'+key]=value
        for arm in ('B0','B1','B2'):
            for threshold,metrics in oldgt['states'][arm]['independent'].get('thresholds',{}).items():
                for metric,value in metrics.items():
                    if isinstance(value,(int,float)):gr['012_'+arm+'_'+metric+'_'+threshold+'mm']=value
            for key,value in oldgt['states'][arm]['independent'].items():
                if isinstance(value,(int,float)):gr['012_'+arm+'_'+key]=value
        gt_rows.append(gr);receipt_rows.append(dict(index=i,prior_native=pr,prior_gt=gtr,unchanged_P1=unchanged))
        print('013_POSTEVAL',i,'P1_REUSE' if unchanged else 'NEW_P2',flush=True)
    table(T/'evidence/COMMON_FRAME_COMPARISON.csv',native_rows);table(T/'evidence/GT_COMPARISON.csv',gt_rows)
    save(T/'evidence/POSTEVALUATION_RECEIPT.json',dict(prediction_freeze_sha256=sha(T/'PREDICTION_FREEZE.json'),rows=receipt_rows,
         original_FIT_N=sum(r['role']=='FIT' for r in native_rows),original_HOLDOUT_N=sum(r['role']=='HOLDOUT' for r in native_rows)))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['freeze','evaluate']);a=p.parse_args()
    (freeze if a.stage=='freeze' else evaluate)()
