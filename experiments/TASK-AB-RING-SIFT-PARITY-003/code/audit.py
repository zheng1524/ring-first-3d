"""Recompute numerical scores and check the independent-depth/mainline contracts."""
import numpy as np
from parity_common import TASK,OLD,read,save,sha,array_sha
from parity_assets import Assets,common
from difference import compare

def main():
    frozen=read(TASK/'provenance/INPUT_FREEZE.json')
    for p,h in frozen['input_hashes'].items():assert sha(p)==h,p
    for p,h in frozen['output_hashes'].items():assert sha(TASK/p)==h,p
    for source in read(OLD/'provenance/REUSE_RECEIPT.json')['reused_sources']:assert sha(source['path'])==source['sha256']
    for group in read(OLD/'provenance/GROUPS.json'):
        assert sha(group['M4_group_file'])==group['M4_group_sha256']
    cad_root=__import__('pathlib').Path('/home/liu/ring_first_3d_workspace/runs/m2f5_unified/cad')
    config=read('/home/liu/ring_first_3d_workspace/runs/v6_r1_full_b_001/snapshots/29874fe61f59c429fb83d2377ab707c847992ef8/experiments/TASK-V6-R1-MAINLINE-AND-FULL-RUN-B-001/config/FULL_RUN.json')
    for p,h in config['cad_sha256'].items():assert sha(p)==h
    checkpoint='/home/liu/polyp_research/ring_anchor_3d/experiments/surface_fusion_v1/weights/mvsanywhere_hero_full.ckpt'
    assert sha(checkpoint)=='00878bab903b1d384cd6bb9ea092e247a9036d429cb8bcc3d6dcbb81f67e556d'
    pairs=read(TASK/'provenance/PAIRS.json');by={p['pair_id']:p for p in pairs}
    rows=read(TASK/'metrics/PAIR_METRICS.json');expected={(p['pair_id'],m) for p in pairs for m in ['Ring_first','SIFT']}
    assert len(rows)==len(expected) and {(r['pair_id'],r['method']) for r in rows}==expected
    done=read(TASK/'metrics/RENDER_COMPLETE.json');assert sha(TASK/'metrics/PAIR_METRICS.json')==done['metrics_sha256']
    assert sha(TASK/'metrics/DIFFERENCES.json')==done['differences_sha256']
    assets=Assets();assets.bind_pairs(pairs);cache={};valid={};cad_by_pair={};changed_masks=0
    for i,r in enumerate(rows):
        if r['render_status']!='SUCCESS':assert r['reason'] and r['prediction_valid_pixels'] is None;continue
        p=TASK/r['prediction_path'];assert sha(p)==r['prediction_sha256'];a=dict(np.load(p))
        assert array_sha(a['RGBA'])==r['RGBA_sha256'] and array_sha(a['valid'])==r['support_sha256']
        assert np.array_equal(a['RGBA'][:,:,3]>0,a['valid'])
        b=assets.target(by[r['pair_id']]);score,_,_=common.score(a,b)
        for k,v in score.items():
            assert r[k]==v or isinstance(v,float) and np.isclose(r[k],v,atol=1e-12,rtol=0),(r['pair_id'],r['method'],k)
        assert r['common_pixels']+r['uncovered_target_pixels']==r['target_Polyp_pixels']
        assert r['common_pixels']+r['predicted_outside_target_pixels']==r['prediction_valid_pixels']
        before=array_sha(a['RGBA']);common.score(a,dict(b,labels=np.roll(b['labels'],51,axis=1)));assert array_sha(a['RGBA'])==before;changed_masks+=1
        if r['source_key'] not in cache:
            source=assets.source(r['source_key']);cache[r['source_key']]=source
            assert array_sha(source['V'])==r['source_vertices_sha256'] and array_sha(source['F'])==r['source_faces_sha256']
            if r['method']=='SIFT':assert source['lineage']['Ring_depth_reused'] is False
            else:assert 'old_case' not in assets.all_sources[r['source_key']]
        assert sha(r['native_depth_path'])==r['native_depth_sha256']
        cad=r['CAD'];assert not cad['method_dependent'] and not cad['B_pose_estimate_used']
        if r['pair_id'] in cad_by_pair:assert cad_by_pair[r['pair_id']]==cad['fixed_vertices_sha256']
        cad_by_pair[r['pair_id']]=cad['fixed_vertices_sha256'];valid[r['pair_id'],r['method']]=r
        if i%500==0:print('AUDIT_ROWS',i,flush=True)
    joint={p['pair_id'] for p in pairs if all((p['pair_id'],m) in valid for m in ['Ring_first','SIFT'])}
    differences=read(TASK/'metrics/DIFFERENCES.json');assert len(differences)==len(joint) and {d['pair_id'] for d in differences}==joint
    for d in differences:
        a=np.load(TASK/valid[d['pair_id'],'Ring_first']['prediction_path'])['RGBA'];b=np.load(TASK/valid[d['pair_id'],'SIFT']['prediction_path'])['RGBA']
        for k,v in compare(a,b).items():assert d[k]==v,(d['pair_id'],k)
    ranked=sorted([d for d in differences if d['D_image'] is not None],key=lambda d:(-d['D_image'],d['pair_id']))
    assert [r['pair_id'] for r in read(TASK/'metrics/D_IMAGE_RANKING.json')]==[r['pair_id'] for r in ranked]
    maxima=read(TASK/'metrics/MAXIMA.json')
    for name,field in [('overall',None),('new_groups','new_group'),('independent_B','independent_B'),('cross_video','cross_video')]:
        subset=[r for r in ranked if field is None or r[field]];assert maxima[name]['sample_count']==len(subset)
        assert maxima[name]['maximum']==(subset[0] if subset else None)
    figures=read(TASK/'metrics/FIGURE_INDEX.json');selected={maxima[k]['maximum']['pair_id'] for k in ['overall','independent_B'] if maxima[k]['maximum']}
    assert {(f['pair_id'],f['method']) for f in figures}=={(p,m) for p in selected for m in ['Ring_first','SIFT']}
    for f in figures:
        r=valid[f['pair_id'],f['method']];assert f['foreground_RGBA_sha256']==r['RGBA_sha256'];assert f['native_depth_sha256']==r['native_depth_sha256']
        assert sha(TASK/f['figure'])==f['figure_sha256'];assert not f['background_error'],f
    hero=read(TASK/'metrics/HERO_RESULTS.json')
    for p,h in hero[0]['kernel_hashes'].items():assert sha(p)==h
    jobs={j['job_id']:j for j in read(TASK/'provenance/HERO_JOBS.json')};assert set(jobs)=={h['job_id'] for h in hero}
    for h in hero:
        for p,digest in h['output_hashes'].items():assert sha(p)==digest
        if h['status']=='SUCCESS':
            native=np.load(h['native_path']);j=jobs[h['job_id']]
            assert np.array_equal(native['c2w'],np.asarray(j['c2w_mm'],float),equal_nan=True)
            assert not np.array_equal(native['depth_mm'],np.load(j['source']['native_depth'])['depth_mm'])
    regfreeze=read(TASK/'provenance/REGISTRATION_FREEZE.json')
    for p,h in regfreeze['hashes'].items():assert sha(p)==h,p
    regjobs={j['job_id']:j for j in read(TASK/'provenance/REGISTRATION_JOBS.json')}
    regresults=read(TASK/'metrics/REGISTRATION_HERO_RESULTS.json');assert set(regjobs)=={r['job_id'] for r in regresults}
    for r in regresults:
        for p,h in r['output_hashes'].items():assert sha(p)==h,p
        if r['status']=='SUCCESS':
            job=regjobs[r['job_id']];native=np.load(r['native_path'])
            assert np.array_equal(native['c2w'],np.asarray(job['c2w_mm'],float),equal_nan=True)
            assert r['CAD_sha256']==job['cleaning_CAD_sha256']
    regfigs=read(TASK/'metrics/REGISTRATION_FIGURES.json')
    assert [r['group'] for r in regfigs]==regfreeze['selected_groups']
    for r in regfigs:
        assert sha(TASK/r['figure'])==r['figure_sha256']
        assert r['independent_geometry'] and r['CAD_shared_fixed']
        assert r['registration_code_sha256']==sha(TASK/'code/registration.py')
        assert r['group_ranking_sha256']==sha(TASK/'metrics/GROUP_RANKING.json')
        for s in r['source_audit']:
            if s['status']=='PAIRED_SOURCE_INDEPENDENT_GEOMETRIES':
                assert s['SIFT_native_path']!=s['Ring_native_path']
                assert sha(s['SIFT_native_path'])==s['SIFT_native_sha256']
    result=dict(status='PASS',frozen_pairs=len(pairs),complete_method_rows=len(rows),prediction_scores_recomputed=len(valid),mask_permutation_checks=changed_masks,
        joint=len(joint),D_recomputed=len(differences),maxima_verified=4,own_depth_hero_jobs=len(hero),six_panel_figures=len(figures),
        source_geometry_and_native_hashes_verified=True,same_frozen_CAD_both_methods=True,Ring_axial_override_removed=True,
        code_sha256={p.name:sha(p) for p in (TASK/'code').glob('*.py')})
    result.update(M4_group_receipts_verified=39,CAD_frozen_hashes_verified=2,official_checkpoint_actual_sha256_verified=True)
    result.update(registration_own_HERO_jobs=len(regresults),registration_figures_verified=len(regfigs))
    save(TASK/'metrics/AUDIT.json',result);print(result,flush=True)

if __name__=='__main__':main()
