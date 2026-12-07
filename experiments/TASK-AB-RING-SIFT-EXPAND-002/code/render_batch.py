"""Frozen pair enumeration -> reused foreground predictions -> output-only rank."""
import argparse
import traceback
from pathlib import Path
import numpy as np
from common import TASK,PREVIOUS,read,save,sha,array_sha,table,foreground,score,prior
from assets import Assets
from difference import compare


def persist(pair,method,pred):
    directory=TASK/'local_results/predictions'/pair['pair_id'];directory.mkdir(parents=True,exist_ok=True)
    path=directory/(method+'.npz')
    np.savez_compressed(path,RGBA=pred['RGBA'],valid=pred['valid'])
    return dict(prediction_path=str(path.relative_to(TASK)),prediction_sha256=sha(path),
                support_sha256=array_sha(pred['valid']),RGBA_sha256=array_sha(pred['RGBA']))


def pose_map():
    data=read(TASK/'metrics/PAIR_POSES.json')
    return {p['pair_id']:p for p in data}


def render_all():
    frozen=read(TASK/'provenance/FROZEN_COMPLETE.json')
    for name,digest in frozen['artifacts'].items():assert sha(TASK/'provenance'/name)==digest,name
    assets=Assets();pairs=read(TASK/'provenance/PAIRS.json');poses=pose_map()
    save(TASK/'provenance/RENDER_EXECUTION.json',dict(pairs_sha256=sha(TASK/'provenance/PAIRS.json'),
         solver_pairs_sha256=sha(TASK/'metrics/PAIR_POSES.json'),protocol_sha256=sha(TASK/'provenance/ANALYSIS_PROTOCOL.json'),
         code_sha256={p.name:sha(p) for p in (TASK/'code').glob('*.py')},status='STARTED'))
    rows=[];diffs=[];failures=[];last_group=None
    for ix,pair in enumerate(pairs):
        status=poses[pair['pair_id']];preds={};localrows=[]
        try:a=assets.source(pair['source_id']);b=assets.target(pair);source_error=None
        except Exception as e:source_error=repr(e);failures.append(dict(pair_id=pair['pair_id'],error=source_error,traceback=traceback.format_exc()))
        for method in ['Ring_first','SIFT']:
            registered=pair['ring_available'] if method=='Ring_first' else status.get('registered_pair',False)
            geometry=pair.get('ring_historical_geometry_pass',False) if method=='Ring_first' else status.get('geometric_pair',False)
            metric=pair['ring_available'] if method=='Ring_first' else status.get('scale_valid',False)
            row=dict(pair,method=method,registered_pair=registered,geometric_pair=geometry,scale_valid=metric,
                     metric_pose_status='HISTORICAL_AVAILABLE' if method=='Ring_first' and metric else status.get('metric_pose_status') if method=='SIFT' else 'NOT_AVAILABLE',
                     render_status='NOT_EVALUABLE',failure_stage='INPUT' if source_error else 'POSE',
                     reason=source_error or (status.get('reason') if method=='SIFT' else 'NO_HISTORICAL_RING_POSE'),
                     target_coverage=None,IoU=None,RGB_MAE_0_255=None,
                     target_Polyp_pixels=int((b['labels']==1).sum()) if not source_error else None,
                     prediction_valid_pixels=None,common_pixels=None,uncovered_target_pixels=None,
                     predicted_outside_target_pixels=None,outside_target_fraction_prediction=None,
                     shared_B_pixels=None,shared_B_RGB_MAE_0_255=None,
                     visibility='NO_TARGET_CAD; same trusted A camera-local surface',GT_used=False)
            if not source_error and metric:
                try:
                    C=assets.ring_relative(pair) if method=='Ring_first' else np.asarray(status['B_c2w_in_A_mm'])
                    target=dict(b,pose=C)
                    pred=foreground(a,target)
                    # Persist uncut foreground before post-hoc true-B scoring.
                    artifact=persist(pair,method,pred)
                    metrics,mae,common=score(pred,b)
                    row.update(metrics);row.update(artifact)
                    row.update(render_status='SUCCESS',failure_stage=None,reason=None,
                               baseline_mm=float(np.linalg.norm(C[:3,3])),
                               optical_axis_deg=float(np.degrees(np.arccos(np.clip(C[2,2],-1,1)))))
                    preds[method]=pred
                except Exception as e:
                    row.update(failure_stage='RENDER',reason=repr(e))
                    failures.append(dict(pair_id=pair['pair_id'],method=method,error=repr(e),traceback=traceback.format_exc()))
            localrows.append(row)
        if len(preds)==2:
            result=compare(preds['Ring_first']['RGBA'],preds['SIFT']['RGBA'])
            if result['D_image'] is not None:
                common=preds['Ring_first']['valid']&preds['SIFT']['valid']&(b['labels']==1)
                for row in localrows:
                    error=np.abs(preds[row['method']]['RGBA'][:,:,:3].astype(float)-b['rgb']).mean(2)
                    row.update(shared_B_pixels=int(common.sum()),shared_B_RGB_MAE_0_255=float(error[common].mean()) if common.any() else None)
            diffs.append(dict(pair,**result))
        rows.extend(localrows)
        if last_group!=pair['group'] or ix==len(pairs)-1:
            table('PAIR_METRICS',rows);table('DIFFERENCES',diffs);save(TASK/'logs/RENDER_FAILURES.json',failures)
            print('RENDER',ix+1,'/',len(pairs),'joint',len(diffs),'group',pair['group'],flush=True)
            last_group=pair['group']
    table('PAIR_METRICS',rows);table('DIFFERENCES',diffs)
    save(TASK/'logs/RENDER_FAILURES.json',failures)
    save(TASK/'metrics/RENDER_COMPLETE.json',dict(pair_count=len(pairs),method_rows=len(rows),joint_rendered=len(diffs),joint_nonempty=sum(d['D_image'] is not None for d in diffs),
         render_failures=len(failures),pairs_sha256=sha(TASK/'provenance/PAIRS.json'),
         metrics_sha256=sha(TASK/'metrics/PAIR_METRICS.json'),differences_sha256=sha(TASK/'metrics/DIFFERENCES.json')))
    rank()


def rank():
    rows=[r for r in read(TASK/'metrics/DIFFERENCES.json') if r['D_image'] is not None]
    ranked=sorted(rows,key=lambda r:(-r['D_image'],r['pair_id']))
    for i,row in enumerate(ranked):row['D_rank']=i+1
    shapes=sorted(rows,key=lambda r:(-r['shape_disagreement'],r['pair_id']))
    for i,row in enumerate(shapes):row['shape_rank']=i+1
    table('D_IMAGE_RANKING',ranked);table('SHAPE_RANKING',shapes);table('TOP10',ranked[:10])
    filters={'overall':lambda r:True,'new_groups':lambda r:r['new_group'],
             'independent_B':lambda r:r['independent_B'],'cross_video':lambda r:r['cross_video']}
    maxima={k:dict(sample_count=len(subset),maximum=subset[0] if subset else None) for k,fn in filters.items() if (subset:=[r for r in ranked if fn(r)]) or True}
    save(TASK/'metrics/MAXIMA.json',maxima)


def regression():
    assets=Assets();pairs=[p for p in read(TASK/'provenance/PAIRS.json') if p['historical_pair']]
    old={(r['case'],r['method']):r for r in read(PREVIOUS/'metrics/POSE_RENDER.json')}
    rows=[]
    for pair in pairs:
        a=assets.source(pair['source_id']);b=assets.target(pair);case=pair['pair_id'];preds={}
        result=read(TASK/'local_results/regression001/local_results/poses'/case/'RESULT.json')
        for method,old_method in [('Ring_first','1B_Ring_no_CAD'),('SIFT','1B_SIFT_A_scale_no_CAD')]:
            previous=old[case,old_method]
            if method=='SIFT' and result['B_c2w_in_A_mm'] is None:
                rows.append(dict(case=case,method=method,status='EXACT_NOT_EVALUABLE',reason=result['reason']));continue
            target=dict(b,pose=assets.ring_relative(pair) if method=='Ring_first' else np.asarray(result['B_c2w_in_A_mm']))
            pred=foreground(a,target);m,_,_=score(pred,b)
            oldpred=np.load(PREVIOUS/'local_results/predictions'/case/(old_method+'.npz'))
            count_keys=['target_Polyp_pixels','prediction_valid_pixels','common_pixels','uncovered_target_pixels','predicted_outside_target_pixels']
            matches={k:m[k]==previous[k] for k in count_keys}
            assert all(matches.values()),(case,method,m,previous)
            assert np.array_equal(pred['valid'],oldpred['valid']),(case,method,'SUPPORT_DRIFT')
            # The original Ring arm raycast COMMON float32 coordinates, whereas
            # the requested expanded arms both use A-local coordinates. Replay
            # the unchanged original numerical frame too; never hide rounding.
            if method=='Ring_first':
                _,wa,wb,_,_,_=prior.load_case(case);original_replay=foreground(wa,wb)
            else:original_replay=pred
            assert np.array_equal(original_replay['RGBA'],oldpred['RGBA']),(case,method,'ORIGINAL_RGBA_DRIFT')
            delta=pred['RGBA'].astype(int)-oldpred['RGBA'].astype(int)
            assert np.max(abs(delta))<=1,(case,method,'MORE_THAN_FLOAT32_QUANTIZATION')
            rows.append(dict(case=case,method=method,status='EXACT_SUPPORT_AND_COUNTS; ORIGINAL_RENDER_RGBA_EXACT',counts=m,
                             original_RGB_MAE_0_255=previous['RGB_MAE_0_255'],canonical_A_local_RGB_MAE_0_255=m['RGB_MAE_0_255'],
                             A_local_changed_channels=int((delta[:,:,:3]!=0).sum()),A_local_max_channel_delta=int(abs(delta).max()),
                             support_sha256=array_sha(pred['valid']),RGBA_sha256=array_sha(pred['RGBA'])))
            preds[method]=pred
        if len(preds)==2:
            d=compare(preds['Ring_first']['RGBA'],preds['SIFT']['RGBA'])
            expected={'Ip20_R10_005':.22196,'Ip56_R10_004':.17446}[case]
            assert abs(d['shape_disagreement']-expected)<.000005
            rows[-1].update(prediction_disagreement=d,task_shape_reference=expected)
    table('RENDER_REGRESSION001',rows)
    print('REGRESSION001_PIXELS',len(rows),'exact',flush=True)


def main():
    p=argparse.ArgumentParser();p.add_argument('--regression-only',action='store_true');args=p.parse_args()
    if args.regression_only:regression()
    else:regression();render_all()

if __name__=='__main__':main()
