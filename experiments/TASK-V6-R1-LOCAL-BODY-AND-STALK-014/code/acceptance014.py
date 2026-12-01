"""Common native windows and existing full FIT / CAD / base / mesh gates."""
from context014 import *
from regions014 import prepare,windows,score
from candidates014 import best
from audit012 import contacts,compare
import trimesh,traceback

def body_fcl(fit,p1,body,mapping):
    rows=[]
    for video,cad in fit['video_cads'].items():
        manager=trimesh.collision.CollisionManager();manager.add_object('CAD',trimesh.Trimesh(cad['V'],cad['F'],process=False))
        _,old=contacts(manager,p1);_,new=contacts(manager,body);r=compare(p1,body,mapping,old,new);r['video']=video;rows.append(r)
    return dict(status='PASS' if all(r['status'].startswith('PASS') for r in rows) else 'HARD_FCL_CONTACT_CHANGE',per_video=rows)

def finish(i):
    mutable();out=folder(i)
    if (out/'RESULT.json').exists():return
    first=read(out/'FIRST.json');start=time.monotonic()
    item,data,fit,p0,p1,receipt,ev,anchors=prepare(i)
    regions=read(out/'REGIONS.json')['regions'];native=growth.evidence_for(fit,p1,native=True)
    # Construct baseline acceptance once; each competing candidate sees the identical P1/P0.
    r9=ENV['run009'];domain=ENV['Domain'](fit,anchors,r9.b8.CFG['objective008']);acc=r9.r8.Acceptance(fit,domain,p0,body=p1)
    raw=ENV['RawDomain'](fit);pq0=raw.evaluate(p1['V'],fit['bias'],hero=False)
    shortlisted=[];native_rows=[];eligible=[]
    for r in regions:
        roi=windows(native,p1,[r]);seen=set()
        candidates=[x for x in first['candidates'] if x['region']==r['index']]
        for arm in ('BODY','CONTOUR','HERO'):
            row=best([x for x in candidates if x['arm']==arm])
            if row is None or row['candidate_path'] in seen:continue
            seen.add(row['candidate_path']);body=dict(np.load(row['candidate_path']));mapping=read(row['mapping_path'])
            if arm=='BODY':mapping['candidate_material_to_original_face']=list(range(len(p1['F'])))
            local=score(native,body,roi);why=[];full=None;phys=None;fcl=dict(status='NOT_RUN_EARLIER_GATE_FAILED')
            for fr in local['rows']:native_rows.append(dict(index=i,region=r['index'],arm=arm,variant=row['variant'],candidate_path=row['candidate_path'],**fr))
            try:
                dm=ENV['Domain'](dict(fit,body=body),anchors,r9.b8.CFG['objective008'])
                low=dm.evaluate(body['V']);full=dm.evaluate(body['V'],native=True)
                _,lr=dm.accept(low,acc.ev,acc.e0);_,nr=dm.accept(full,acc.nv,acc.n0)
                why+=lr+nr
                if not np.isfinite(local['after_px']) or local['after_px']>=local['before_px']-1e-6:why.append('NO_COMMON_WINDOW_IMPROVEMENT')
                phys=growth.physical(fit,p0,p1,body,acc,ENV);why+=phys['reasons']
                pq=ENV['RawDomain'](dict(fit,body=body)).evaluate(body['V'],fit['bias'],hero=False)
                import objective005
                qrows=[]
                for a,b in zip(pq0['frames'],pq['frames']):
                    if 'Q' in a['PQ']:
                        qa,qb=a['PQ']['Q'],b['PQ']['Q'];qrows.append(dict(id=a['case']+'/'+a['frame'],before=qa,after=qb))
                        if qb['mean_px']>qa['mean_px']+objective005.CFG['FIT_PQ_increase_max_px']:why.append('Q_INTERVAL_WORSENED:'+a['frame'])
                if arm!='BODY':
                    risk=native.evaluate(body,mapping['new_material_face_ids'],r['support_views']);direction=growth.assess_growth(risk);why+=direction['reasons']
                    if row['exposure']['status']!='EVALUATED_UNIQUE_FIRST_EXIT':why.append('EXPOSURE_NOT_EVALUABLE')
                else:risk=None;direction=None
                if not why:
                    fcl=body_fcl(fit,p1,body,mapping) if arm=='BODY' else growth.fcl_candidate(fit,p1,body,mapping)
                    if fcl['status']!='PASS':why.append('HARD_FCL_CONTACT_CHANGE')
                checks=dict(FIT_LOW=low,FIT_NATIVE=full,Q_interval=qrows,physical=phys,FCL=fcl,risk=risk,direction=direction)
            except Exception as exc:
                why.append('NOT_EVALUABLE:'+repr(exc));checks=dict(traceback=traceback.format_exc(),physical=phys,FCL=fcl)
            why=list(dict.fromkeys(why));status='ACCEPTED' if not why else 'REJECTED'
            result=dict(arm=arm,variant=row['variant'],region=r['index'],candidate_path=row['candidate_path'],status=status,reasons=why,decisive_reason=why[0] if why else '',local=local,checks=checks)
            save(Path(row['candidate_path']).parent/'NATIVE.json',result);shortlisted.append(result)
            if status=='ACCEPTED':eligible.append(result)
            print('014_NATIVE',i,r['index'],arm,status,why[:2],flush=True)
    # One local change selected, never combine independently accepted patches without re-evaluation.
    selected=None
    if eligible:
        bestgain=max(x['local']['before_px']-x['local']['after_px'] for x in eligible)
        near=[x for x in eligible if x['local']['before_px']-x['local']['after_px']>=bestgain-.1]
        selected=min(near,key=lambda x:(x['arm']!='BODY',-(x['local']['before_px']-x['local']['after_px'])))
    final=p1 if selected is None else dict(np.load(selected['candidate_path']))
    status='BODY_SELECTED' if selected and selected['arm']=='BODY' else 'STALK_SELECTED' if selected else 'CANDIDATES_REJECTED' if shortlisted else 'NO_EVIDENCE'
    np.savez_compressed(out/'P2.npz',**final)
    ambiguity=[]
    for r in regions:
        rr=[x for x in shortlisted if x['region']==r['index']]
        values=[x['local']['after_px'] for x in rr if np.isfinite(x['local']['after_px'])]
        if len(values)>1 and max(values)-min(values)<.3:ambiguity.append(dict(region=r['index'],reason='SIMILAR_2D_RESIDUAL_DIFFERENT_3D_SHAPES',all_physically_feasible=all(x['status']=='ACCEPTED' for x in rr)))
    hero_validation=[]
    for h in first['HERO']:
        if not h.get('changed'):hero_validation.append(dict(region=h['region'],status=h['status'],changed=False));continue
        a=next((x for x in shortlisted if x['region']==h['region'] and x['arm']=='CONTOUR'),None);b=next((x for x in shortlisted if x['region']==h['region'] and x['arm']=='HERO'),None)
        used={(s['video'],int(s['raw_target'])) for s in h['sources']};rawby={f['case']+'/'+f['id']:(f['case'],f['source014']['raw_frame']) for f in fit['frames']}
        pairs=[]
        if a and b:
            bb={x['id']:x for x in b['local']['rows']}
            for x in a['local']['rows']:
                if rawby[x['id']] in used:continue
                y=bb[x['id']];pairs.append(dict(id=x['id'],contour_px=x['after_px'],hero_px=y['after_px'],delta_px=y['after_px']-x['after_px']))
        hero_validation.append(dict(region=h['region'],changed=True,status='CHECKED_OTHER_FIT' if pairs else 'NO_INDEPENDENT_VISIBLE_FIT',rows=pairs))
    result=dict(index=i,group=item['group'],configuration=item['configuration'],status=status,selected=selected,shortlisted=shortlisted,
        ambiguity=ambiguity,HERO=first['HERO'],HERO_validation=hero_validation,P2_sha256=sha(out/'P2.npz'),P1_sha256=receipt['P1_sha256'],
        decisive_reason=(shortlisted[0]['decisive_reason'] if shortlisted else 'NO_CONNECTED_ERROR_REGION') if selected is None else '',
        rounds=1,stop='BOUNDED_FIRST_ROUND_COMPARISON; no unscheduled tuning',elapsed_seconds=first['elapsed_seconds']+time.monotonic()-start,GT_read=False,HOLDOUT_used_for_selection=False)
    save(out/'RESULT.json',result);table(out/'NATIVE_WINDOWS.csv',native_rows)
    print('014_FINAL_DONE',i,status,flush=True)
