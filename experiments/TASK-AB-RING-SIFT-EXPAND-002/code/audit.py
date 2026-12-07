"""Independent post-run arithmetic, provenance and prediction/display audit."""
import json
from pathlib import Path
import numpy as np
from common import TASK,read,save,sha,array_sha,score
from assets import Assets
from difference import compare

def main():
    frozen=read(TASK/'provenance/FROZEN_COMPLETE.json')
    for name,digest in frozen['artifacts'].items():assert sha(TASK/'provenance'/name)==digest,name
    pairs=read(TASK/'provenance/PAIRS.json');by_pair={r['pair_id']:r for r in pairs}
    rows=read(TASK/'metrics/PAIR_METRICS.json');assert len(rows)==2*len(pairs)
    assert {(r['pair_id'],r['method']) for r in rows}=={(p['pair_id'],m) for p in pairs for m in ['Ring_first','SIFT']}
    assert len(read(TASK/'provenance/GROUPS.json'))==39
    assert len({v['raw_sha256'] for v in read(TASK/'provenance/VIDEOS.json')})==79
    done=read(TASK/'metrics/RENDER_COMPLETE.json')
    assert done['metrics_sha256']==sha(TASK/'metrics/PAIR_METRICS.json')
    assert done['differences_sha256']==sha(TASK/'metrics/DIFFERENCES.json')
    assets=Assets();successful={};failures=0;checked=0;mask_changes=0
    for row in rows:
        if row['render_status']!='SUCCESS':
            assert row['RGB_MAE_0_255'] is None and row['prediction_valid_pixels'] is None
            assert row['reason'];failures+=1;continue
        path=TASK/row['prediction_path'];assert sha(path)==row['prediction_sha256']
        pred=np.load(path);assert array_sha(pred['valid'])==row['support_sha256']
        assert np.array_equal(pred['valid'],pred['RGBA'][:,:,3]>0)
        b=assets.target(by_pair[row['pair_id']]);fresh,_,_=score(pred,b)
        for k,value in fresh.items():
            if k in row:assert row[k]==value or (isinstance(value,float) and np.isclose(row[k],value,rtol=0,atol=1e-12)),(row['pair_id'],row['method'],k)
        assert row['common_pixels']+row['uncovered_target_pixels']==row['target_Polyp_pixels']
        assert row['common_pixels']+row['predicted_outside_target_pixels']==row['prediction_valid_pixels']
        before=array_sha(pred['RGBA']);score(pred,dict(b,labels=np.roll(b['labels'],137,axis=1)))
        assert before==array_sha(pred['RGBA']);mask_changes+=1
        successful[row['pair_id'],row['method']]=row;checked+=1
    differences=read(TASK/'metrics/DIFFERENCES.json');evaluated=[]
    joint={p['pair_id'] for p in pairs if all((p['pair_id'],m) in successful for m in ['Ring_first','SIFT'])}
    assert len(differences)==len(joint) and {d['pair_id'] for d in differences}==joint
    for d in differences:
        a=np.load(TASK/successful[d['pair_id'],'Ring_first']['prediction_path'])['RGBA']
        b=np.load(TASK/successful[d['pair_id'],'SIFT']['prediction_path'])['RGBA']
        actual=compare(a,b)
        for k,v in actual.items():assert d[k]==v,(d['pair_id'],k)
        if d['D_image'] is not None:evaluated.append(d)
        else:assert d['status']=='NOT_EVALUABLE_BOTH_EMPTY'
    ranked=read(TASK/'metrics/D_IMAGE_RANKING.json')
    expected=sorted(evaluated,key=lambda r:(-r['D_image'],r['pair_id']))
    assert [r['pair_id'] for r in ranked]==[r['pair_id'] for r in expected]
    maxima=read(TASK/'metrics/MAXIMA.json')
    for subset,field in [('overall',None),('new_groups','new_group'),('independent_B','independent_B'),('cross_video','cross_video')]:
        candidates=[r for r in expected if field is None or by_pair[r['pair_id']][field]]
        assert maxima[subset]['sample_count']==len(candidates)
        assert (maxima[subset]['maximum']['pair_id'] if candidates else maxima[subset]['maximum'])==(candidates[0]['pair_id'] if candidates else None)
    assert [r['pair_id'] for r in read(TASK/'metrics/TOP10.json')]==[r['pair_id'] for r in expected[:10]]
    assert [r['pair_id'] for r in read(TASK/'metrics/SHAPE_RANKING.json')]==[r['pair_id'] for r in sorted(evaluated,key=lambda r:(-r['shape_disagreement'],r['pair_id']))]
    image_index=read(TASK/'metrics/FIGURE_INDEX.json')
    selected={maxima[k]['maximum']['pair_id'] for k in ['overall','independent_B'] if maxima[k]['maximum']}
    expected_images={(p,m) for p in selected for m in ['Ring_first','SIFT']}
    assert len(image_index)==len(expected_images) and {(r['pair_id'],r['method']) for r in image_index}==expected_images
    for im in image_index:
        row=successful[im['pair_id'],im['method']]
        assert im['foreground_RGBA_sha256']==row['RGBA_sha256']
        assert im['foreground_support_sha256']==row['support_sha256']
        assert sha(TASK/im['figure'])==im['figure_sha256']
        if im.get('CAD'):assert im['CAD']['display_only'] and not im['CAD']['used_in_ranking']
        assert im['background_status'] in ['NATIVE_A_BACKGROUND_RENDERED_UNDER_THIS_METHOD_POSE','MISSING_NATIVE_BACKGROUND']
    summary=dict(status='PASS',frozen_artifacts_verified=len(frozen['artifacts']),groups=39,unique_videos=79,
                 attempted_pairs=len(pairs),method_rows=len(rows),predictions_recomputed=checked,NA_method_rows=failures,
                 mask_permutation_checks=mask_changes,joint_rendered=len(differences),D_evaluable=len(evaluated),
                 ranked_pairs=len(ranked),full_six_panel_figures=len(image_index),foreground_display_hashes_unchanged=True,
                 ranking_recomputed=True,independent_3D_accuracy='NOT_EVALUABLE_NO_INDEPENDENT_GT',
                 code_sha256={p.name:sha(p) for p in (TASK/'code').glob('*.py')})
    save(TASK/'metrics/AUDIT.json',summary);print(json.dumps(summary,indent=2),flush=True)

if __name__=='__main__':main()
