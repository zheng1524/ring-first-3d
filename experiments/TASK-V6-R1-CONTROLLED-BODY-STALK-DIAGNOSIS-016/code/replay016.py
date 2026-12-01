"""Actual existing comparison/native gates; frozen upstream code remains unmodified."""
from context016 import *
import copy
import hero015,accept015,hypotheses015
from regions014 import score

def replay(i):
    start=time.monotonic();item,data,fit,p0,p1,receipt,ev,anchors=real(i)
    first=read(old(i)/'FIRST.json');baseline=copy.deepcopy(first['candidates'])
    out=T/'real/replay'/str(i);out.mkdir(parents=True,exist_ok=True)
    # Recompute the complete archived coarse pool on the exact strict-FIT inputs.
    hero=hero015.compare_batch(fit,p1,baseline,anchors)
    prior={c['id']:c for c in first['candidates']}
    errors=[]
    for c in baseline:
        if c['status']!='GENERATED':continue
        a,b=c['HERO']['loss_mm'],prior[c['id']]['HERO']['loss_mm']
        if a is not None and b is not None and np.isfinite(a) and np.isfinite(b):errors.append(abs(a-b))
    assert max(errors or [0])<1e-8
    save(out/'BASELINE_COMPARISON.json',dict(candidates=baseline,HERO=hero,max_loss_replay_error_mm=max(errors or [0]),P1_sha256=receipt['P1_sha256'],strict_FIT=True))
    candidates=copy.deepcopy(baseline);added=None
    if i==6:
        hist=c15.previous.T13/'runs'/item['group']/item['configuration'];r=read(hist/'RESULT.json');b=r['best'];path=Path(b['candidate_path'])
        assert r['source_P1_sha256']==receipt['P1_sha256']
        assert sha(path)==r['P2_sha256']
        emb=read(path.parent/'EMBEDDING.json');body=dict(np.load(path))
        added=dict(id='HISTORICAL013_ACCEPTED',arm='VISIBLE014',candidate_path=str(path),candidate_sha256=sha(path),mapping_path=str(path.parent/'MAPPING.json'),sweep_path=str(path.parent/'SWEEP.npz'),status='GENERATED',local=score(ev,body,hypotheses015.full_windows(ev)),exposure=b['exposure'],generator_control_mm=emb['generator']['control_mm'],historical_candidate_insertion=True,oracle_GT_injection=False)
        candidates.append(added)
        hero=hero015.compare_batch(fit,p1,candidates,anchors)
    save(out/'POOL_COMPARISON.json',dict(candidates=candidates,HERO=hero,added=added['id'] if added else None,intervention='archived historical mesh insertion only' if added else 'unchanged 015 candidates',GT_read=False,HOLDOUT_read=False))
    native= c15.growth.evidence_for(fit,p1,True)
    # Diagnostic native contenders retain the formal body and actual selected stalk.
    original_shortlist=accept015.shortlist(first)
    chosen=[c for c in candidates if c['id'] in {x['id'] for x in original_shortlist}]
    if added:chosen.append(added)
    dest=out/'native_diagnosis';dest.mkdir(exist_ok=True)
    save(dest/'FIRST.json',dict(first,candidates=candidates,HERO=hero))
    save(dest/'POSE.json',read(old(i)/'POSE.json'))
    save(dest/'SOURCE.json',receipt)
    accept015.folder=lambda k:dest if k==i else old(k)
    accept015.prepare=lambda k,native=True:(item,data,fit,p0,p1,receipt,globals_native,anchors)
    globals_native=native
    accept015.shortlist=lambda f:chosen
    accept015.finish(i)
    result=read(dest/'RESULT.json')
    save(out/'REPLAY_SUMMARY.json',dict(index=i,actual_native_contenders_N=len(chosen),historical_insertion=added is not None,diagnostic_pool_budget_note='Original015 shortlist plus one archived historical challenger; not a new blind search budget or production result.' if added else 'Exact original015 shortlist',native=[dict(id=c['id'],status=c['status'],reasons=c['reasons'],local_before_px=c['local']['before_px'],local_after_px=c['local']['after_px']) for c in result['shortlisted']],selected=result['selected']['id'] if result['selected'] else None,elapsed_seconds=time.monotonic()-start,GT_read=False,HOLDOUT_read=False))
    print('016_REPLAY_FINISHED',i,flush=True)
