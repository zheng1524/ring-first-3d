"""Task acceptance audit on actual receipts and frozen assets."""
from context015 import *
from post015 import require_freeze
from collections import Counter

def verify():
    frozen=require_freeze();rows=[];FIT=HOLDOUT=0;errors=[];sourceframes=[]
    for i in range(11):
        out=folder(i);r=read(out/'RESULT.json');src=read(out/'SOURCE.json');first=read(out/'FIRST.json');pose=read(out/'POSE.json');FIT+=src['FIT_N'];HOLDOUT+=src['HOLDOUT_N'];assert pose['status']=='PASS';assert all(f['units']=='mm' for f in pose['frames']);assert len(pose['finite_difference'])>=2
        assert len(r['shortlisted'])<=6
        for c in r['shortlisted']:
            assert not any(x.startswith('NOT_EVALUABLE:') for x in c['reasons']),c['checks'].get('exception')
            if c['status']=='ACCEPTED':
                assert c['checks']['FCL']['status']=='PASS';assert all(k in c['checks'] for k in ('FIT_LOW','FIT_NATIVE','Q_interval','physical'))
        p1=dict(np.load(Path(src['source_folder'])/'P1.npz'));p2=dict(np.load(out/'P2.npz'));assert np.isfinite(p2['V']).all();
        import trimesh
        mesh=trimesh.Trimesh(p2['V'],p2['F_solid'],process=False);assert mesh.is_watertight and mesh.is_winding_consistent and mesh.volume>0;assert len(trimesh.graph.connected_components(mesh.face_adjacency,nodes=np.arange(len(mesh.faces))))==1;
        assert sha(out/'P2.npz')==r['P2_sha256']
        if r['selected'] is None:
            for k in ('V','F','F_solid','inferred_base_faces'):assert np.array_equal(p1[k],p2[k])
        for c in first['candidates']:
            if c['status']=='GENERATED':assert sha(c['candidate_path'])==c['candidate_sha256']
            else:errors.append(c['error'])
        for c in [c for c in first['candidates'] if c['status']=='GENERATED']:
            assert c['HERO']['fixed_pixel_N']==first['HERO']['P1']['fixed_pixel_N']
        ff=[x for x in read(out/'FRAMES.json')['rows'] if x.get('selected014')];assert len(ff)==src['FIT_N'];assert len({x['original_frame_ID'] for x in ff})==len(ff)
        rows.append(dict(index=i,status=r['status'],P1_unchanged=r['selected'] is None,native_N=len(r['shortlisted']),HERO=first['HERO']['status']))
    assert (FIT,HOLDOUT)==(120,30);pairs=list(csv.DictReader((T/'evidence/COMMON_FRAME_COMPARISON.csv').open()));assert len(pairs)==150 and len({(r['index'],r['id']) for r in pairs})==150
    assert Counter(r['role'] for r in pairs)==dict(FIT=120,HOLDOUT=30)
    figs=sorted((T/'figures').glob('*.png'));assert len(figs)==2
    assert all('EMPTY_OR_MALFORMED_BOOLEAN_UNION' in e or 'NON_UNIQUE_EXIT_OR_REENTRY' in e for e in errors),Counter(errors)
    save(T/'evidence/FINAL_VERIFICATION.json',dict(status='PASS',configurations_N=11,physical_groups_N=8,FIT_N=FIT,HOLDOUT_N=HOLDOUT,paired_frames_N=len(pairs),frozen_files_N=len(frozen['files']),frozen_code_N=len(frozen['code']),figures=[str(p.relative_to(T)) for p in figs],expected_invalid_geometry_errors=dict(Counter(errors)),rows=rows,prediction_freeze_sha256=sha(T/'PREDICTION_FREEZE.json'),same_native_HERO_denominators_verified=True))
    print('015_VERIFICATION_PASS',flush=True)
