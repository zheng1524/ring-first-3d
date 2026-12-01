"""Native full-FIT acceptance with visibility-aware positive evidence and unchanged physical gates."""
from context015 import *
from hypotheses015 import full_windows,visibility
from regions014 import score,windows
from candidates014 import body_depth_score
from fcl014 import checked_fcl
from contracts014 import finite_number
import traceback

def number(x,default=float('inf')):return float(x) if finite_number(x) else default

def shortlist(first):
    good=[c for c in first['candidates'] if c['status']=='GENERATED'];out=[]
    for arm in ('BODY014','VISIBLE014'):
        rows=[c for c in good if c['arm']==arm]
        if rows:
            formal=read(oldfolder(first['index'])/'RESULT.json').get('selected')
            matched=next((c for c in rows if formal and c['candidate_path']==formal['candidate_path']),None) if arm=='BODY014' else None
            out.append(matched or min(rows,key=lambda c:(number(c.get('rank_hero')),number(c.get('rank_contour')),c['id'])))
    if first['HERO']['status'] in ('DIRECTION_DISCRIMINATING','FIRST_HIT_DISCRIMINATING'):
        bodies=[c for c in good if c['arm']=='BODY014']
        if bodies:
            depth_winner=min(bodies,key=lambda c:(number(c.get('rank_hero')),c['id']))
            if depth_winner not in out:out.append(depth_winner)
    expanded=[c for c in good if c['arm']=='EXPANDED']
    if expanded:
        for key in ('rank_contour','rank_hero'):
            c=min(expanded,key=lambda c:(number(c.get(key)),c['id']))
            if c not in out:out.append(c)
        # Preserve distant / long root hypotheses for actual mesh diagnostics, not just 2D winners.
        for c in sorted(expanded,key=lambda c:(-c['proposal']['length_mm'],number(c.get('rank_contour')))):
            if len(out)>=6:break
            if c in out:continue
            if any(x['arm']=='EXPANDED' and x['proposal']['root_id']==c['proposal']['root_id'] for x in out):continue
            out.append(c)
    return out

def finish(i):
    mutable();out=folder(i)
    if (out/'RESULT.json').exists():
        existing=read(out/'RESULT.json');first=read(out/'FIRST.json');wanted=[c['id'] for c in shortlist(first)]
        if [c['id'] for c in existing['shortlisted']]==wanted:
            if i==2 and not (out/'IP103_FIXED_WINDOWS.csv').exists():
                _,_,fit,_,p1,_,_,_=prepare(i);ip_local(i,fit,p1,first,existing['shortlisted'])
            return
        save(out/'history/BASELINE_SELECTION_FIX/RESULT.json',existing)
        # Same budget, replace coarse-best body baseline by the actual formal014 body.
        # Old rejected baseline remains a diagnostic receipt, not an extra eligible candidate.
    assert all((folder(j)/'FIRST.json').exists() for j in range(11)),'WHOLE_COHORT_COARSE_FIRST'
    first=read(out/'FIRST.json');pose=read(out/'POSE.json');start=time.monotonic();item,data,fit,p0,p1,receipt,native,anchors=prepare(i,native=True);roi=full_windows(native)
    r9=ENV['run009'];domain=ENV['Domain'](fit,anchors,r9.b8.CFG['objective008']);acc=r9.r8.Acceptance(fit,domain,p0,body=p1);raw=ENV['RawDomain'](fit);pq0=raw.evaluate(p1['V'],fit['bias'],hero=False)
    rows=[];eligible=[];allnative=[]
    for c in shortlist(first):
        dest=out/'native'/c['id'];path=dest/'NATIVE.json'
        if path.exists():r=read(path)
        else:
            body=dict(np.load(c['candidate_path']));mapping=read(c['mapping_path']);arm='BODY' if c['arm']=='BODY014' else 'STALK'
            if arm=='BODY':mapping=dict(mapping,candidate_material_to_original_face=list(range(len(p1['F']))))
            local=score(native,body,roi);why=[];checks={};fcl=dict(status='NOT_RUN_EARLIER_GATE_FAILED')
            try:
                dm=ENV['Domain'](dict(fit,body=body),anchors,r9.b8.CFG['objective008']);low=dm.evaluate(body['V']);full=dm.evaluate(body['V'],native=True)
                _,lr=dm.accept(low,acc.ev,acc.e0);_,nr=dm.accept(full,acc.nv,acc.n0);why+=lr+nr;checks.update(FIT_LOW=low,FIT_NATIVE=full)
                if finite_number(local['before_px']) and finite_number(local['after_px']):
                    if local['after_px']>=local['before_px']-1e-6:why.append('NO_FIXED_WINDOW_IMPROVEMENT')
                elif arm=='BODY':
                    depth=body_depth_score(fit,p1,body,anchors);checks['body_depth']=depth
                    if not finite_number(depth['after_mm']) or depth['after_mm']>=depth['before_mm']:why.append('NO_EVALUABLE_DEPTH_BODY_IMPROVEMENT')
                else:why.append('NO_EVALUABLE_CONTOUR_IMPROVEMENT')
                phys=growth.physical(fit,p0,p1,body,acc,ENV);why+=phys['reasons'];checks['physical']=phys
                pq=ENV['RawDomain'](dict(fit,body=body)).evaluate(body['V'],fit['bias'],hero=False);qrows=[]
                import objective005
                for a,b in zip(pq0['frames'],pq['frames']):
                    if 'Q' in a['PQ']:
                        qa,qb=a['PQ']['Q'],b['PQ']['Q'];qrows.append(dict(id=a['case']+'/'+a['frame'],before=qa,after=qb))
                        if qb['mean_px']>qa['mean_px']+objective005.CFG['FIT_PQ_increase_max_px']:why.append('Q_INTERVAL_WORSENED:'+a['frame'])
                checks['Q_interval']=qrows
                if arm!='BODY':
                    vv=visibility(native,p1,body,mapping,c.get('sweep_path'));checks['visibility']=vv
                    positive=[x['id'] for x in vv if x['exposed_fill_px']>x['exposed_background_px'] and x['exposed_fill_px']>0];views={v['id']:v for g in native.gates for v in g.views}
                    center=np.mean(body['V'],0);axes=[views[uid]['C'][:3,3]-center for uid in positive];axes=[a/np.linalg.norm(a) for a in axes];sep=max([np.degrees(np.arccos(np.clip(a@b,-1,1))) for a in axes for b in axes] or [0.])
                    checks['positive_evidence']=dict(views=positive,max_parallax_deg=sep,hidden_views_require_gap=False)
                    if not positive:why.append('NO_VISIBLE_POSITIVE_GAP_EVIDENCE')
                    if c['exposure']['status']!='EVALUATED_UNIQUE_FIRST_EXIT':why.append('EXPOSED_LENGTH_NOT_EVALUABLE')
                    if len(positive)<2 or sep<3.:why.append('GEOMETRIC_HYPOTHESIS_DIRECTION_UNDETERMINED')
                    risk=native.evaluate(body,mapping['new_material_face_ids'],positive);checks['risk']=risk
                    if any(x['fp_increase_fraction']>.04 for x in risk['frames']):why.append('SEVERE_KNOWN_BACKGROUND_FP')
                    if min([x['net_fraction'] for x in risk['direction_bins']] or [-1])<-.02:why.append('SEVERE_DIRECTION_BIN_DEGRADATION')
                if first['HERO']['status'] in ('DIRECTION_DISCRIMINATING','FIRST_HIT_DISCRIMINATING') and number(c['HERO']['loss_mm'])>number(first['HERO']['P1']['loss_mm'])+.30:why.append('COMMON_NATIVE_HERO_DISFAVORS')
                if pose['upstream_conflict']:why.append('UPSTREAM_COORDINATE_CONFLICT_NO_FORMAL_UPDATE')
                if receipt['screen_decision']!='PASS':why.append(receipt['screen_decision'])
                if not why:
                    fcl=checked_fcl(fit,p1,body,mapping,arm)
                    if fcl['status']!='PASS':why.append('HARD_FCL_CONTACT_CHANGE')
                checks['FCL']=fcl
            except Exception as exc:why.append('NOT_EVALUABLE:'+repr(exc));checks['exception']=traceback.format_exc();checks['FCL']=fcl
            why=list(dict.fromkeys(why));r=dict(id=c['id'],arm=c['arm'],candidate_path=c['candidate_path'],candidate_sha256=sha(c['candidate_path']),status='ACCEPTED' if not why else 'REJECTED',reasons=why,decisive_reason=why[0] if why else '',local=local,checks=checks,HERO=c['HERO'],rank_contour=c['rank_contour'],rank_hero=c['rank_hero'],exposure=c.get('exposure'));save(path,r)
        rows.append(r)
        if r['status']=='ACCEPTED':eligible.append(r)
        allnative.extend(dict(index=i,candidate=r['id'],arm=r['arm'],**x) for x in r['local']['rows']);print('015_NATIVE',i,r['id'],r['status'],r['reasons'][:2],flush=True)
    selected=None
    if eligible:
        best=min(number(r['local']['after_px'],0) for r in eligible);near=[r for r in eligible if number(r['local']['after_px'],0)<=best+.1];selected=min(near,key=lambda r:(r['arm']!='BODY014',number(r['rank_hero']),r['id']))
    final=p1 if selected is None else dict(np.load(selected['candidate_path']));np.savez_compressed(out/'P2.npz',**final)
    status='BODY_SELECTED' if selected and selected['arm']=='BODY014' else 'STALK_SELECTED' if selected else 'CANDIDATES_REJECTED' if rows else 'NO_EVIDENCE'
    result=dict(index=i,group=item['group'],configuration=item['configuration'],status=status,selected=selected,shortlisted=rows,P2_sha256=sha(out/'P2.npz'),P1_sha256=receipt['P1_sha256'],decisive_reason='' if selected else rows[0]['decisive_reason'] if rows else 'NO_EVIDENCE',HERO_status=first['HERO']['status'],HERO_order_changed=first['HERO']['order_changed'],HERO_top_changed=first['HERO']['top_changed'],coordinate_interpretation=pose['interpretation'],elapsed_seconds=first['elapsed_seconds']+time.monotonic()-start,GT_read=False,HOLDOUT_used_for_selection=False)
    table(out/'NATIVE_WINDOWS.csv',allnative)
    if i==2:ip_local(i,fit,p1,first,rows)
    save(out/'RESULT.json',result)
    print('015_FINAL',i,status,flush=True)

def ip_local(i,fit,p1,first,rows):
    native=growth.evidence_for(fit,p1,True);root=read(oldfolder(i)/'REGIONS.json')['regions'][1];roi=windows(native,p1,[root]);output=[]
    refs=[dict(id='P1',candidate_path=str(Path(read(folder(i)/'SOURCE.json')['source_folder'])/'P1.npz')),dict(id='014_P2',candidate_path=str(oldfolder(i)/'P2.npz')),dict(id='014_VISIBLE_REFUTE',candidate_path=str(oldfolder(i)/'region_01/CONTOUR_01/CANDIDATE.npz'))]+[c for c in first['candidates'] if c['arm']=='EXPANDED' and c['status']=='GENERATED']
    for c in refs:
        body=dict(np.load(c['candidate_path']));s=score(native,body,roi)
        for fr in s['rows']:output.append(dict(candidate=c['id'],candidate_path=c['candidate_path'],used_for_proposals=True,independent_FIT=False,**fr))
    table(folder(i)/'IP103_FIXED_WINDOWS.csv',output)
