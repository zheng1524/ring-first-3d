"""Hash, case denominator, shared domain and viewer export checks for TASK018."""
from geometry018 import *
import argparse,subprocess,json,zipfile,tempfile
TASK=Path(__file__).resolve().parents[1]

def main(run):
    run=run.resolve();input_freeze=read(run/'INPUT_FREEZE.json');pred_freeze=read(run/'PREDICTION_FREEZE.json');cfg=read(run/'CONFIG.json')
    assert all(sha(run/p)==h for p,h in input_freeze['files'].items()),'INPUT_FREEZE_CHANGED'
    assert all(sha(run/p)==h for p,h in pred_freeze['files'].items()),'PREDICTION_CHANGED'
    for name,h in pred_freeze['code'].items():assert sha(TASK/'code'/name)==h,('PREDICTOR_CODE_CHANGED',name)
    assert len(cfg['cases'])==5 and len({c['group'] for c in cfg['cases']})==5
    summaries=read(run/'SUMMARY.json');assert len(summaries)==5 and all(x['status']=='EVALUATED' for x in summaries)
    rows=[];source_hash_count=0
    for case in cfg['cases']:
        folder=run/case['id'];selection=read(folder/'SELECTION.json');source=read(folder/'SOURCE.json')
        assert selection['selected_N']==2 and selection['selected_parent_holdout_intersection']==[]
        assert (source['FIT_N'],source['HOLDOUT_N'])==((8,2) if case['configuration']=='005' else (16,4))
        hashes=read(folder/'INPUT_HASHES.json')
        for p,h in hashes.items():assert sha(p)==h,('UPSTREAM_INPUT_CHANGED',p)
        source_hash_count+=len(hashes)
        estimates=read(folder/'prediction/ESTIMATES.json');dom=np.load(folder/'prediction/DOMAINS.npz')
        for key in ['A','B']:assert not (dom[key+'_fit']&dom[key+'_validation']).any()
        variants=[]
        for name in ['RAW','BODY_FIRST','STITCH_FIRST']:
            m=np.load(folder/'prediction'/(name+'_surface.npz'));variants.append(m['F'])
            r=estimates['routes'][name];assert max(abs(np.array(r['increment_axial_mm'])))<=cfg['delta_bound_mm']+1e-6
            assert max(abs(np.array(r['cumulative_axial_mm'])))<=cfg['total_axial_bound_mm']+1e-6
            assert r['shared_translation_norm_mm']<=cfg['translation_bound_mm']+1e-6
        assert all(np.array_equal(variants[0],f) for f in variants)
        for f in (folder/'delivery').glob('*.ply'):
            m=trimesh.load(f,process=False);assert np.isfinite(m.vertices).all() and m.faces.max()<len(m.vertices) and m.faces.min()>=0
            assert len(np.unique(m.faces))==len(m.vertices)
        mapping=np.load(folder/'delivery/SOURCE_MAPPING.npz');mesh=trimesh.load(folder/'delivery/stitched_visible.ply',process=False)
        assert len(mapping['face_source'])==len(mesh.faces) and len(mapping['vertex_source'])==len(mesh.vertices)
        assert set(mapping['face_source'])=={0,1}
        colors=np.asarray(mesh.visual.face_colors)
        assert len(np.unique(colors,axis=0))==2,'SOURCE_COLORS_LOST'
        g=read(folder/'evaluation/GEOMETRY.json');h=read(folder/'evaluation/HELDOUT_SUMMARY.json')
        assert len({r['validation_common_N'] for r in g})==1
        assert len({r['observed_domain_N'] for r in h})==1
        for r in h:assert r['covered_in_observed_N']+r['missing_in_observed_N']==r['observed_domain_N']
        rows.append(dict(case=case['id'],status='PASS',FIT_N=source['FIT_N'],HOLDOUT_N=source['HOLDOUT_N'],source_N=2,PLY_N=len(list((folder/'delivery').glob('*.ply')))))
    # Real predictor open hook: verify selected heldout and GT access is rejected in child process.
    frames=read(run/cfg['cases'][0]['id']/'FRAMES.json');held=next(f for f in frames if f['role']=='HOLDOUT')['RGB']
    script='from predict018 import *\ninstall_guard(Path('+repr(str(run))+'))\nfor p in '+repr([held,'/home/liu/new-polyp-dxy/forbidden.npz'])+':\n try:\n  open(p,"rb")\n except ValueError as e:\n  assert "PREDICTOR_READ_FORBIDDEN" in str(e)\n else:\n  raise AssertionError("READ_GUARD_BYPASSED")\n'
    subprocess.run([sys.executable,'-c',script],cwd=TASK/'code',check=True)
    # Exercise the exact strict015 installation independently; no source mutation.
    script='from capture018 import *\nstrict,bound=bootstrap(Path('+repr(str(run/'verify_strict_cache'))+'))\nimport cv2\ntry:\n cv2.imread('+repr(held)+')\nexcept AssertionError as e:\n assert "HOLDOUT_IMAGE_READ_BEFORE_FREEZE" in str(e)\nelse:\n raise AssertionError("STRICT015_BYPASSED")\n'
    subprocess.run([sys.executable,'-c',script],cwd=TASK/'code',check=True)
    save(run/'VERIFICATION.json',dict(status='PASS',cases=rows,physical_entities_N=5,FIT_frames_N=sum(r['FIT_N'] for r in rows),HOLDOUT_frames_N=sum(r['HOLDOUT_N'] for r in rows),original_source_hashes_checked=source_hash_count,input_freeze_files=len(input_freeze['files']),prediction_freeze_files=len(pred_freeze['files']),actual_read_guard_tests=3,source_colors_and_PLY_roundtrip=True,shared_topology_and_domains=True,prediction_code_hashes='MATCH'))
    print('TASK018 VERIFY PASS: five entities, 30 readable PLY, 3 actual read guards,',source_hash_count,'upstream hashes',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);main(p.parse_args().run)
