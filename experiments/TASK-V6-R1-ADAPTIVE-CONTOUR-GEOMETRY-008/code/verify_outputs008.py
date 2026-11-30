"""Independent, report-only audit of saved008 predictions. Never imports GT code.

Default exits: 0 complete/pass, 1 invariant violation, 2 incomplete.
--allow-pending permits exit0 for an explicitly INCOMPLETE progress report.
"""
from pathlib import Path
import argparse, datetime, hashlib, json
import numpy as np

T = Path(__file__).resolve().parents[1]

def read(path):
    return json.loads(Path(path).read_text())

def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1048576), b''):
            h.update(block)
    return h.hexdigest()

def exact(a, b, keys):
    return [k for k in keys if k not in a or k not in b or
            np.asarray(a[k]).dtype != np.asarray(b[k]).dtype or
            np.asarray(a[k]).shape != np.asarray(b[k]).shape or
            not np.array_equal(a[k], b[k])]

def mesh_metrics(body):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    V = np.asarray(body['V']); F = np.asarray(body['F_solid'])
    if V.ndim != 2 or V.shape[1] != 3 or not np.isfinite(V).all():
        raise ValueError('NONFINITE_OR_INVALID_VERTICES')
    for key in ['F', 'F_solid']:
        faces = np.asarray(body[key])
        if faces.ndim != 2 or faces.shape[1] != 3 or not len(faces) or faces.dtype.kind not in 'iu' or faces.min() < 0 or faces.max() >= len(V):
            raise ValueError('INVALID_FACE_DOMAIN:' + key)
    edges = np.sort(np.stack([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],axis=1).reshape(-1,2),axis=1)
    _, inv, count = np.unique(edges,axis=0,return_inverse=True,return_counts=True)
    owners = np.repeat(np.arange(len(F)),3); order = np.argsort(inv); groups = np.split(order,np.cumsum(count)[:-1])
    pairs = [(owners[g[0]],owners[x]) for g in groups for x in g[1:]]
    ij = np.asarray(pairs,int).reshape(-1,2)
    graph = coo_matrix((np.ones(len(ij)), (ij[:,0],ij[:,1])),shape=(len(F),len(F)))
    tri = V[F]; area2 = np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
    return dict(vertices_N=len(V),solid_faces_N=len(F),material_faces_N=len(body['F']),
                components_N=int(connected_components(graph,directed=False,return_labels=False)),
                nonmanifold_edges_N=int((count>2).sum()),boundary_edges_N=int((count==1).sum()),
                degenerate_faces_N=int((area2<2e-10).sum()),finite=True)

def evaluation_errors(new, old, initial, cfg):
    errors=[]; frames=new.get('frames',[]); base=initial.get('frames',[])
    domain=lambda rr: [(r['id'],r['role'],r.get('weight')) for r in rr]
    if domain(frames)!=domain(base): errors.append('FRAME_DOMAIN_CHANGED')
    fits=[r for r in base if r['role']=='FIT']; ids=[r['id'] for r in fits]
    per=new.get('per_view',new.get('parts',{}).get('per_view',[]))
    if [r['id'] for r in per]!=ids or [r.get('weight') for r in per]!=[r['weight'] for r in fits]:
        errors.append('PER_VIEW_FIT_DOMAIN_CHANGED')
    fw=np.asarray([r.get('weight',np.nan) for r in frames if r['role']=='FIT'],float)
    if not len(fw) or not np.isfinite(fw).all() or np.any(fw<=0) or not np.isclose(fw.sum(),1.,atol=1e-12,rtol=0): errors.append('ACTUAL_FIT_WEIGHTS_INVALID')
    if any(r.get('weight')!=0 for r in frames if r['role']!='FIT'): errors.append('HOLDOUT_WEIGHT_NONZERO')
    summary=new.get('summary',{})
    if summary.get('FIT_N')!=len(fits) or not np.isclose(summary.get('FIT_weight_sum',np.nan),1.,atol=1e-12,rtol=0):
        errors.append('FIT_DENOMINATOR_CHANGED')
    obj=new.get('objective'); prev=old.get('objective')
    if obj is None or not np.isfinite(obj): errors.append('NONFINITE_OBJECTIVE')
    elif prev is None or not np.isfinite(prev) or obj>prev+cfg['objective_tolerance']+1e-10:
        errors.append('FIT_OBJECTIVE_WORSENED')
    lookup={r['id']:r for r in base}
    for n in frames:
        if n['role']!='FIT' or n['id'] not in lookup: continue
        p=lookup[n['id']]
        if any(x is None or not np.isfinite(x) for x in [p['IoU'],n['IoU'],p['Boundary_MAE_px'],n['Boundary_MAE_px']]):
            errors.append(n['id']+':NONFINITE_RECORDED_FLOOR'); continue
        di=p['IoU']-n['IoU']; db=n['Boundary_MAE_px']-p['Boundary_MAE_px']
        if di>cfg['worst_iou_drop']+1e-12 or db>cfg['worst_boundary_increase_px']+1e-12: errors.append(n['id']+':WORST_P0_FLOOR')
        if p['IoU']>=cfg['reliable_iou'] and (di>cfg['reliable_iou_drop']+1e-12 or db>cfg['reliable_boundary_increase_px']+1e-12):
            errors.append(n['id']+':RELIABLE_P0_FLOOR')
    return errors

def verify_search(folder, start, final, cfg, initial_eval=None, seed_eval=None):
    errors=[]; histories=read(folder/'history.json'); trials=read(folder/'candidates.json'); previous=np.asarray(start['V']); previous_stage=None; chart_roundoff=[]; previous_native=seed_eval
    for h in histories:
        i=h['iteration']; artifact=dict(np.load(folder/f'accepted_{i:04d}.npz')); saved=artifact['V']
        if not h['accepted']:
            if not h.get('rollback_exact',False): errors.append(f'{i}:ROLLBACK_NOT_EXACT')
            if np.any(artifact['delta']!=0) or h.get('actual_step_mm')!=0: errors.append(f'{i}:REJECTED_PROPOSAL_DELTA_NONZERO')
            if not np.array_equal(saved,previous):
                drift=float(np.abs(saved-previous).max()); ulp_limit=64*np.finfo(np.float64).eps*max(1.,float(np.abs(previous).max()))
                if h['stage']==previous_stage or drift>ulp_limit: errors.append(f'{i}:REJECTED_GEOMETRY_CHANGED')
                else: chart_roundoff.append(dict(iteration=i,max_coordinate_difference_mm=drift,numerical_limit_mm=ulp_limit,reason='Stage chart identity floating-point reparameterization; saved rejected step delta exactly zero'))
        else:
            accepted=[x for x in trials if x['iteration']==i and x['accepted']]
            if len(accepted)!=1: errors.append(f'{i}:ACCEPTED_TRIAL_CARDINALITY')
            for a in accepted:
                if a['reasons']: errors.append(f'{i}:ACCEPTED_WITH_REASONS')
                if a['objective_candidate']>a['objective_before']+cfg['search008']['loss_tolerance']+1e-10: errors.append(f'{i}:ACCEPTED_OBJECTIVE_WORSENING')
                candidate=np.load(folder/a['mesh'])['V']
                if not np.array_equal(candidate,saved): errors.append(f'{i}:ACCEPTED_MESH_MISMATCH')
                check=a.get('checks',{})
                if not isinstance(check.get('native'),dict) or not isinstance(check.get('independent014'),dict) or check['independent014'].get('reasons'):
                    errors.append(f'{i}:MANDATORY_ACCEPTANCE_RECEIPT_MISSING')
                elif initial_eval is not None:
                    native=check['native']; errors.extend(f'{i}:NATIVE:'+e for e in evaluation_errors(native,previous_native or native,initial_eval,cfg['objective008'])); previous_native=native
        move=float(np.linalg.norm(saved-previous,axis=1).max())
        if move>h.get('trust_before_mm',cfg['search008']['trust_mm'])+1e-9: errors.append(f'{i}:TRUST_EXCEEDED')
        previous=saved; previous_stage=h['stage']
    endpoint=dict(np.load(folder/'FINAL.npz'))
    if exact(endpoint,final,['V','F','F_solid']): errors.append('SEARCH_ENDPOINT_MISMATCH')
    return dict(path=str(folder),steps_N=len(histories),accepted_N=sum(h['accepted']for h in histories),stage_chart_roundoff=chart_roundoff,errors=errors)

def verify_case(folder,item,data,key,cfg):
    errors=[]; limitations=[]; result=read(folder/'RESULT.json'); complete=read(folder/'COMPLETE.json')
    if result.get('code_key')!=key or complete.get('key')!=key: errors.append('CODE_KEY_MISMATCH')
    if Path(complete['final']['path']).resolve()!=(folder/'P2.npz').resolve() or sha(folder/'P2.npz')!=complete['final']['sha256']: errors.append('COMPLETE_FINAL_HASH_MISMATCH')
    if result.get('GT_read') is not False or result.get('HERO_moved') is not False or result.get('b003_changed') is not False: errors.append('DECLARED_FROZEN_INPUT_VIOLATION')
    states={s:dict(np.load(folder/(s+'.npz'))) for s in ['P0','P1','P2']}
    reference=dict(data['body'],b=data['bias'])
    errors.extend('P0_SOURCE_IDENTITY:'+x for x in exact(reference,states['P0'],['V','F','F_solid','b','inferred_base_faces']))
    inp=read(folder/'INPUTS.json'); expected=[{k:f[k] for k in ['case','id','index','role','C','K','RGB','Mask']} for f in data['frames']]
    if not np.array_equal(inp.get('b003_immutable'),data['bias']): errors.append('INPUT_BIAS_CHANGED')
    source_ids=[s['meta']['source_id'] for s in data['sources']]
    if [s['source_id'] for s in inp['sources']]!=source_ids: errors.append('INPUT_SOURCE_IDENTITY_CHANGED')
    if result['group']!=item['group'] or result['configuration']!=folder.name: errors.append('RESULT_IDENTITY_MISMATCH')
    for a,b in zip(inp['frames'],expected):
        for k in ['case','id','index','role','C','K','RGB','Mask']:
            if not np.array_equal(a[k],b[k]): errors.append('INPUT_FRAME_CHANGED:'+str(k))
    if len(inp['frames'])!=len(expected): errors.append('INPUT_FRAME_COUNT_CHANGED')
    geometry={}; n=len(reference['V']); cap=np.asarray(reference['inferred_base_faces'],bool); capfaces=reference['F_solid'][cap]; capids=np.unique(capfaces)
    for name,body in states.items():
        errors.extend(name+':BIAS_CHANGED:'+x for x in exact(reference,body,['b']))
        m=mesh_metrics(body); geometry[name]=m
        if len(body['V'])<n: errors.append(name+':OLD_ID_PREFIX_MISSING'); continue
        m['old_id_max_displacement_mm']=float(np.linalg.norm(body['V'][:n]-reference['V'],axis=1).max())
        m['old_id_semantics']='Same-topology prefix or topology adapter canonical old-ID prefix, never nearest-neighbor matches'
        if m['old_id_max_displacement_mm']>cfg['008']['total_trust_mm']+1e-9: errors.append(name+':OLD_ID_TRUST_EXCEEDED')
        if m['degenerate_faces_N']: errors.append(name+':DEGENERATE_FACE')
        if name!='P0':
            for metric in ['components_N','nonmanifold_edges_N','boundary_edges_N']:
                if m[metric]>geometry['P0'][metric]: errors.append(name+':WORSENED_'+metric)
        if np.array_equal(body['F_solid'],reference['F_solid']):
            errors.extend(name+':CAP_SEMANTICS_CHANGED:'+x for x in exact(reference,body,['inferred_base_faces']))
            if not np.array_equal(body['V'][capids],reference['V'][capids]): errors.append(name+':PINNED_CAP_MOVED')
            m['cap_identity_status']='EXACT_FACE_IDENTITY_VERIFIED'
        else:
            m['cap_identity_status']='REMESH_REQUIRES_EXPLICIT_MAPPING'; limitations.append(name+': remeshed cap identity is not inferred geometrically')
        if data['base'].get('apply'):
            plane=np.asarray(data['base']['plane'],float);plane/=np.linalg.norm(plane[:3]); h=body['V'][np.unique(body['F_solid'])]@plane[:3]+plane[3]
            m['base_min_height_mm']=float(h.min())
            if h.min() < -1e-5: errors.append(name+':BASE_HALFSPACE')
    ev=read(folder/'EVALUATION.json')
    for native in ['', '_NATIVE']:
        for name,old in [('P0','P0'),('P1','P0'),('P2','P1')]:
            errors.extend(name+native+':'+e for e in evaluation_errors(ev[name+native],ev[old+native],ev['P0'+native],cfg['objective008']))
            if result['mode']!='NO_ANCHORS' and ev[name+native]['anchors']['missing_N']>ev[old+native]['anchors']['missing_N']: errors.append(name+native+':ANCHOR_MISSING_INCREASED')
    frames=ev['P0']['frames']; inputdomain=[(f['case']+'/'+f['id'],f['role']) for f in expected]
    if [(f['id'],f['role']) for f in frames]!=inputdomain: errors.append('EVALUATION_INPUT_FRAME_DOMAIN_MISMATCH')
    screen=read(folder/'SCREEN.json'); stages=read(folder/'STAGES.json'); searches=[]
    if result['optimizer_steps']!=len(stages) or result['accepted_steps']!=sum(h['accepted'] for h in stages): errors.append('RESULT_STEP_COUNT_MISMATCH')
    if bool(screen['severe'])!=any(screen['per_video'].values()): errors.append('SCREEN_AGGREGATION_MISMATCH')
    if screen['severe']:
        if stages or result['optimizer_steps']!=0 or result['accepted_steps']!=0: errors.append('SEVERE_CAD_OPTIMIZED')
        if exact(states['P0'],states['P2'],['V','F','F_solid','b']): errors.append('SEVERE_CAD_GEOMETRY_CHANGED')
    else:
        if len(stages)!=8: errors.append('MAIN_BODY_STEP_BUDGET')
        searches.append(verify_search(folder/'body',states['P0'],states['P1'],cfg,ev['P0_NATIVE'],ev['P0_NATIVE']))
    growth=read(folder/'GROWTH.json')
    if growth.get('accepted'):
        mp=read(growth['selected_mapping']); vp=np.asarray(mp['candidate_vertex_to_original_vertex']); ids=np.arange(min(n,len(vp)))
        if not np.array_equal(vp[ids],ids): errors.append('TOPOLOGY_OLD_ID_PREFIX_MAPPING')
        if growth.get('selected_attempt') is None: errors.append('TOPOLOGY_SELECTION_MISSING')
        limitations.append('Growth acceptance classified from GROWTH receipt; net face count RESULT label is not authoritative')
    for beforepath in sorted((folder/'growth').glob('**/BEFORE_REOPT.npz')):
        base=beforepath.parent; search=base/'reoptimization/reoptimize'
        if not(search/'FINAL.npz').exists():
            limitations.append(str(base.relative_to(folder))+': failed/interrupted topology attempt retained'); continue
        before=dict(np.load(beforepath)); afterpath=base/'AFTER_REOPT.npz'
        final=dict(np.load(afterpath if afterpath.exists() else search/'FINAL.npz'))
        searches.append(verify_search(search,before,final,cfg,ev['P0_NATIVE']))
        record=read(base/'RESULT.json')
        if record.get('accepted') and (record.get('post_topology_attempted_steps',0)<8 or record.get('post_topology_stages_N',0)<4 or record.get('reasons')): errors.append('ACCEPTED_TOPOLOGY_REOPT_REQUIREMENT')
    errors.extend(s['path']+':'+e for s in searches for e in s['errors'])
    return dict(group=item['group'],configuration=folder.name,status='FAIL'if errors else'PASS_AVAILABLE_INVARIANTS',errors=errors,limitations=limitations,geometry=geometry,searches=searches,FIT_N=sum(f['role']=='FIT'for f in frames),HOLDOUT_N=sum(f['role']=='HOLDOUT'for f in frames),severe_CAD=screen['severe'],retained_failure=read(folder/'FAILURE.json')if(folder/'FAILURE.json').exists()else None,prediction_status=result['status'],topology_accepted=bool(growth.get('accepted')),GT_read=False)

def run(task=T):
    # Only read-only observation loader is imported; never gt008/GT manifests.
    from bootstrap008 import items,load,key008
    task=Path(task); cfg=read(task/'config.json'); selection=read(task/'evidence/OBSERVATION_SCREEN.json')['selection']; expected=[]
    for item in items():
        expected.append((item,''))
        if item['group']==selection['group'] and item['configuration']==selection['configuration']:
            expected.extend((item,'__'+mode)for mode in ['NO_CONSENSUS','NO_LOCAL_SEARCH','NO_ANCHORS'])
    key=key008(); rows=[]; cache={}
    for item,suffix in expected:
        folder=task/'runs/results'/item['group']/(item['configuration']+suffix)
        if not(folder/'COMPLETE.json').exists():
            failure=read(folder/'FAILURE.json')if(folder/'FAILURE.json').exists()else None
            rows.append(dict(group=item['group'],configuration=folder.name,status='RUN_FAILURE'if failure else'PENDING',failure=failure,errors=[]));continue
        try:
            ck=(item['group'],item['configuration'])
            if ck not in cache:cache[ck]=load(item)
            rows.append(verify_case(folder,item,cache[ck],key,cfg))
        except Exception as exc:
            rows.append(dict(group=item['group'],configuration=folder.name,status='FAIL',errors=['VERIFIER_EXCEPTION:'+repr(exc)]))
        print('VERIFY008',folder.parent.name,folder.name,rows[-1]['status'],rows[-1].get('errors',[]),flush=True)
    declared={str((task/'runs/results'/i['group']/(i['configuration']+suffix)).resolve())for i,suffix in expected}
    for complete in sorted((task/'runs/results').glob('*/*/COMPLETE.json')):
        if str(complete.parent.resolve()) not in declared:
            rows.append(dict(group=complete.parent.parent.name,configuration=complete.parent.name,status='FAIL',errors=['UNDECLARED_COMPLETE_RESULT']))
    failures=sum(r['status']in['FAIL','RUN_FAILURE']for r in rows); pending=sum(r['status']=='PENDING'for r in rows)
    report=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),status='FAIL'if failures else'INCOMPLETE'if pending else'PASS',GT_read=False,report_only=True,scientific_code_key=key,verifier_sha256=sha(__file__),expected_N=len(expected),verified_N=sum(r['status']=='PASS_AVAILABLE_INVARIANTS'for r in rows),failed_N=failures,pending_N=pending,rows=rows,limitations=['Saved acceptance receipts are audited, not all CAD/native objective renders independently recomputed.', 'No GT, pose, anatomical validity, or accuracy claim.', 'Raw boundary sentinels remain frozen; use separate boundary audit for metric evaluability.', 'Self-intersections, winding and bilateral CAD are checked by mandatory scientific receipts; independent mesh audit covers finite/index/degenerate/connectivity/nonmanifold/base geometry.', 'New material has no P0 deformation reference; final physical gates and explicit topology mapping remain necessary.'])
    out=task/'evidence/OUTPUT_VERIFICATION008.json';out.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');return report

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--allow-pending',action='store_true');args=parser.parse_args();r=run()
    print('OUTPUT_VERIFICATION008',r['status'],'verified',r['verified_N'],'pending',r['pending_N'],'failed',r['failed_N'],flush=True)
    return 1 if r['failed_N'] else 2 if r['pending_N'] and not args.allow_pending else 0

if __name__=='__main__':raise SystemExit(main())
