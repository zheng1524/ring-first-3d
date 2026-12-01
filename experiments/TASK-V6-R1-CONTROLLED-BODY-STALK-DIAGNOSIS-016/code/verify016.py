"""Fresh evidence verification; fail closed on changed frozen scientific artifacts."""
from context016 import *
import subprocess,ast

def verify():
    from evaluate016 import freeze_predictions
    predictions=freeze_predictions();up=read(T15/'PREDICTION_FREEZE.json');checked=0
    for r in up['files']:
        assert sha(r['path'])==r['sha256'],r['path'];checked+=1
    snapshots=[]
    for root in sorted((T/'controls').iterdir()):
        if not (root/'OBSERVATION_FREEZE.json').exists():continue
        for rel,digest in read(root/'OBSERVATION_FREEZE.json')['files'].items():assert sha(root/rel)==digest
        snapshot=read(root/'BLIND_FREEZE.json')['code'];changed=[f for f,h in snapshot.items() if (T/'code'/f).exists() and sha(T/'code'/f)!=h]
        # Historical launch wrapper/post-evaluation additions may differ; actual blind computation modules must not.
        for f in ['context016.py','adapter016.py','controlled016.py','generate016.py']:assert sha(T/'code'/f)==snapshot[f],(root.name,f)
        snapshots.append(dict(case=root.name,historical_code_snapshot_changed_files=changed,blind_compute_modules_unchanged=True))
        for p in root.glob('oracle/DIAGNOSTIC_FREEZE.json'):
            for rel,h in read(p)['files'].items():assert sha(p.parent/rel)==h
    for r in read(T/'evidence/DELIVERY_MANIFEST.json')['files']:assert sha(T/r['delivered'])==r['sha256']
    figs=read(T/'evidence/FIGURE_RECEIPTS.json');assert len(list((T/'figures').glob('*.png')))==2
    for f,h in figs['files'].items():assert sha(T/'figures'/f)==h
    metrics=list(csv.DictReader((T/'evaluation/CONTROL_METRICS.csv').open()));paired_checks=0
    for case in sorted({r['case'] for r in metrics}):
        for role in ['FIT','HOLDOUT']:
            rr={r['variant']:r for r in metrics if r['case']==case and r['role']==role};a,b=rr['P1'],rr['BLIND_P2']
            for key in ['foreground_N','paired_fixed_N','paired_available_N','paired_local_N']:assert a[key]==b[key],(case,role,key)
            assert a['paired_fixed_N']==a['paired_available_N'];paired_checks+=1
    hidden=[r for r in metrics if r['case']=='STALK_IP88_B' and r['variant']=='BLIND_P2']
    assert all(int(r['local_visible_N'])==0 and np.isnan(float(r['local_depth_MAE_mm'])) for r in hidden)
    for p in (T/'code').glob('*.py'):ast.parse(p.read_text())
    tests=sorted(str(p) for p in (T/'code').glob('test_*.py'))
    test=subprocess.run([sys.executable,'-m','pytest','-q',*tests],text=True,capture_output=True)
    save(T/'evidence/TEST_RESULT.json',dict(exit_code=test.returncode,stdout=test.stdout,stderr=test.stderr));assert test.returncode==0,test.stdout+test.stderr
    manifest=read(T/'evidence/FRAME_SOURCE_STATISTICS.json');assert manifest['sums']['FIT_N']==120 and manifest['sums']['HOLDOUT_N']==30
    save(T/'evidence/FINAL_VERIFICATION.json',dict(status='PASS',upstream015_frozen_files_checked_N=checked,task016_blind_and_proposal_files_checked_N=len(predictions),observation_freezes_unchanged=True,oracle_freezes_unchanged=True,delivery_hashes_match=True,new_figures_N=2,paired_denominator_checks_N=paired_checks,hidden_stalk_zero_denominator_NaN_preserved=True,tests=test.stdout.strip(),source_counts=manifest['sums'],historical_snapshots=snapshots,code={p.name:sha(p) for p in sorted((T/'code').glob('*.py'))},scope='Scientific artifacts and focused unit tests. No claim of successful real-world deployment or anatomical GT recovery.'))
    print('016_VERIFICATION_PASS',checked,'upstream frozen files;',len(predictions),'prediction artifacts;',test.stdout.strip(),flush=True)

if __name__=='__main__':verify()
