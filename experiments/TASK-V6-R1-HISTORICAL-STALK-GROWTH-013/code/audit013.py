"""Post-search prefreeze accounting and fixed-metric audit; no new candidates."""
from run013 import *
from contracts013 import fixed_pair_means


def audit():
    if (T/'PREDICTION_FREEZE.json').exists():raise ValueError('AUDIT_CANNOT_REWRITE_FROZEN_LEDGER')
    rows=[]
    for i in range(11):
        out=folder(i);r=read(out/'RESULT.json');src=read(out/'SOURCE.json');p1=dict(np.load(Path(src['source_folder'])/'P1.npz'))
        roots=read(out/'ROOTS.json')['roots'];ledger=read(out/'FRAMES.json')
        acceptance=r.get('acceptance');attempted=acceptance is not None
        for f in ledger['rows']:
            f['used_for_native_acceptance']=bool(attempted and (f['original_role']=='FIT' or (f['selected'] and f['role']=='SUPPLEMENT')))
            f['acceptance_only']=f['used_for_native_acceptance'] and not f['selected']
            f['used_for_candidate_score']=bool(f['selected'] and r['candidate_N']>0)
            if f['acceptance_only']:f['current_use']='NATIVE_ACCEPTANCE_ONLY'
            elif f['selected']:f['current_use']='ROOT_LOCALIZATION_AND_CANDIDATE_SCORE' if r['candidate_N'] else 'ROOT_LOCALIZATION_ONLY'
            elif f['original_role']=='FIT':f['current_use']='ORIGINAL_FIT_NOT_RUN_NO_CANDIDATE'
        save(out/'FRAMES.json',ledger);table(out/'FRAMES.csv',ledger['rows'])
        all_local=[(f'candidate_{c["number"]}',c['local']) for c in r['candidates'] if c.get('local')]
        if acceptance and acceptance.get('local_native'):all_local.append(('native',acceptance['local_native']))
        for label,local in all_local:
            missing=[x['id'] for x in local['rows'] if x['before_px'] is not None and x['after_px'] is None]
            if missing:raise ValueError('RESCORE_FIXED_DENOMINATOR_REQUIRED:'+str(i)+label)
        # Exact scalar preservation means the denominator repair has no impact on these saved candidates.
        if roots:
            s,_=source(i);data=s[1]
            chosen_ids={f['video']+'/'+f['frame_id'] for f in ledger['rows'] if f['selected']}
            fit=dict(data,body=p1,frames=[f for f in data['frames'] if f['case']+'/'+f['id'] in chosen_ids])
            ev=evidence_for(fit,p1);roi=rois(ev,roots)
            for c in r['candidates']:
                if not c.get('local'):continue
                candidate_body=dict(np.load(c['candidate_path']));now=local_score(ev,candidate_body,roi)
                for key in ('before_px','after_px'):
                    if not np.isclose(now[key],c['local'][key],atol=1e-12):raise ValueError('ROI_FIX_CHANGED_SCORE:'+str(i)+':'+key)
        rows.append(dict(index=i,candidate_N=r['candidate_N'],all_saved_local_denominators_intact=True,corrected_ROI_scores_equal=True,
                         status=r['status'],acceptance_only_N=sum(f['acceptance_only'] for f in ledger['rows'])))
    save(T/'evidence/REVIEW_FIX_AUDIT.json',dict(status='PASS',rows=rows,review_fixes=['fixed baseline local denominator','clamp both ROI bounds','actual acceptance-only frame ledger'],new_candidates_generated=0))
    summarize()
    ff=[f for i in range(11) for f in read(folder(i)/'FRAMES.json')['rows']]
    hero_counts={}
    for i in range(11):
        s,_=source(i)
        for video in s[0]['videos']:hero_counts[(i,video)]=sum(x['meta']['case']==video for x in s[1]['sources'])
    summaries=list(csv.DictReader((T/'evidence/FRAME_SUMMARY.csv').open()))
    for row in summaries:
        vv=[f for f in ff if f['index']==int(row['index']) and f['video']==row['video']]
        row['upstream_HERO_depth_sources_N']=hero_counts[(int(row['index']),row['video'])]
        row['013_new_HERO_depth_sources_N']=0
        row['013_HERO_gradient_sources_N']=0
        row['native_acceptance_unique_N']=sum(f['used_for_native_acceptance'] for f in vv)
        row['acceptance_only_N']=sum(f['acceptance_only'] for f in vv)
        row['actual_candidate_score_unique_N']=sum(f['used_for_candidate_score'] for f in vv)
    table(T/'evidence/FRAME_SUMMARY.csv',summaries)
    print('013_REVIEW_FIX_AUDIT_PASS',flush=True)

if __name__=='__main__':audit()
