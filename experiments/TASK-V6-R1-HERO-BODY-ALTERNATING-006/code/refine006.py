"""Explicit post-seed retry: pin original Body; optimize only added vertices.

This independent experiment never overwrites the parent P2/RESULT/COMPLETE.
It diagnoses rejected joint proposals whose old Body motion worsened Ring CAD
probes. It keeps all 005/006 gates and the exact original missing-data envelope.
No GT is read. The parent prediction and this script are independently hashed.
"""
from bootstrap006 import *
from run006 import Domain006,fullgeom,state
from alignment006 import aligned_data
from guard006 import gate_topology
import objective005 as obj
import run005 as old
import argparse,time

ALPHAS=(1.,.5,.25,.125,.0625)


def _inputs(out):
    """Verify signed parent before constructing new optimizer state."""
    receipt=read(out/'COMPLETE.json')
    for entry in receipt['files']:asset(entry['path'],entry['sha256'])
    result=read(out/'RESULT.json');growth=read(out/'GROWTH.json')
    if not growth.get('accepted') or not growth.get('seed_only'):
        return None
    attempt=next(a for a in growth['attempts']if a.get('accepted'))
    mapping_path=out/('GROWTH_MAPPING_'+str(attempt['index'])+'.json')
    paths=[out/n for n in ['P0.npz','P2.npz','A1_FIELDS.npz','GROWTH.json','RESULT.json','COMPLETE.json']]+[mapping_path]
    identities=[asset(p)for p in paths]
    p0=dict(np.load(out/'P0.npz'));p2=dict(np.load(out/'P2.npz'))
    mapping=read(mapping_path);N=int(mapping['original_vertex_N'])
    if N!=len(p0['V']) or len(p2['V'])<=N:raise ValueError('NO_ADDED_VERTEX_PREFIX')
    if not np.array_equal(np.asarray(mapping['original_material_faces']),p0['F']):raise ValueError('ORIGINAL_FACE_MAPPING_DRIFT')
    if not np.array_equal(np.asarray(mapping['candidate_material_faces']),p2['F']):raise ValueError('CANDIDATE_FACE_MAPPING_DRIFT')
    d=load(result['input']);f=dict(np.load(out/'A1_FIELDS.npz'))
    if set(f)!={'delta_'+str(i)for i in range(len(d['sources']))}:raise ValueError('A1_FIELD_SOURCE_MISMATCH')
    fields=[f['delta_'+str(i)]for i in range(len(d['sources']))]
    if any(x.shape!=s['D'].shape for x,s in zip(fields,d['sources'])):raise ValueError('A1_FIELD_SAMPLE_MISMATCH')
    return dict(data=d,p0=p0,p2=p2,b=np.asarray(p2['b']),mapping=mapping,N=N,fields=fields,identities=identities,result=result)


def refine(out):
    ensure_unfrozen();out=Path(out).resolve();start=time.monotonic()
    if (out/'REFINE.json').exists():raise FileExistsError('REFINE_ALREADY_RECORDED: use another task for a new retry')
    a=_inputs(out)
    if a is None:return dict(status='SKIP_NOT_ACCEPTED_SEED_ONLY',path=str(out))
    script=asset(__file__);dependency_key=key006();N=a['N'];b=a['b'];V=np.asarray(a['p2']['V']).copy()
    original=dict(a['data'],body=a['p0']);seed=dict(a['data'],body=a['p2'])
    raw0=Domain006(original);raw=Domain006(seed,reference=raw0);aligned=Domain006(aligned_data(seed,a['fields']),reference=raw0)
    aligned.pin[:N]=True
    reference=np.concatenate([a['p0']['V'],V[N:]])
    initialg=fullgeom(original,a['p0']['V'],a['p0']['V']);currentg=fullgeom(seed,V,reference)
    before=aligned.evaluate(V,b);rawbefore=raw.evaluate(V,b)
    beforeimages=old.image_ring(V,aligned.F,aligned.frames,seed['video_cads'])
    oldnodes=obj.CFG['nodes'];oldsteps=obj.CFG['Adam_steps_per_block']
    obj.CFG['nodes']=64;obj.CFG['Adam_steps_per_block']=12
    try:proposal,parameters,steps,corr=aligned.optimize(V,b)
    finally:obj.CFG['nodes']=oldnodes;obj.CFG['Adam_steps_per_block']=oldsteps
    if not np.array_equal(proposal[:N],V[:N]):raise AssertionError('PINNED_ORIGINAL_PREFIX_MOVED')
    np.savez_compressed(out/'REFINE_GRAPH.npz',**parameters)
    np.savez_compressed(out/'REFINE_CORRESPONDENCES.npz',**{f'{i}_{k}':v for i,row in enumerate(corr)for k,v in row.items()})
    save(out/'REFINE_STEPS.json',steps)
    info=dict(status='NO_ACCEPTED_ADDED_VERTEX_REFINEMENT',purpose='Diagnose joint optimizer freedom after seed-only acceptance; original Body prefix exactly pinned',
        parent_P2=asset(out/'P2.npz'),parents=a['identities'],script=script,dependency_code_key=dependency_key,GT_read=False,
        uses_HOLDOUT_for_selection=False,optimizer='torch.optim.Adam via frozen005 Domain.optimize',nodes=64,steps=len(steps),alphas=ALPHAS,
        original_vertex_N=N,added_vertex_N=len(V)-N,aligned_before=before['summary'],raw_before=rawbefore['summary'],trials=[],accepted=False,anatomical_stalk_restored=False)
    accepted=None
    for k,alpha in enumerate(ALPHAS):
        q=V+alpha*(proposal-V);path=out/f'REFINE_CANDIDATE_{k}.npz';state(out,f'REFINE_CANDIDATE_{k}',seed,q,b)
        g=fullgeom(seed,q,reference);ev=aligned.evaluate(q,b);rev=raw.evaluate(q,b)
        _,why=aligned.gate(ev,before);_,geometry_why=old.gate_all(g,currentg,initialg);why+=geometry_why
        for case in g['per_video']:
            why += [case+':'+r for r in gate_topology(g['per_video'][case],currentg['per_video'][case],initialg['per_video'][case],a['mapping'])]
        if rev['summary']['objective']>rawbefore['summary']['objective']+1e-9:why.append('RAW_COMPLETE_OBJECTIVE')
        if not np.array_equal(q[:N],V[:N]):why.append('PINNED_ORIGINAL_PREFIX_MOVED')
        if np.linalg.norm(q[:N]-a['p0']['V'],axis=1).max()>.3:why.append('ORIGINAL_VERTEX_BOUND')
        movement=np.linalg.norm(q[N:]-V[N:],axis=1)
        if movement.max()>.3:why.append('NEW_VERTEX_OPTIMIZER_BOUND')
        if movement.max()<1e-7:why.append('NO_NEW_VERTEX_MOVEMENT')
        afterimages=old.image_ring(q,aligned.F,aligned.frames,seed['video_cads'])
        image_changes={}
        for case in seed['video_cads']:
            oldn=sum(x['front_conflict_N']for x in beforeimages if x['role']=='FIT'and x['case']==case)
            newn=sum(x['front_conflict_N']for x in afterimages if x['role']=='FIT'and x['case']==case)
            image_changes[case]=dict(before_N=oldn,after_N=newn)
            if newn>oldn:why.append(case+':RING_IMAGE_OCCLUSION')
        passed=not why
        info['trials'].append(dict(index=k,alpha=alpha,accepted=passed,selected=passed and accepted is None,reasons=sorted(set(why)),candidate=asset(path),
            aligned=ev['summary'],raw=rev['summary'],geometry=old.compact_all(g),Ring_images=image_changes,
            old_body_max_movement_mm=float(np.linalg.norm(q[:N]-V[:N],axis=1).max()),new_vertex_max_movement_mm=float(movement.max()),new_vertex_mean_movement_mm=float(movement.mean())))
        if passed and accepted is None:accepted=(k,q.copy(),ev,rev,g)
        print('REFINE_TRIAL',out.parent.name,out.name,k,passed,sorted(set(why)),flush=True)
    if accepted is not None:
        k,q,ev,rev,g=accepted;state(out,'REFINE_ACCEPTED',seed,q,b)
        save(out/'REFINE_EVALUATION.json',dict(aligned=ev,raw=rev));save(out/'REFINE_GEOMETRY.json',old.compact_all(g))
        info.update(status='ACCEPTED_ADDED_VERTEX_REFINEMENT',accepted=True,selected_trial=k,accepted_file=asset(out/'REFINE_ACCEPTED.npz'),
            interpretation='New stalk-candidate vertices optimized; original Body remains exactly fixed during this retry. Anatomical restoration unverified.')
    assert sha(__file__)==script['sha256'],'REFINE_SCRIPT_CHANGED_DURING_RUN'
    assert dependency_key==key006(),'PREDICTION_DEPENDENCIES_CHANGED_DURING_REFINEMENT'
    for entry in a['identities']:asset(entry['path'],entry['sha256'])
    info['seconds']=time.monotonic()-start
    save(out/'REFINE.json',info)
    return info


def main():
    p=argparse.ArgumentParser();p.add_argument('--group',default='GP_Ip_10.3');p.add_argument('--configuration');args=p.parse_args()
    ensure_unfrozen()
    for out in sorted((T6/'runs/results').glob('*/*')):
        if not out.is_dir() or not(out/'RESULT.json').exists() or args.group not in out.parent.name:continue
        if args.configuration and args.configuration!=out.name:continue
        info=refine(out);print('REFINE_RESULT',out.parent.name,out.name,info['status'],flush=True)

if __name__=='__main__':main()
