"""Both camera routes use the original renderer and their own mainline surfaces."""
import traceback
import numpy as np
from parity_common import TASK,OLD,read,save,sha,array_sha,clean
from parity_assets import Assets,common
from difference import compare
import importlib.util
_spec=importlib.util.spec_from_file_location('previous_summary',OLD/'code/report.py')
summaries=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(summaries)

def persist(pair,method,pred):
    path=TASK/'local_results/predictions'/pair['pair_id']/(method+'.npz');path.parent.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(path,RGBA=pred['RGBA'],valid=pred['valid'])
    return dict(prediction_path=str(path.relative_to(TASK)),prediction_sha256=sha(path),support_sha256=array_sha(pred['valid']),RGBA_sha256=array_sha(pred['RGBA']))

def table(name,rows):
    summaries.TASK=TASK;summaries.table(name,clean(rows))

def main():
    pairs=read(TASK/'provenance/PAIRS.json');assets=Assets();assets.bind_pairs(pairs)
    rows=[];diffs=[];sensitivity=[];sensitivity_diffs=[];errors=[]
    for ix,pair in enumerate(pairs):
        po=pair['pose'];preds={};nocads={};local=[];b=assets.target(pair)
        simple={k:v for k,v in pair.items() if k!='pose'}
        for method in ['Ring_first','SIFT']:
            metric=pair['ring_available'] if method=='Ring_first' else po['scale_valid']
            row=dict(simple,method=method,registered_pair=pair['ring_available'] if method=='Ring_first' else po['registered_pair'],
                geometric_pair=pair['ring_historical_geometry_pass'] if method=='Ring_first' else po['geometric_pair'],scale_valid=metric,
                render_status='NOT_EVALUABLE',failure_stage='POSE',reason='NO_HISTORICAL_RING_POSE' if method=='Ring_first' else po['reason'],
                target_coverage=None,IoU=None,RGB_MAE_0_255=None,target_Polyp_pixels=int((b['labels']==1).sum()),prediction_valid_pixels=None,
                common_pixels=None,uncovered_target_pixels=None,predicted_outside_target_pixels=None,shared_B_pixels=None,shared_B_RGB_MAE_0_255=None,
                visibility='ORIGINAL_MAINLINE_CAD_FIRST_HIT; FIXED_COMMON_GEOMETRY',GT_used=False)
            if metric:
                try:
                    key=pair['source_id'] if method=='Ring_first' else pair['hero_job_id']
                    if key is None:raise ValueError(pair['hero_eligibility_reason'])
                    a=assets.source(key)
                    if not len(a['F']):raise ValueError('OWN_HERO_TRUSTED_SURFACE_EMPTY')
                    C=assets.ring_relative(pair) if method=='Ring_first' else np.asarray(po['B_c2w_in_A_mm'])
                    ring,cad=assets.fixed_cad(pair['pair_id']);target=dict(b,pose=C,ring=ring)
                    pred=common.prior.project(a,target,cad=True);artifact=persist(pair,method,pred)
                    m,_,_=common.score(pred,target);row.update(m,**artifact,render_status='SUCCESS',failure_stage=None,reason=None,
                        source_key=key,native_depth_path=a['record']['meta']['source']['native_depth'],native_depth_sha256=a['record']['meta']['source']['native_sha256'],
                        source_vertices_sha256=array_sha(a['V']),source_faces_sha256=array_sha(a['F']),source_colors_sha256=array_sha(a['C']),
                        CAD=cad,baseline_mm=float(np.linalg.norm(C[:3,3])),optical_axis_deg=float(np.degrees(np.arccos(np.clip(C[2,2],-1,1)))))
                    preds[method]=pred
                    try:
                        pred_no=common.prior.project(a,target,cad=False);mn,_,_=common.score(pred_no,target)
                        sensitivity.append(dict(simple,method=method,render_status='SUCCESS',**mn));nocads[method]=pred_no
                    except Exception as sensitivity_error:
                        sensitivity.append(dict(simple,method=method,render_status='NOT_EVALUABLE',reason=repr(sensitivity_error),IoU=None,target_coverage=None))
                except Exception as e:
                    row.update(failure_stage='HERO_OR_RENDER',reason=str(e))
                    if pair.get('hero_job_id') and method=='SIFT' or method=='Ring_first':errors.append(dict(pair_id=pair['pair_id'],method=method,error=repr(e),traceback=traceback.format_exc()))
            local.append(row)
        if len(preds)==2:
            diffs.append(dict(simple,**compare(preds['Ring_first']['RGBA'],preds['SIFT']['RGBA'])))
            if len(nocads)==2:sensitivity_diffs.append(dict(simple,**compare(nocads['Ring_first']['RGBA'],nocads['SIFT']['RGBA'])))
            intersection=preds['Ring_first']['valid']&preds['SIFT']['valid']&(b['labels']==1)
            for row in local:
                err=np.abs(preds[row['method']]['RGBA'][:,:,:3].astype(float)-b['rgb']).mean(2)
                row.update(shared_B_pixels=int(intersection.sum()),shared_B_RGB_MAE_0_255=float(err[intersection].mean()) if intersection.any() else None)
        rows.extend(local)
        if ix%100==0 or ix+1==len(pairs):
            table('PAIR_METRICS',rows);table('DIFFERENCES',diffs)
            print('RENDER',ix+1,'/',len(pairs),'joint',len(diffs),flush=True)
    table('NO_CAD_SENSITIVITY',sensitivity);table('NO_CAD_DIFFERENCES',sensitivity_diffs)
    save(TASK/'logs/RENDER_ERRORS.json',errors)
    ranked=sorted([d for d in diffs if d['D_image'] is not None],key=lambda d:(-d['D_image'],d['pair_id']))
    table('D_IMAGE_RANKING',ranked);table('TOP10',ranked[:10]);table('SHAPE_RANKING',sorted(ranked,key=lambda d:(-d['shape_disagreement'],d['pair_id'])))
    maxima={}
    for name,field in [('overall',None),('new_groups','new_group'),('independent_B','independent_B'),('cross_video','cross_video')]:
        sub=[r for r in ranked if field is None or r[field]];maxima[name]=dict(sample_count=len(sub),maximum=sub[0] if sub else None)
    save(TASK/'metrics/MAXIMA.json',maxima)
    save(TASK/'metrics/RENDER_COMPLETE.json',dict(pairs=len(pairs),rows=len(rows),joint=len(diffs),evaluable=len(ranked),
        metrics_sha256=sha(TASK/'metrics/PAIR_METRICS.json'),differences_sha256=sha(TASK/'metrics/DIFFERENCES.json')))

if __name__=='__main__':main()
