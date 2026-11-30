"""Paired 011, contour-wide and contour+HERO pilot on one verified P1 per case."""
from pathlib import Path
import argparse
import json
import shutil
import sys
import time
import traceback

import numpy as np
import torch

T12=Path(__file__).resolve().parents[1]
for directory in (T12.parent/'TASK-V6-R1-FAST-BROAD-ROOT-GROWTH-011/code',
                  T12.parent/'TASK-V6-R1-MULTIVIEW-CONSENSUS-GROWTH-010/code',
                  T12.parent/'TASK-V6-R1-CONTOUR-SPARSE-HERO-GROWTH-007/code'):
    if str(directory) not in sys.path:sys.path.insert(0,str(directory))
import run011
import gallery011
from gallery011 import overview
from proposal011 import broad_roots
from evidence010 import ProjectionEvidence
from evidence011 import assess_growth
from sweep007 import _json,mapping_for
from run010 import physical
from cohort012 import records,verified_case,sha,T8_FROZEN
from width012 import spatial_roots,transverse_width
from search012 import starting_parameters,candidate
from model012 import generate_candidate
from hero012 import candidate_overlap

ROOT_LIMIT=8
A_PER_ROOT=3
SECONDS_PER_VIDEO=1200
MAX_PROJECTION_CANDIDATES=96
SOURCE_ROOT=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-R1-ADAPTIVE-008')


def save(path,value):
    path=Path(path).resolve()
    if T12 not in path.parents:raise ValueError('012_OUTPUT_BOUNDARY')
    path.parent.mkdir(parents=True,exist_ok=True)
    _json(path,value)


def read(path):return json.loads(Path(path).read_text())


def candidate_score(contour_net,hero,arm):
    penalty=hero.get('penalty') if arm=='B2' else None
    return float(contour_net)-(float(penalty) if penalty is not None else 0.)


def should_hard_stop(screen_decision):return screen_decision=='SEVERE_INITIAL_RING_CAD'


def fit_video_budget(fit):
    videos={frame['case'] for frame in fit['frames']}
    if not videos:raise ValueError('NO_FIT_VIDEO_FOR_BUDGET')
    return SECONDS_PER_VIDEO*len(videos)


def select_final_body(parent,attempts):
    accepted=[(body,status) for body,status in attempts if status=='ACCEPTED']
    return (accepted[0][0],'ACCEPTED_CONNECTED_GROWTH') if accepted else (parent,'NO_ACCEPTED_GROWTH')


def source_case(index,env):
    record=records()[index]
    source,receipt=verified_case(record,env)
    save(T12/'runs/source'/record['item']['group']/record['item']['configuration']/'SOURCE.json',receipt)
    return source,receipt


def folder_for(arm,item):
    root=T12/'runs/arms'/arm
    if arm=='B0':root=root/'runs/results'
    return root/item['group']/item['configuration']


def severe_result(arm,source,receipt):
    item,_,_,_,p1,_,_=source;out=folder_for(arm,item)
    out.mkdir(parents=True,exist_ok=True)
    shutil.copy2(Path(receipt['source_folder'])/'P1.npz',out/'P1.npz')
    np.savez_compressed(out/'P2.npz',**p1)
    save(out/'GROWTH.json',dict(status='REJECT_VIDEO_SEVERE_RING_CAD',attempts=[],
                                selected_candidate=None,best_provisional=None,
                                reason='008_SCREEN_HARD_FAILURE',SCREEN=receipt['SCREEN']))
    save(out/'RESULT.json',dict(index=receipt['index'],group=item['group'],configuration=item['configuration'],
                                arm=arm,status='REJECT_VIDEO_SEVERE_RING_CAD',P2_sha256=sha(out/'P2.npz'),
                                elapsed_seconds=0.,A_candidate_N=0,B_candidate_N=0,
                                final_candidate_N=0,Boolean_calls_N=0,projection_calls_N=0,
                                GT_read=False,HOLDOUT_used_for_selection=False))
    return out


def baseline(index,env):
    source,receipt=source_case(index,env)
    item=source[0];out=folder_for('B0',item)
    if should_hard_stop(receipt['screen_decision']):return severe_result('B0',source,receipt)
    if index<4:
        original=T12.parent/'TASK-V6-R1-FAST-BROAD-ROOT-GROWTH-011/runs/results'/item['group']/item['configuration']
        if sha(original/'P1.npz')!=receipt['P1_sha256']:
            raise ValueError('011_BASELINE_P1_NOT_PAIRED')
        out.mkdir(parents=True,exist_ok=True)
        save(out/'BASELINE_LINK.json',dict(status='FROZEN_011_REUSED',result_path=str(original/'RESULT.json'),
                                          result_sha256=sha(original/'RESULT.json'),
                                          P2_path=str(original/'P2.npz'),P2_sha256=sha(original/'P2.npz'),
                                          same_P1_sha256=receipt['P1_sha256'],
                                          original_prediction_freeze_sha256=sha(T12.parent/'TASK-V6-R1-FAST-BROAD-ROOT-GROWTH-011/PREDICTION_FREEZE.json')))
        print('012_B0_FROZEN',index,flush=True)
        return out
    if (out/'RESULT.json').exists():return out
    old_root=run011.T11;old_gallery=gallery011.T11;old_source=run011.source
    try:
        run011.T11=T12/'runs/arms/B0';gallery011.T11=run011.T11
        run011.source=lambda idx,_env:source_case(idx,env)[0]
        if not (out/'A_COMPLETE.json').exists():run011.run_a(index,env)
        a=read(out/'A_CANDIDATES.json')['candidates']
        if run011.a_only_no_reliable_gap(a):run011.finalize_a_only(index,env)
        else:run011.run_b(index,env)
    finally:
        run011.T11=old_root;gallery011.T11=old_gallery;run011.source=old_source
    print('012_B0_DONE',index,read(out/'RESULT.json')['status'],flush=True)
    return out


def common_a(index,env):
    source,receipt=source_case(index,env)
    item,_,fit,_,p1,_,parent_native=source
    out=T12/'runs/common'/item['group']/item['configuration']
    if should_hard_stop(receipt['screen_decision']):
        save(out/'A_COMPLETE.json',dict(status='REJECT_VIDEO_SEVERE_RING_CAD',candidate_N=0,
                                        SCREEN=receipt['SCREEN'],elapsed_seconds=0.))
        return out
    if (out/'A_COMPLETE.json').exists():return out
    out.mkdir(parents=True,exist_ok=True);start=time.monotonic()
    evidence=ProjectionEvidence(fit,p1,parent_native,reliable_iou=0.,long_side=128)
    roots,audit=broad_roots(p1,evidence)
    selected=spatial_roots(roots,ROOT_LIMIT)
    selected_roots=[]
    for root_index in selected:
        root=dict(roots[root_index],index=root_index)
        root['width']=transverse_width(root,evidence)
        selected_roots.append(root)
    save(out/'ROOTS.json',dict(roots=roots,audit=audit,selected_indices=selected,
                               selected_roots=selected_roots,selection='SPATIAL_COVERAGE_NOT_TOP_SUPPORT'))
    cad_scenes={video:env['scene'](cad['V'],cad['F']) for video,cad in fit['video_cads'].items()}
    budget=fit_video_budget(fit);rows=[];visual=[];stop=None
    for root in selected_roots:
        for factor in (.25,.65,1.2):
            if time.monotonic()-start>=budget or len(rows)>=ROOT_LIMIT*A_PER_ROOT:
                stop='TIME_BUDGET_STOP_A';break
            params=starting_parameters(p1,root,root['width'],factor)
            try:
                row,body,mapping,_=candidate(p1,root,params,evidence,cad_scenes,env,fit)
                rows.append(row);visual.append((row,body,mapping))
            except Exception as exc:
                rows.append(dict(root=root['index'],parameters=params,status='CANDIDATE_ERROR',
                                 score=-1e9,net=float('nan'),reasons=[repr(exc)],
                                 traceback=traceback.format_exc()))
        if stop:break
    rows.sort(key=lambda row:-row['score']);visual.sort(key=lambda item:-item[0]['score'])
    save(out/'A_CANDIDATES.json',dict(candidates=rows,elapsed_seconds=time.monotonic()-start,
                                     projection_calls_N=1+len(rows),candidate_limit_N=ROOT_LIMIT*A_PER_ROOT,
                                     Boolean_calls_N=0,stop=stop,GT_read=False,HOLDOUT_used_for_selection=False))
    picture=overview(out,p1,evidence,visual) if visual else None
    save(out/'A_COMPLETE.json',dict(status=stop or 'A_COMPLETE',candidate_N=len(rows),
                                    roots_total_N=len(roots),roots_used_N=len(selected_roots),
                                    elapsed_seconds=time.monotonic()-start,picture=str(picture) if picture else None))
    print('012_A',index,len(roots),len(selected_roots),len(rows),stop or 'COMPLETE',flush=True)
    return out


def perturbations(parameters):
    """Deterministic short coordinate search; all settings affect the same 002 model."""
    import copy
    changes=[]
    for key,delta in [('yaw_deg',15.),('yaw_deg',-15.),('pitch_deg',15.),('pitch_deg',-15.),
                      ('bend_mm',.3),('bend_mm',-.3),('length_mm',.7),('length_mm',-.7)]:
        p=copy.deepcopy(parameters);p[key]=float(np.clip(p[key]+delta,.5,6.)) if key=='length_mm' else p[key]+delta
        changes.append(p)
    for section in (0,1,2):
        for axis in (0,1):
            for factor in (.75,1.3):
                p=copy.deepcopy(parameters)
                p['axes_mm'][section][axis]=float(np.clip(p['axes_mm'][section][axis]*factor,.05,2.5))
                changes.append(p)
    return changes


def perturbation_at(parameters,move):
    """Apply a fixed coordinate move to the current best candidate."""
    return perturbations(parameters)[move]


def final_candidates(rows,limit=2):
    chosen=[];seen=set()
    for row in sorted(rows,key=lambda x:-x.get('score',-1e9)):
        if row.get('status')=='CANDIDATE_ERROR' or row.get('severe_CAD') or row['root'] in seen:
            continue
        if row.get('exposure',{}).get('status')!='EVALUATED_UNIQUE_FIRST_EXIT':continue
        chosen.append(row);seen.add(row['root'])
        if len(chosen)>=limit:break
    return chosen


def final_pool(arm,a,b):
    if arm=='B1':return a+b
    if any(row.get('HERO',{}).get('status')=='NOT_IN_ARM' for row in b):
        raise ValueError('UNSCORED_A_IN_B2_FINAL_POOL')
    return b


def topology_if_needed(parent,body,model,mapping,folder,env):
    pairs=env['topology008']._self_pairs(body)
    if not pairs:return body,mapping,dict(pre_Boolean_self_intersection_pairs_N=0,Boolean_calls_N=0)
    with torch.no_grad():
        _,info=model.generate(torch.as_tensor(parent['V'],dtype=torch.float64))
    source_folder=folder/'BOOLEAN_INPUT';source_folder.mkdir(parents=True,exist_ok=True)
    sweep={key:value.detach().numpy() for key,value in info.items()}
    np.savez_compressed(source_folder/'ALPHA_1p0_SWEEP.npz',**sweep,
                        control=model.control.detach().numpy(),radii_logits=model.radii.detach().numpy(),
                        root_loop=model.loop,removed_faces=model.patch)
    boolean_folder=folder/'BOOLEAN';boolean_folder.mkdir(parents=True,exist_ok=True)
    remeshed=env['topology008']._embedded(parent,dict(alpha=1.,source_folder=str(source_folder)),boolean_folder)
    mapping=env['topology008'].mapping(parent,remeshed)
    return remeshed,mapping,dict(pre_Boolean_self_intersection_pairs_N=len(pairs),Boolean_calls_N=1)


def contour_fallback(item,receipt,out,a,b,elapsed,budget):
    """With no trusted gradient, B2 preserves the paired contour outcome exactly."""
    import copy
    b1=folder_for('B1',item)
    prior=read(b1/'RESULT.json');growth=copy.deepcopy(read(b1/'GROWTH.json'))
    if sha(b1/'P2.npz')!=prior['P2_sha256']:
        raise ValueError('B1_FALLBACK_P2_CHANGED')
    missing=dict(status='NO_TRUSTED_LOCAL_GRADIENT',penalty=None,effective_source_N=0,
                 overlap_sample_N=max((row.get('HERO',{}).get('overlap_sample_N',0) for row in b),default=0))
    for attempt in growth.get('attempts',[]):
        attempt['coarse_HERO']=missing
        attempt['final_HERO']=missing
    growth['fallback']=dict(status='CONTOUR_ONLY_B1_EXACT_REUSE',
                            B1_result_sha256=sha(b1/'RESULT.json'),
                            B1_P2_sha256=prior['P2_sha256'],HERO=missing,
                            ANCHORS_sha256=receipt['ANCHORS_sha256'])
    shutil.copy2(b1/'P2.npz',out/'P2.npz')
    save(out/'GROWTH.json',growth)
    result=dict(prior,arm='B2',P2_sha256=sha(out/'P2.npz'),
                A_candidate_N=len(a['candidates']),B_candidate_N=len(b),
                final_candidate_N=0,reused_B1_final_candidate_N=prior.get('final_candidate_N',0),
                projection_calls_N=a['projection_calls_N']+1+len(b),Boolean_calls_N=0,
                elapsed_seconds=elapsed,budget_seconds=budget,
                ANCHORS_sha256=receipt['ANCHORS_sha256'],
                HERO_fallback='CONTOUR_ONLY_B1_EXACT_REUSE')
    save(out/'RESULT.json',result)
    save(out/'COMPLETE.json',dict(status=result['status'],P2_sha256=result['P2_sha256']))
    return out


def run_arm(index,arm,env):
    if arm not in ('B1','B2'):raise ValueError('UNKNOWN_ARM')
    source,receipt=source_case(index,env)
    item,_,fit,p0,p1,_,parent_native=source
    out=folder_for(arm,item)
    if should_hard_stop(receipt['screen_decision']):return severe_result(arm,source,receipt)
    if (out/'RESULT.json').exists():return out
    common=common_a(index,env);out.mkdir(parents=True,exist_ok=True)
    a=read(common/'A_CANDIDATES.json');roots=read(common/'ROOTS.json')['roots']
    chosen={root['index']:root for root in read(common/'ROOTS.json')['selected_roots']}
    elapsed_a=read(common/'A_COMPLETE.json')['elapsed_seconds']
    start=time.monotonic();budget=fit_video_budget(fit)
    evidence=ProjectionEvidence(fit,p1,parent_native,reliable_iou=0.,long_side=128)
    cad_scenes={video:env['scene'](cad['V'],cad['F']) for video,cad in fit['video_cads'].items()}
    anchor_path=Path(receipt['ANCHORS_path'])
    if arm=='B2' and sha(anchor_path)!=receipt['ANCHORS_sha256']:
        raise ValueError('B2_ANCHORS_CHANGED_BEFORE_READ')
    anchors=read(anchor_path) if arm=='B2' else None
    entries=final_candidates(a['candidates']);b=[];visual=[];stop=None
    if arm=='B2':
        # A was shared with B1. Score its finalists with native HERO before
        # a time stop can leave an unscored A shape eligible for B2.
        for entry in entries:
            if elapsed_a+time.monotonic()-start>=budget or len(a['candidates'])+len(b)>=MAX_PROJECTION_CANDIDATES:
                stop='TIME_BUDGET_STOP_B';break
            root=chosen[entry['root']];params=entry['parameters']
            try:
                row,body,mapping,_=candidate(p1,root,params,evidence,cad_scenes,env,fit,arm,anchors)
                b.append(row);visual.append((row,body,mapping))
            except Exception as exc:
                b.append(dict(root=root['index'],parameters=params,status='CANDIDATE_ERROR',
                              score=-1e9,reasons=[repr(exc)],traceback=traceback.format_exc()))
    for entry in ([] if stop else entries):
        root=chosen[entry['root']]
        best=None
        for fraction in (.35,.70,1.):
            if elapsed_a+time.monotonic()-start>=budget or len(a['candidates'])+len(b)>=MAX_PROJECTION_CANDIDATES:
                stop='TIME_BUDGET_STOP_B';break
            params=dict(entry['parameters'],length_mm=5.*fraction)
            try:
                row,body,mapping,_=candidate(p1,root,params,evidence,cad_scenes,env,fit,arm,anchors)
                b.append(row);visual.append((row,body,mapping))
                if best is None or row['score']>best['score']:best=row
            except Exception as exc:
                b.append(dict(root=root['index'],parameters=params,status='CANDIDATE_ERROR',
                              score=-1e9,reasons=[repr(exc)],traceback=traceback.format_exc()))
        if stop:break
        if best is None:continue
        for move in range(len(perturbations(best['parameters']))):
            if elapsed_a+time.monotonic()-start>=budget or len(a['candidates'])+len(b)>=MAX_PROJECTION_CANDIDATES:
                stop='TIME_BUDGET_STOP_B';break
            params=perturbation_at(best['parameters'],move)
            try:
                row,body,mapping,_=candidate(p1,root,params,evidence,cad_scenes,env,fit,arm,anchors)
                b.append(row);visual.append((row,body,mapping))
                if row['score']>best['score']:best=row
            except Exception as exc:
                b.append(dict(root=root['index'],parameters=params,status='CANDIDATE_ERROR',
                              score=-1e9,reasons=[repr(exc)],traceback=traceback.format_exc()))
        if stop:break
    save(out/'B_PROGRESS.json',dict(arm=arm,entry_N=len(entries),candidates=b,
                                    elapsed_seconds=time.monotonic()-start,stop=stop,
                                    projection_calls_N=1+len(b),Boolean_calls_N=0,
                                    ANCHORS_sha256=receipt['ANCHORS_sha256'] if arm=='B2' else None,
                                    GT_read=False,HOLDOUT_used_for_selection=False))
    visual.sort(key=lambda item:-item[0]['score'])
    if visual:
        picture=overview(out,p1,evidence,visual)
        picture.rename(out/'B_OVERVIEW.png')
    if arm=='B2' and not any(row.get('HERO',{}).get('status')=='TRUSTED_LOCAL_GRADIENT' for row in b):
        outcome=contour_fallback(item,receipt,out,a,b,elapsed_a+time.monotonic()-start,budget)
        print('012_ARM_DONE',index,arm,'CONTOUR_ONLY_B1_EXACT_REUSE',flush=True)
        return outcome
    selected=final_candidates(final_pool(arm,a['candidates'],b))
    attempts=[];accepted=[];boolean_total=0;native_calls=0
    native_evidence=None
    for number,row in enumerate(selected):
        if elapsed_a+time.monotonic()-start>=budget:
            stop='TIME_BUDGET_STOP_FINAL';break
        folder=out/('final_candidate_'+str(number));folder.mkdir(parents=True,exist_ok=True)
        attempt=dict(root=row['root'],parameters=row['parameters'],coarse_score=row['score'],
                     coarse_direction=row['decision'],coarse_exposure=row['exposure'],
                     coarse_HERO=row['HERO'],status='PROVISIONAL',generator=row['generator'])
        try:
            body,generator,model=generate_candidate(p1,chosen[row['root']],row['parameters'])
            mapping=mapping_for(model,p1,body)
            body,mapping,topology=topology_if_needed(p1,body,model,mapping,folder,env)
            boolean_total+=topology['Boolean_calls_N']
            attempt.update(topology=topology,generator=generator,
                           added_material_face_N=len(body['F'])-len(p1['F']))
            attempt['final_HERO']=(candidate_overlap(fit,body,mapping,model.control.detach().numpy(),anchors)
                                   if arm=='B2' else dict(status='NOT_IN_ARM',penalty=None,effective_source_N=0))
            if native_evidence is None:
                native_evidence=ProjectionEvidence(fit,p1,parent_native,reliable_iou=0.,long_side=None)
            native=native_evidence.evaluate(body,mapping['new_material_face_ids'],chosen[row['root']]['support_views'])
            native_calls+=1;decision=assess_growth(native);attempt['native_direction']=decision
            selected_anchors=env['select_anchors'](env['RawDomain'](fit))
            r9=env['run009'];r8=r9.r8
            domain=env['Domain'](dict(fit,body=p1),selected_anchors,r9.b8.CFG['objective008'])
            acceptance=r8.Acceptance(fit,domain,p0,body=p1)
            phys=physical(fit,p0,p1,body,acceptance,env)
            attempt['physical']=phys
            final_domain=env['Domain'](dict(fit,body=body),selected_anchors,r9.b8.CFG['objective008'])
            low=final_domain.evaluate(body['V']);full=final_domain.evaluate(body['V'],native=True)
            _,low_reasons=final_domain.accept(low,acceptance.ev,acceptance.e0)
            _,full_reasons=final_domain.accept(full,acceptance.nv,acceptance.n0)
            attempt['fit_low']=low;attempt['fit_native']=full
            reasons=sorted(set(decision['reasons']+phys['reasons']+low_reasons+full_reasons))
            if not reasons:
                from audit012 import fcl_candidate
                fcl=fcl_candidate(fit,p1,body,mapping)
                attempt['FCL']=fcl
                if fcl['status']!='PASS':reasons.append('HARD_FCL_CONTACT_CHANGE')
            else:attempt['FCL']=dict(status='NOT_RUN_EARLIER_GATE_FAILED')
            attempt['reasons']=reasons
            attempt['status']='ACCEPTED' if not reasons else 'PROVISIONAL'
            np.savez_compressed(folder/'CANDIDATE.npz',**body)
            save(folder/'MAPPING.json',mapping)
            if attempt['status']=='ACCEPTED':
                attempt['final_selection_score']=candidate_score(
                    decision['P1_video_balanced_net_fraction'],attempt['final_HERO'],arm)
                attempt['final_selection_rule']='NATIVE_VIDEO_BALANCED_P1_TO_P2_NET_MINUS_TRUSTED_HERO_PENALTY'
                accepted.append((attempt['final_selection_score'],-float(low['objective']),body,number))
        except Exception as exc:
            attempt.update(status='PROVISIONAL',reasons=[repr(exc)],traceback=traceback.format_exc())
        save(folder/'RESULT.json',attempt);attempts.append(attempt)
        print('012_FINAL',index,arm,number,attempt['status'],flush=True)
    if accepted:
        _,_,final,selected_number=max(accepted,key=lambda x:(x[0],x[1]));status='ACCEPTED_CONNECTED_GROWTH'
    else:
        final=p1;selected_number=None
        status='TIME_BUDGET_STOP' if stop else 'A_ONLY_NO_RELIABLE_GAP' if not entries else 'NO_ACCEPTED_GROWTH'
    np.savez_compressed(out/'P2.npz',**final)
    save(out/'GROWTH.json',dict(status=status,attempts=attempts,selected_candidate=selected_number,
                                best_provisional=0 if attempts else None,stop=stop,
                                GT_read=False,HOLDOUT_used_for_selection=False))
    save(out/'RESULT.json',dict(index=index,group=item['group'],configuration=item['configuration'],arm=arm,
                                status=status,P2_sha256=sha(out/'P2.npz'),
                                added_material_face_N=len(final['F'])-len(p1['F']),
                                A_candidate_N=len(a['candidates']),B_candidate_N=len(b),
                                final_candidate_N=len(attempts),
                                projection_calls_N=a['projection_calls_N']+1+len(b)+native_calls,
                                Boolean_calls_N=boolean_total,
                                elapsed_seconds=elapsed_a+time.monotonic()-start,
                                budget_seconds=budget,
                                ANCHORS_sha256=receipt['ANCHORS_sha256'] if arm=='B2' else None,
                                GT_read=False,HOLDOUT_used_for_selection=False))
    save(out/'COMPLETE.json',dict(status=status,P2_sha256=sha(out/'P2.npz')))
    print('012_ARM_DONE',index,arm,status,'seconds',round(elapsed_a+time.monotonic()-start,1),flush=True)
    return out


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--index',default='all')
    parser.add_argument('--stage',choices=('all','baseline','A','B1','B2'),default='all')
    parser.add_argument('--source-root',default=str(SOURCE_ROOT))
    args=parser.parse_args();env=run011.init_source(args.source_root)
    choices=range(len(records())) if args.index=='all' else [int(args.index)]
    for index in choices:
        try:
            if args.stage in ('all','baseline'):baseline(index,env)
            if args.stage in ('all','A'):common_a(index,env)
            if args.stage in ('all','B1'):run_arm(index,'B1',env)
            if args.stage in ('all','B2'):run_arm(index,'B2',env)
        except Exception as exc:
            item=records()[index]['item']
            save(T12/'runs/failures'/item['group']/item['configuration']/(args.stage+'.json'),
                 dict(index=index,stage=args.stage,error=repr(exc),traceback=traceback.format_exc()))
            print('012_CASE_FAILURE',index,args.stage,repr(exc),flush=True)


if __name__=='__main__':main()
