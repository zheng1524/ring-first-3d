"""Run actual 014 body/015 stalk generators and native gates on isolated observations."""
from context016 import *
from adapter016 import load_control,install_control_guard
import regions014,candidates014,hypotheses015,accept015

def controlled(name):
    guard=install_control_guard();manifest,fit,p1,ev,anchors=load_control(name)
    root=T/'controls'/name;seed=root/'blind/seed014';out=root/'blind/015';seed.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    assert not (root/'BLIND_FREEZE.json').exists(),'BLIND_ALREADY_FROZEN'
    regions,audit,corr,frames=regions014.locate(fit,p1,ev,anchors)
    save(seed/'REGIONS.json',dict(regions=regions,audit=audit));table(seed/'CORRESPONDENCES.csv',corr);table(seed/'FRAMES.csv',frames)
    candidates014.folder=lambda i:seed;candidates014.save=save;c15.growth.save=save
    candidates,hero=candidates014.first_candidates(0,fit,p1,regions,ev,anchors)
    save(seed/'FIRST.json',dict(candidates=candidates,HERO=hero))
    bodies=[c for c in candidates if c['status']=='GENERATED' and c['arm']=='BODY'];bodybest=candidates014.best(bodies)
    save(seed/'RESULT.json',dict(selected=bodybest,note='Controlled014 coarse body baseline; native acceptance follows; not a frozen014 real result'))
    receipt=dict(P1_sha256=sha(root/'public/P1.npz'),source_folder=str(root/'public'),screen_decision='PASS',FIT_N=len(fit['frames']),HOLDOUT_N=sum(f['role']=='HOLDOUT' for f in manifest['frames']),coordinate_frame='DECLARED_CONTROL_MM')
    item=dict(group=name,configuration='CONTROL');prepared=(item,fit,fit,p1,p1,receipt,ev,anchors)
    pose=dict(status='PASS',upstream_conflict=False,interpretation='Conditional known camera/initial mesh, millimeters; adapter ray audit passed')
    save(out/'POSE.json',pose);save(out/'SOURCE.json',receipt)
    hypotheses015.folder=lambda i:out;hypotheses015.oldfolder=lambda i:seed;hypotheses015.prepare=lambda i:prepared;hypotheses015.save=save
    hypotheses015.first(0)
    native=c15.growth.evidence_for(fit,p1,True)
    accept015.folder=lambda i:out;accept015.oldfolder=lambda i:seed;accept015.save=save;accept015.table=table
    accept015.prepare=lambda i,native=True:(item,fit,fit,p1,p1,receipt,native_ev,anchors)
    native_ev=native
    accept015.finish(0)
    first=read(out/'FIRST.json');result=read(out/'RESULT.json')
    body_native=[r for r in result['shortlisted'] if r['arm']=='BODY014']
    save(root/'blind/STAGE_TRACE.json',dict(name=name,regions_N=len(regions),body_candidates_N=len(bodies),expanded_attempt_N=first['proposal_count'],HERO_status=first['HERO']['status'],body_only_native=body_native,competition_selected=result['selected']['id'] if result['selected'] else 'P1',native_rejections=[dict(id=r['id'],status=r['status'],reasons=r['reasons']) for r in result['shortlisted']],guard=guard,GT_read=False,HOLDOUT_read=False))
    save(root/'BLIND_FREEZE.json',dict(status='BLIND_PREDICTION_FROZEN_BEFORE_DIAGNOSTIC_GT',files={str(p.relative_to(root)):sha(p) for p in sorted((root/'blind').rglob('*')) if p.is_file()},code={p.name:sha(p) for p in sorted((T/'code').glob('*.py'))},GT_read=False,HOLDOUT_read=False))
    print('016_CONTROL_BLIND_FROZEN',name,result['status'],flush=True)
