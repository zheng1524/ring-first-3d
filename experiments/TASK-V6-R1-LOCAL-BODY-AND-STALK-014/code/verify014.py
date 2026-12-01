"""Full delivery audit; no candidate optimization or metric changes."""
from context014 import *
import subprocess

def repair_ledger():
    mutable()
    from regions014 import prepare
    rows=[]
    for i in range(11):
        old=read(folder(i)/'FRAMES.json');used={(r['video'],r['raw_frame']) for r in old['rows'] if r.get('selected014')}
        source_tuple,receipt=source(i)
        prepare(i)
        new=read(folder(i)/'FRAMES.json');now={(r['video'],r['raw_frame']) for r in new['rows'] if r.get('selected014')}
        orig=read(oldfolder(i)/'FRAMES.json')
        assert used==now and len(new['rows'])==len(orig['rows'])
        assert {r['original_frame_ID'] for r in new['rows']}=={r['original_frame_ID'] for r in orig['rows']}
        rows.append(dict(index=i,before_ledger_N=len(old['rows']),after_ledger_N=len(new['rows']),actual_FIT_unchanged=True))
    save(T/'evidence/LEDGER_REPAIR_AUDIT.json',dict(status='PASS',rows=rows,geometry_changed=False,optimization_rerun=False))

def verify():
    from post014 import require_freeze
    frozen=require_freeze();rows=[];frames=[];totalfit=0;totalheld=0
    for i in range(11):
        out=folder(i);src=read(out/'SOURCE.json');r=read(out/'RESULT.json');first=read(out/'FIRST.json');ledger=read(out/'FRAMES.json')['rows']
        p1=dict(np.load(Path(src['source_folder'])/'P1.npz'));p2=dict(np.load(out/'P2.npz'))
        assert sha(Path(src['source_folder'])/'P1.npz')==src['P1_sha256']
        old=read(oldfolder(i)/'SOURCE.json');assert src['P1_sha256']==old['P1_sha256']
        assert len({f['original_frame_ID'] for f in ledger})==len(ledger)
        assert {f['original_frame_ID'] for f in ledger}=={f['original_frame_ID'] for f in read(oldfolder(i)/'FRAMES.json')['rows']}
        fit=[f for f in ledger if f.get('selected014')];assert len(fit)==src['FIT_N'] and all(f['original_role']=='FIT' for f in fit)
        assert not any(f.get('selected014') and f['original_role']=='HOLDOUT' for f in ledger)
        totalfit+=len(fit);totalheld+=src['HOLDOUT_N'];frames.extend(ledger)
        for f in fit:
            for key in ('RGB','Mask','camera','curves'):
                path=f[key] if key in ('RGB','Mask') else f[key+'_path'];assert sha(path)==f[key+'_sha256']
        assert np.isfinite(p2['V']).all()
        for key in ('F','F_solid'):assert p2[key].min()>=0 and p2[key].max()<len(p2['V'])
        unchanged=all(np.array_equal(p1[k],p2[k]) for k in ('V','F','F_solid','inferred_base_faces'))
        if r['selected'] is None:assert unchanged
        else:assert r['selected']['status']=='ACCEPTED' and r['selected']['checks']['FCL']['status']=='PASS'
        for j in range(2):
            short=[x for x in r['shortlisted'] if x['region']==j];assert len(short)<=3
            assert len({x['candidate_path'] for x in short})==len(short)
            before=[[x['id'],x['before_px']] for x in short[0]['local']['rows']] if short else []
            for x in short:
                other=[[v['id'],v['before_px']] for v in x['local']['rows']]
                assert json.dumps(before,allow_nan=True)==json.dumps(other,allow_nan=True)
                assert not any(s.startswith('NOT_EVALUABLE:') for s in x['reasons']),x['reasons']
        for x in first['candidates']:
            if x['status']=='CANDIDATE_ERROR':assert 'EMPTY_OR_MALFORMED_BOOLEAN_UNION' in x.get('error',''),x
        rows.append(dict(index=i,status=r['status'],P1_unchanged=unchanged,selected_native_FCL_pass=bool(r['selected']),native_N=len(r['shortlisted'])))
    assert totalfit==120 and totalheld==30 and len(rows)==11
    paired=list(csv.DictReader((T/'evidence/COMMON_FRAME_COMPARISON.csv').open()))
    assert len(paired)==150 and len({(r['index'],r['id']) for r in paired})==150
    assert sum(r['role']=='FIT' for r in paired)==120 and sum(r['role']=='HOLDOUT' for r in paired)==30
    gt=list(csv.DictReader((T/'evidence/GT_COMPARISON.csv').open()));assert len(gt)==11 and len({r['group'] for r in gt})==8
    figs=read(T/'evidence/FIGURE_RECEIPTS.json');assert 1<=len(figs)<=2
    for f in figs:assert (T/f['path']).exists()
    result=dict(status='PASS',configurations_N=11,physical_groups_N=8,FIT_N=120,HOLDOUT_N=30,paired_original_frames_N=150,ledger_rows_N=len(frames),
        frozen_files_N=len(frozen['files']),frozen_code_and_import_hashes_verified=True,figure_N=len(figs),unexpected_candidate_engineering_errors=False,rejected_invalid_boolean_N=sum(c['status']=='CANDIDATE_ERROR' for i in range(11) for c in read(folder(i)/'FIRST.json')['candidates']),rows=rows,
        prediction_freeze_sha256=sha(T/'PREDICTION_FREEZE.json'))
    save(T/'evidence/FINAL_VERIFICATION.json',result);print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='ledger':repair_ledger()
    else:verify()
