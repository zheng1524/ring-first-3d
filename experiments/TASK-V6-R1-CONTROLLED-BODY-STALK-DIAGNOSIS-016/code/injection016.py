"""Explicit oracle diagnostics AFTER every blind prediction is frozen."""
from context016 import *
from adapter016 import load_control,install_control_guard
from intervention016 import native_finish
import accept015,hypotheses015,hero015,copy,shutil
from regions014 import score

NAMES=['BODY_IP88_PLUS','BODY_IP88_MINUS','STALK_IP88_A','STALK_IP88_B','VIRTUAL_IP12']

def injection(name):
    assert all((T/'controls'/n/'BLIND_FREEZE.json').exists() for n in NAMES),'FREEZE_ALL_BLIND_BEFORE_ORACLE'
    root=T/'controls'/name;target=dict(np.load(root/'private/TARGET.npz'));design=read(root/'private/DESIGN.json')
    install_control_guard();manifest,fit,p1,ev,anchors=load_control(name);original=read(root/'blind/015/FIRST.json');out=root/'oracle';roi=hypotheses015.full_windows(ev)
    cs=copy.deepcopy(original['candidates']);body_control=name.startswith('BODY_')
    if body_control:
        mapping=dict(method='DIAGNOSTIC_KNOWN_TARGET_NOT_BLIND',candidate_material_to_original_face=list(range(len(p1['F']))),new_material_face_ids=[],new_vertex_ids=[]);exposure=dict(status='NOT_APPLICABLE_SAME_TOPOLOGY');control=None;sweep_path=None
    else:
        mapping=design['mapping'];historical=Path(design['historical_candidate_dir']);embedding=read(historical/'EMBEDDING.json');R=np.asarray(design['placement']['R']);control=np.asarray(embedding['generator']['control_mm'])@R.T
        histresult=read(historical.parent/'RESULT.json');exposure=histresult['best']['exposure'];sw=dict(np.load(historical/'SWEEP.npz'));sw['V']=sw['V']@R.T
        out.mkdir(parents=True,exist_ok=True);np.savez_compressed(out/'SWEEP.npz',**sw);sweep_path=str(out/'SWEEP.npz')
    def add(cid,body,arm):
        d=out/cid;d.mkdir(parents=True,exist_ok=True);np.savez_compressed(d/'CANDIDATE.npz',**body);save(d/'MAPPING.json',mapping)
        c=dict(id=cid,arm=arm,candidate_path=str(d/'CANDIDATE.npz'),candidate_sha256=sha(d/'CANDIDATE.npz'),mapping_path=str(d/'MAPPING.json'),sweep_path=sweep_path,status='GENERATED',local=score(ev,body,roi),exposure=exposure,generator_control_mm=control,oracle_GT_injected=True)
        cs.append(c);return c
    truth=add('ORACLE_CORRECT',target,'BODY014' if body_control else 'VISIBLE014');wrong=None
    if body_control:wrong=add('ORACLE_WRONG_SIGN',dict(target,V=2*p1['V']-target['V']),'BODY014')
    # FIT-selected alternative body proposal, generated before oracle access.
    altpath=root/'body_region_ablation/FIRST.json';alternative=None
    if altpath.exists():
        alt=read(altpath);aa=[c for c in alt['candidates'] if c['arm']=='BODY014' and c['status']=='GENERATED'];alternative=min(aa,key=lambda c:c['HERO']['loss_mm']);cs.append(copy.deepcopy(alternative))
    hero=hero015.compare_batch(fit,p1,cs,anchors)
    native=c15.growth.evidence_for(fit,p1,True);baseline=read(root/'blind/015/RESULT.json');ids=[truth['id']]
    if wrong:ids.append(wrong['id'])
    if alternative:ids.append(alternative['id'])
    if baseline['selected']:ids.append(baseline['selected']['id'])
    else:
        b=next((c for c in baseline['shortlisted'] if c['arm']=='BODY014'),None)
        if b:ids.append(b['id'])
    selected=[c for c in cs if c['id'] in set(ids)];save(out/'FIXED_POOL.json',dict(candidates=cs,HERO=hero,native_ids=ids,oracle=True,production=False))
    receipt=read(root/'blind/015/SOURCE.json');item=dict(group=name,configuration='ORACLE_DIAGNOSTIC')
    modes=['OFF','ON'] if body_control else ['OFF']
    for mode in modes:
        dest=out/mode;save(dest/'FIRST.json',dict(original,candidates=cs,HERO=hero));save(dest/'POSE.json',read(root/'blind/015/POSE.json'));save(dest/'SOURCE.json',receipt)
        accept015.folder=lambda i:dest;accept015.save=save;accept015.table=table;accept015.shortlist=lambda first:selected
        accept015.prepare=lambda i,native=True:(item,fit,fit,p1,p1,receipt,native_ev,anchors)
        native_ev=native
        if mode=='ON':
            for p in (out/'OFF/native').glob('*/NATIVE.json'):
                r=read(p)
                if 'NO_FIXED_WINDOW_IMPROVEMENT' not in r['reasons']:
                    targetpath=dest/'native'/p.parent.name/'NATIVE.json';save(targetpath,r)
        native_finish(mode=='ON')(0)
    save(out/'DIAGNOSTIC_FREEZE.json',dict(status='ORACLE_DIAGNOSTIC_ONLY',modes=modes,GT_target_in_pool=True,blind_results_unchanged=True,all_blind_frozen_before_access=True,heldout_read=False,files={str(p.relative_to(out)):sha(p) for p in sorted(out.rglob('*')) if p.is_file()},code_sha256=sha(Path(__file__))))
    print('016_ORACLE_FINISHED',name,flush=True)
