"""Actual 008 normal charts and 013 embedded exact unions, equal stalk budget."""
from context014 import *
from regions014 import windows,score
from search008 import Chart
from hero012 import candidate_overlap
from model012 import generator_parameters
import traceback

def body_candidate(p1,r,amount):
    pin=np.ones(len(p1['V']),bool);pin[r['region_vertex_ids']]=False
    if np.asarray(p1['inferred_base_faces']).any():pin[np.unique(p1['F_solid'][p1['inferred_base_faces']])]=True
    chart=Chart(p1['V'],p1['F_solid'],'normal',pin,dict(trust_mm=.3))
    q=chart.normal*torch.as_tensor(r['region_weights'])[:,None]*amount
    V=chart.vertices(q).detach().numpy()
    body=dict(p1,V=V)
    mapping=dict(method='008_NORMAL_CHART_SAME_TOPOLOGY',candidate_material_to_original_face=list(range(len(p1['F']))),new_material_face_ids=[],new_vertex_ids=[],removed_material_face_ids=[],removed_solid_face_ids=[],retained_original_vertex_ids=list(range(len(V))))
    return body,mapping

def generate(i,p1,r,ev,roi,arm,variant,parameters=None,amount=None,root_override=None):
    out=folder(i)/('region_%02d'%r['index'])/(arm+'_%02d'%variant);start=time.monotonic()
    try:
        if arm=='BODY':
            out.mkdir(parents=True,exist_ok=False);body,mapping=body_candidate(p1,r,amount)
            np.savez_compressed(out/'CANDIDATE.npz',**body);save(out/'MAPPING.json',mapping)
            row=dict(exposure=dict(status='NOT_APPLICABLE_SAME_TOPOLOGY'),amount_mm=amount)
        else:
            row,body,mapping=growth.candidate(p1,root_override or r,parameters,1.,out,ev,roi)
        local=score(ev,body,roi)
        row.update(status='GENERATED',arm=arm,variant=variant,region=r['index'],round=1,parameters=parameters,
            candidate_path=str(out/'CANDIDATE.npz'),mapping_path=str(out/'MAPPING.json'),local014=local,elapsed_seconds=time.monotonic()-start)
        if arm!='BODY':
            embedding=read(out/'EMBEDDING.json');row['actual_control_mm']=embedding.get('controls',embedding.get('control'))
            sw=dict(np.load(out/'SWEEP.npz'));row['sweep_keys']=list(sw)
            row['generator_control_mm']=embedding['generator']['control_mm']
    except Exception as exc:
        row=dict(status='CANDIDATE_ERROR',arm=arm,variant=variant,region=r['index'],round=1,error=repr(exc),traceback=traceback.format_exc(),elapsed_seconds=time.monotonic()-start)
    save(out/'RECEIPT.json',row)
    print('014_CANDIDATE',i,r['index'],arm,variant,row['status'],row.get('local014',{}).get('after_px'),flush=True)
    return row

def best(rows):
    usable=[r for r in rows if r['status']=='GENERATED' and np.isfinite(r['local014']['after_px'])]
    return min(usable,key=lambda r:(r['local014']['after_px'],-r['local014']['net_px'])) if usable else None

def hero_direction(fit,p1,r,rows,anchors):
    b=best(rows)
    if b is None:return dict(status='DEPTH_NOT_EVALUABLE_NO_CANDIDATE',direction_before=r['direction'],direction_after=r['direction'],changed=False)
    body=dict(np.load(b['candidate_path']));mapping=read(b['mapping_path']);control=np.asarray(b['generator_control_mm'])
    overlap=candidate_overlap(fit,body,mapping,control,anchors)
    terms=[];sources=[]
    if overlap['status']=='TRUSTED_LOCAL_GRADIENT':
        for sr in overlap['sources']:
            source=next((s for s in fit['sources'] if s['meta']['source_id']==sr['source_id']),None)
            if source is None:continue
            # Visible surface gradient is a bounded soft axial cue, never a centerline measurement.
            error=float(sr['relative_error_per_10px_mm']);terms.append(dict(axis=source['C'][:3,2],error=np.clip(.5*error,-.35,.35),weight=1/sr['correlated_source_degree']))
            sources.append(dict(source_id=sr['source_id'],video=sr['video'],raw_target=source['meta']['raw_target'],parent_ids=sr['parent_ids'],native_depth=source['meta']['source']['native_depth'],native_depth_sha256=sha(source['meta']['source']['native_depth'])))
    before=np.asarray(r['direction']);after=depth_turn(before,terms,20.)
    return dict(status=overlap['status'],overlap=overlap,direction_before=before,direction_after=after,changed=bool(np.linalg.norm(after-before)>1e-5),
        angle_deg=float(np.degrees(np.arccos(np.clip(before@after,-1,1)))),sources=sources,
        base_candidate_path=b['candidate_path'],surface_slope_is_soft_axial_evidence=True,
        coverage_semantics='007 quality-pass native pixels; visible new material side; ring and local discontinuity excluded; same-source parent correlation discounted')

def first_candidates(i,fit,p1,regions,ev,anchors):
    rows=[];hero=[]
    for r in regions:
        roi=windows(ev,p1,[r]);local=[]
        for j,amount in enumerate([-.3,-.15,.15,.3]):local.append(generate(i,p1,r,ev,roi,'BODY',j,amount=amount))
        contour=[]
        if r['multiview_supported'] and r['outward_supported']:
            params=growth.starting_parameters(p1,r,r['width'],.7);params['length_mm']=float(np.clip(np.linalg.norm(r['displacement_mm']),1.,3.))
            for j,yaw in enumerate([0.,-20.,20.]):
                p=dict(params,yaw_deg=yaw,bend_mm=0. if j==0 else np.sign(yaw)*.2)
                contour.append(generate(i,p1,r,ev,roi,'CONTOUR',j,parameters=p))
            h=hero_direction(fit,p1,r,contour,anchors);h['region']=r['index'];hero.append(h)
            if h['changed']:
                rr=dict(r,direction=h['direction_after'])
                for j,row in enumerate(contour):
                    local.append(generate(i,p1,r,ev,roi,'HERO',j,parameters=row.get('parameters'),root_override=rr))
            else:
                # Exact alias is the specified no-coverage fallback; never fabricate new geometry or evaluate twice.
                for row in contour:
                    alias=dict(row,arm='HERO',alias_of=row.get('candidate_path'),depth_status=h['status']);local.append(alias)
        else:hero.append(dict(region=r['index'],status='DEPTH_NOT_EVALUABLE_NO_SUPPORTED_STALK_ROOT',changed=False))
        rows.extend(local+contour)
    return rows,hero
