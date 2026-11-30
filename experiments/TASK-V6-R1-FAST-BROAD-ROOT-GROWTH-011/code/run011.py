"""Time-bounded, GT-blind broad-root pilot composed from frozen V6-R1 stages."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import sys
import time
import traceback

import numpy as np
import torch

T11 = Path(__file__).resolve().parents[1]
T10_CODE = T11.parent / 'TASK-V6-R1-MULTIVIEW-CONSENSUS-GROWTH-010' / 'code'
T7_CODE = T11.parent / 'TASK-V6-R1-CONTOUR-SPARSE-HERO-GROWTH-007' / 'code'
for directory in (T10_CODE,T7_CODE):
    if str(directory) not in sys.path:
        sys.path.insert(0,str(directory))
from evidence010 import ProjectionEvidence
from search010 import initialize_model,describe
from sweep007 import mapping_for,normalize_body,_json
from proposal011 import broad_roots
from evidence011 import assess_growth,measure_exposure
from gallery011 import overview,page

ROOT_LIMIT=5
A_SHAPES=((2.,(.35,.55)),(2.,(.6,.8)),
          (4.,(.35,.55)),(4.,(.6,.8)))
B_FRACTIONS=(.35,.70,1.)
SECONDS_PER_VIDEO=1200


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(1048576),b''):
            h.update(block)
    return h.hexdigest()


def save(path,value):
    path=Path(path).resolve()
    if T11 not in path.parents:
        raise ValueError('011_OUTPUT_BOUNDARY')
    path.parent.mkdir(parents=True,exist_ok=True)
    _json(path,value)


def select_for_b(rows, limit=2):
    chosen=[];used=set()
    def rank(item):
        pairs=item.get('cheap_physical',{}).get('self_intersection_pairs_N',0)
        return item['score']-.001*min(int(pairs),10)
    for row in sorted(rows,key=lambda item:-rank(item)):
        if row.get('severe_CAD') or row.get('exposure',{}).get('status')!='EVALUATED_UNIQUE_FIRST_EXIT':
            continue
        if row['root'] in used:
            continue
        chosen.append(row);used.add(row['root'])
        if len(chosen)>=limit:
            break
    return chosen


def select_final_body(parent, attempts):
    for body,status in attempts:
        if status=='ACCEPTED':
            return body,'ACCEPTED_CONNECTED_GROWTH'
    return parent,'NO_ACCEPTED_GROWTH'


def a_only_no_reliable_gap(rows):
    return all(row.get('net',float('-inf'))<=0. and
               row.get('decision',{}).get('positive_new_face_direction_bins_N',0)==0
               for row in rows)


def init_source(source_root):
    root=Path(source_root).resolve()
    for directory in (root/'experiments/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008/code',
                      root/'experiments/TASK-V6-R1-RESTORE-EVIDENCE-DRIVEN-GROWTH-009/code'):
        sys.path.insert(0,str(directory))
    import run009
    r9=run009
    import topology008
    from objective008 import Domain
    from objective005 import Domain as RawDomain
    from anchors007 import select_anchors
    from gates008 import DenseGuard,geometry_gate
    from gates007 import ring_image_gate
    from ring_first_3d.multisurface.geometry import scene
    from ring_collision_gate import signed
    return locals()


def source(index,env):
    item=env['run009'].b8.items()[index]
    data,states,upstream=env['run009'].cached_parent(item)
    parent=normalize_body(states['P1'])
    fit=[frame for frame in data['frames'] if frame['role']=='FIT']
    data_fit=dict(data,frames=fit,body=parent)
    parent_native=dict(frames=[dict(id=frame['case']+'/'+frame['id'],
                                    role='FIT',IoU=1.,target_N=1) for frame in fit])
    return item,data,data_fit,states['P0'],parent,upstream,parent_native


def model_for(parent,root,row):
    length=float(row['length_mm'])
    seed=dict(patch=root['patch'],delta_mm=np.asarray(root['direction'])*length,
              length_mm=length)
    model=initialize_model(parent,seed,dict(length_factor=1.,
                     radius_factors=tuple(row['radii']),axis_angle_deg=0.))
    if row.get('fraction') is not None:
        with torch.no_grad():
            full=model.control.detach().clone()
            model.control[1:]=full[0]+float(row['fraction'])*(full[1:]-full[0])
            model.radii[-2:,0]-=.10
            model.radii[-2:,1]-=.18
    return model


def cheap_check(body,parent,mapping,cad_scenes,env):
    pairs=env['topology008']._self_pairs(body)
    point_ids=np.asarray(mapping['new_vertex_ids'],int)
    attach_ids=np.asarray(mapping['attachment_original_vertex_ids'],int)
    contacts=[];severe=False
    for video,engine in cad_scenes.items():
        candidate=float(np.min(env['signed'](engine,body['V'][point_ids])))
        baseline=float(np.min(env['signed'](engine,parent['V'][attach_ids])))
        flag=candidate<min(0.,baseline)-.03
        contacts.append(dict(video=video,new_sweep_min_signed_mm=candidate,
                             attachment_min_signed_mm=baseline,
                             severe_new_penetration=flag))
        severe|=flag
    return dict(self_intersection_pairs_N=len(pairs),
                requires_final_Boolean=bool(pairs),
                new_CAD=contacts,severe_CAD=bool(severe))


def evaluate_shape(parent,root,row,evidence,cad_scenes,env):
    model=model_for(parent,root,row)
    dimensions,body,_=describe(model,parent)
    mapping=mapping_for(model,parent,body)
    risk=evidence.evaluate(body,mapping['new_material_face_ids'],root['support_views'])
    decision=assess_growth(risk)
    exposure=measure_exposure(model.control.detach().numpy(),parent)
    cheap=cheap_check(body,parent,mapping,cad_scenes,env)
    result=dict(root=int(row['root']),length_mm=float(row['length_mm']),
                radii=list(row['radii']),fraction=row.get('fraction'),
                dimension=dimensions,exposure=exposure,
                status=decision['status'],reasons=decision['reasons'],
                risk=risk,decision=decision,cheap_physical=cheap,
                severe_CAD=cheap['severe_CAD'],
                score=float(decision['P1_video_balanced_net_fraction']))
    result['net']=result['score']
    return result,body,mapping,model


def run_a(index,env):
    start=time.monotonic()
    item,data,data_fit,p0,p1,upstream,parent_native=source(index,env)
    out=T11/'runs/results'/item['group']/item['configuration']
    if (out/'A_COMPLETE.json').exists():
        raise FileExistsError('011_A_ALREADY_COMPLETE')
    out.mkdir(parents=True,exist_ok=True)
    for name in ('P0','P1'):
        shutil.copy2(upstream['parent_states'][name]['path'],out/(name+'.npz'))
    save(out/'UPSTREAM.json',dict(upstream,read_only_009_010=True,
                P1_to_candidate_baseline=True,GT_read=False,
                HOLDOUT_used_for_selection=False))
    evidence=ProjectionEvidence(data_fit,p1,parent_native,reliable_iou=0.,long_side=128)
    roots,audit=broad_roots(p1,evidence)
    save(out/'ROOTS.json',dict(roots=roots,audit=audit))
    cad_scenes={video:env['scene'](cad['V'],cad['F'])
                for video,cad in data_fit['video_cads'].items()}
    budget=SECONDS_PER_VIDEO*len({f['case'] for f in data_fit['frames']})
    rows=[];visual=[];projection_N=1;stop=None
    for rid,root in enumerate(roots[:ROOT_LIMIT]):
        for length,radii in A_SHAPES:
            if time.monotonic()-start>=budget:
                stop='TIME_BUDGET_STOP_A';break
            row=dict(root=rid,length_mm=length,radii=radii)
            try:
                result,body,mapping,_=evaluate_shape(p1,root,row,evidence,cad_scenes,env)
                rows.append(result);visual.append((result,body,mapping))
                projection_N+=1
            except Exception as exc:
                rows.append(dict(**row,status='CANDIDATE_ERROR',
                                 reasons=[repr(exc)],score=-1e9,
                                 traceback=traceback.format_exc()))
        if stop:break
    rows.sort(key=lambda row:-row['score'])
    visual.sort(key=lambda pair:-pair[0]['score'])
    save(out/'A_CANDIDATES.json',dict(stage='A',all_distinct_roots_N=len(roots),
                  root_budget_N=ROOT_LIMIT,shape_budget_N=ROOT_LIMIT*len(A_SHAPES),
                  candidates=rows,projection_calls_N=projection_N,
                  Boolean_calls_N=0,cache_hits_N=max(0,projection_N-1),
                  stop=stop,elapsed_seconds=time.monotonic()-start,
                  HOLDOUT_used_for_selection=False,GT_read=False))
    picture=overview(out,p1,evidence,visual)
    save(out/'A_COMPLETE.json',dict(status='A_COMPLETE' if not stop else stop,
                                   candidate_N=len(rows),roots_N=len(roots),
                                   elapsed_seconds=time.monotonic()-start,
                                   picture=str(picture) if picture else None))
    page(out,item['group']+' / '+item['configuration'],'A stage complete; B pending',
         [picture],[('ROOTS.json','全部根点'),('A_CANDIDATES.json','A 级参数与方向账')])
    print('011_A',index,len(roots),len(rows),stop or 'COMPLETE',flush=True)
    return out


def final_candidate(parent,row,root,out,env):
    model=model_for(parent,root,row)
    dimensions,body,info=describe(model,parent)
    mapping=mapping_for(model,parent,body)
    original_pairs=env['topology008']._self_pairs(body)
    boolean_calls=0
    if original_pairs:
        folder=out/'BOOLEAN_INPUT';folder.mkdir(parents=True,exist_ok=True)
        sweep=dict((key,value.detach().numpy()) for key,value in info.items())
        np.savez_compressed(folder/'ALPHA_1p0_SWEEP.npz',**sweep,
                            control=model.control.detach().numpy(),
                            radii_logits=model.radii.detach().numpy(),
                            root_loop=model.loop,removed_faces=model.patch)
        boolean_calls=1
        body=env['topology008']._embedded(parent,
                    dict(alpha=1.,source_folder=str(folder)),out/'BOOLEAN')
        mapping=env['topology008'].mapping(parent,body)
    return body,mapping,dimensions,dict(pre_Boolean_self_intersection_pairs_N=len(original_pairs),
                                        Boolean_calls_N=boolean_calls)


def run_b(index,env):
    start=time.monotonic()
    item,data,data_fit,p0,p1,upstream,parent_native=source(index,env)
    out=T11/'runs/results'/item['group']/item['configuration']
    if not (out/'A_COMPLETE.json').exists():
        raise ValueError('011_A_REQUIRED')
    if (out/'COMPLETE.json').exists():
        raise FileExistsError('011_B_ALREADY_COMPLETE')
    roots=json.loads((out/'ROOTS.json').read_text())['roots']
    a=json.loads((out/'A_CANDIDATES.json').read_text())
    elapsed_a=float(json.loads((out/'A_COMPLETE.json').read_text())['elapsed_seconds'])
    budget=SECONDS_PER_VIDEO*len({f['case'] for f in data_fit['frames']})
    evidence=ProjectionEvidence(data_fit,p1,parent_native,reliable_iou=0.,long_side=128)
    cad_scenes={video:env['scene'](cad['V'],cad['F'])
                for video,cad in data_fit['video_cads'].items()}
    entries=select_for_b(a['candidates'])
    b=[];projection_N=1;stop=None
    for entry in entries:
        target=min(6.,max(4.,2.*float(entry['length_mm'])))
        for fraction in B_FRACTIONS:
            if elapsed_a+time.monotonic()-start>=budget:
                stop='TIME_BUDGET_STOP_B';break
            row=dict(root=entry['root'],length_mm=target,
                     radii=entry['radii'],fraction=fraction)
            try:
                result,_,_,_=evaluate_shape(p1,roots[row['root']],row,
                                              evidence,cad_scenes,env)
                b.append(result);projection_N+=1
                if result['net'] < -.04 and fraction>=.7:
                    result['early_stop']='SEVERE_COARSE_REGRESSION'
                    break
            except Exception as exc:
                b.append(dict(**row,status='CANDIDATE_ERROR',reasons=[repr(exc)],
                              score=-1e9,traceback=traceback.format_exc()))
        if stop:break
    save(out/'B_PROGRESS.json',dict(stage='B',entry_N=len(entries),fractions=B_FRACTIONS,
         candidates=b,projection_calls_N=projection_N,Boolean_calls_N=0,
         elapsed_seconds=time.monotonic()-start,stop=stop,
         HOLDOUT_used_for_selection=False,GT_read=False))
    selected=select_for_b([row for row in a['candidates']+b if row.get('score',-1e9)>-1e8])
    attempts=[];accepted=[];boolean_total=0
    for number,row in enumerate(selected[:2]):
        if elapsed_a+time.monotonic()-start>=budget:
            stop='TIME_BUDGET_STOP_FINAL';break
        target=out/('final_candidate_'+str(number));target.mkdir(parents=True,exist_ok=True)
        receipt=dict(root=row['root'],source_stage='B' if row.get('fraction') is not None else 'A',
                     coarse_score=row['score'],coarse_exposure=row['exposure'],
                     coarse_direction=row['decision'],status='PROVISIONAL')
        try:
            body,mapping,dimensions,topology=final_candidate(p1,row,roots[row['root']],target,env)
            boolean_total+=topology['Boolean_calls_N']
            receipt.update(topology=topology,dimensions=dimensions,
                           added_material_face_N=len(body['F'])-len(p1['F']))
            native_evidence=ProjectionEvidence(data_fit,p1,parent_native,
                                                reliable_iou=0.,long_side=None)
            native=native_evidence.evaluate(body,mapping['new_material_face_ids'],
                                           roots[row['root']]['support_views'])
            decision=assess_growth(native)
            receipt['native_direction']=decision
            anchors=env['select_anchors'](env['RawDomain'](data_fit))
            r9=env['run009'];r8=r9.r8
            dm=env['Domain'](dict(data_fit,body=p1),anchors,r9.b8.CFG['objective008'])
            acc=r8.Acceptance(data_fit,dm,p0,body=p1)
            from run010 import physical
            phys=physical(data_fit,p0,p1,body,acc,env)
            receipt['physical']=phys
            final_dm=env['Domain'](dict(data_fit,body=body),anchors,r9.b8.CFG['objective008'])
            low=final_dm.evaluate(body['V']);full=final_dm.evaluate(body['V'],native=True)
            _,low_reasons=final_dm.accept(low,acc.ev,acc.e0)
            _,full_reasons=final_dm.accept(full,acc.nv,acc.n0)
            receipt['fit_low']=low;receipt['fit_native']=full
            reasons=sorted(set(decision['reasons']+phys['reasons']+low_reasons+full_reasons))
            receipt['reasons']=reasons
            receipt['status']='ACCEPTED' if not reasons else 'PROVISIONAL'
            np.savez_compressed(target/'CANDIDATE.npz',**body)
            if receipt['status']=='ACCEPTED':
                accepted.append((float(low['objective']),body,number))
        except Exception as exc:
            receipt.update(status='PROVISIONAL',reasons=[repr(exc)],
                           traceback=traceback.format_exc())
        save(target/'RESULT.json',receipt);attempts.append(receipt)
        print('011_FINAL',index,number,receipt['status'],flush=True)
    if accepted:
        _,final,selected_number=min(accepted,key=lambda x:x[0])
        status='ACCEPTED_CONNECTED_GROWTH'
    else:
        final=p1;selected_number=None
        status='TIME_BUDGET_STOP' if stop else 'NO_ACCEPTED_GROWTH'
    np.savez_compressed(out/'P2.npz',**final)
    save(out/'GROWTH.json',dict(status=status,attempts=attempts,
         selected_candidate=selected_number,best_provisional=0 if attempts else None,
         stop=stop,HOLDOUT_used_for_selection=False,GT_read=False))
    save(out/'RESULT.json',dict(index=index,group=item['group'],
         configuration=item['configuration'],status=status,
         P2_sha256=sha(out/'P2.npz'),added_material_face_N=len(final['F'])-len(p1['F']),
         A_candidate_N=len(a['candidates']),A_roots_N=len(roots),
         B_candidate_N=len(b),final_candidate_N=len(attempts),
         projection_calls_N=a['projection_calls_N']+projection_N+len(attempts),
         Boolean_calls_N=boolean_total,
         elapsed_seconds=elapsed_a+time.monotonic()-start,
         source_010_elapsed_seconds=source_010_seconds(item),
         GT_read=False,HOLDOUT_used_for_selection=False))
    save(out/'COMPLETE.json',dict(status=status,P2_sha256=sha(out/'P2.npz')))
    page(out,item['group']+' / '+item['configuration'],status,
         [out/'A_OVERVIEW.png'],[('A_CANDIDATES.json','A 级候选'),
                                ('B_PROGRESS.json','B 级生长'),
                                ('GROWTH.json','最终候选账'),
                                ('RESULT.json','结果')])
    print('011_DONE',index,status,flush=True)
    return out


def finalize_a_only(index,env):
    item,_,data_fit,_,_,_,_=source(index,env)
    out=T11/'runs/results'/item['group']/item['configuration']
    if not (out/'A_COMPLETE.json').exists() or (out/'COMPLETE.json').exists():
        raise ValueError('011_A_ONLY_REQUIRES_UNFINALIZED_A')
    a=json.loads((out/'A_CANDIDATES.json').read_text())
    if not a_only_no_reliable_gap(a['candidates']):
        raise ValueError('011_A_ONLY_HAS_RELIABLE_GAP_EVIDENCE')
    shutil.copy2(out/'P1.npz',out/'P2.npz')
    elapsed=float(json.loads((out/'A_COMPLETE.json').read_text())['elapsed_seconds'])
    status='A_ONLY_NO_RELIABLE_GAP'
    save(out/'GROWTH.json',dict(status=status,attempts=[],
         best_provisional=0 if a['candidates'] else None,
         selected_candidate=None,reason='NO_POSITIVE_NEW_FACE_DIRECTION_AND_NET',
         HOLDOUT_used_for_selection=False,GT_read=False))
    save(out/'RESULT.json',dict(index=index,group=item['group'],
         configuration=item['configuration'],status=status,
         P2_sha256=sha(out/'P2.npz'),added_material_face_N=0,
         A_candidate_N=len(a['candidates']),A_roots_N=a['all_distinct_roots_N'],
         B_candidate_N=0,final_candidate_N=0,
         projection_calls_N=a['projection_calls_N'],Boolean_calls_N=0,
         elapsed_seconds=elapsed,source_010_elapsed_seconds=source_010_seconds(item),
         GT_read=False,HOLDOUT_used_for_selection=False))
    save(out/'COMPLETE.json',dict(status=status,P2_sha256=sha(out/'P2.npz')))
    page(out,item['group']+' / '+item['configuration'],status,
         [out/'A_OVERVIEW.png'],[('ROOTS.json','全部根点'),
          ('A_CANDIDATES.json','A 级候选'),('RESULT.json','结果')])
    print('011_A_ONLY',index,status,flush=True)
    return out


def source_010_seconds(item):
    root=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-R1-CONSENSUS-010')
    path=root/'experiments/TASK-V6-R1-MULTIVIEW-CONSENSUS-GROWTH-010/runs/results'/item['group']/item['configuration']/'RESULT.json'
    if not path.exists():return None
    return json.loads(path.read_text()).get('elapsed_seconds')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source-root',required=True)
    p.add_argument('--index',required=True,type=int,choices=(3,4,2,1))
    p.add_argument('--stage',required=True,choices=('A','B','A_ONLY'))
    args=p.parse_args();env=init_source(args.source_root)
    {'A':run_a,'B':run_b,'A_ONLY':finalize_a_only}[args.stage](args.index,env)
