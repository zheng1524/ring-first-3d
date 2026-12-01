"""First full-cohort coverage, then at most two short rounds, then acceptance."""
from context013 import *
from frames013 import prepare,contribution
from growth013 import *
import time,traceback,argparse,shutil


def best_row(rows):
    valid=[r for r in rows if r.get('local') and r['local']['after_px'] is not None and np.isfinite(r['local']['after_px'])]
    return min(valid,key=lambda r:(r['self_intersection_pairs_N']>0,r['local']['after_px'],-r['decision']['P1_video_balanced_net_fraction'])) if valid else None


def setup(index):
    source_tuple,receipt=source(index);item,data,original_fit,p0,p1,upstream,pnative=source_tuple
    out=folder(index);out.mkdir(parents=True,exist_ok=True)
    save(out/'SOURCE.json',receipt)
    selected,allfit,_=prepare(index,data,p1)
    evidence=evidence_for(selected,p1) if selected["frames"] else None
    return item,data,original_fit,p0,p1,receipt,selected,allfit,evidence


def attempt(index,p1,root,params,fraction,number,round_n,evidence,roi):
    out=folder(index)/('candidate_%02d'%number)
    start=time.monotonic()
    try:
        row,body,mapping=candidate(p1,root,params,fraction,out,evidence,roi)
        row.update(number=number,round=round_n)
        if index==0 and not (T/'gallery/FIRST_FIT_PREVIEW.png').exists():
            from visual013 import preview
            try:preview(index,p1,body,root,out/'SWEEP.npz',evidence,T/'gallery/FIRST_FIT_PREVIEW.png',final=False)
            except Exception as exc:save(out/'PREVIEW_ERROR.json',dict(error=repr(exc),traceback=traceback.format_exc()))
    except Exception as exc:
        row=dict(number=number,round=round_n,root=root['index'],parameters=params,fraction=fraction,
                 status='CANDIDATE_ERROR',reason=str(exc),traceback=traceback.format_exc(),elapsed_seconds=time.monotonic()-start)
    save(out/'ATTEMPT.json',row)
    print('013_CANDIDATE',index,number,row['status'],row.get('local',{}).get('after_px'),row.get('reason',''),flush=True)
    return row


def first(index):
    out=folder(index)
    if (out/'FIRST.json').exists():return read(out/'FIRST.json')
    start=time.monotonic();item,data,of,p0,p1,receipt,selected,allfit,ev=setup(index)
    roots,audit=visible_roots(selected,p1,ev) if ev is not None else ([],dict(reason='NO_MEASURED_VISIBLE_P_FRAME'));save(out/'ROOTS.json',dict(roots=roots,audit=audit))
    contribution(index,ev,roots)
    rows=[];roi=rois(ev,roots) if ev is not None else {};baseline=local_score(ev,p1,roi) if roots else None
    if receipt['screen_decision']!='PASS':stop='SEVERE_INITIAL_RING_CAD'
    elif not roots:stop='NO_MULTIVIEW_VISIBLE_P_SEED'
    elif np.isfinite(baseline['after_px']) and baseline['after_px']<=1.:stop='LOCAL_GAP_ALREADY_SMALL'
    else:
        stop='FIRST_ROUND_COMPLETE'
        for root in roots:
            for factor in (.7,1.):
                if time.monotonic()-start>180:stop='SEARCH_BUDGET';break
                params=starting_parameters(p1,root,root['width'],factor)
                params['length_mm']=float(np.clip(np.linalg.norm(root['displacement_mm']),1.,4.))
                rows.append(attempt(index,p1,root,params,.5,len(rows),1,ev,roi))
    result=dict(index=index,group=item['group'],configuration=item['configuration'],status=stop,
                selected_FIT_N=len(selected['frames']),original_FIT_N=receipt['FIT_N'],HOLDOUT_N=receipt['HOLDOUT_N'],
                root_N=len(roots),baseline=baseline,candidates=rows,best=best_row(rows),
                elapsed_seconds=time.monotonic()-start,GT_read=False,HOLDOUT_used_for_selection=False)
    save(out/'FIRST.json',result);print('013_FIRST_DONE',index,stop,'roots',len(roots),'seconds',result['elapsed_seconds'],flush=True)
    summarize(first_only=True)
    return result


def finish(index):
    out=folder(index)
    if (out/'RESULT.json').exists():return read(out/'RESULT.json')
    first_result=read(out/'FIRST.json');start=time.monotonic()
    item,data,of,p0,p1,receipt,selected,allfit,ev=setup(index)
    roots=read(out/'ROOTS.json')['roots'];contribution(index,ev,roots);roi=rois(ev,roots) if ev is not None else {}
    rows=first_result['candidates'];best=best_row(rows);stop=first_result['status'];rounds=1 if rows else 0
    if best and stop=='FIRST_ROUND_COMPLETE':
        if best['local']['after_px']<=1.:stop='LOCAL_ERROR_SMALL'
        elif best['local']['improved_bins_N']<2 or best['local']['after_px']>=best['local']['before_px']:
            stop='NO_CROSS_DIRECTION_LOCAL_IMPROVEMENT'
        else:
            for round_n,fraction in [(2,.75),(3,1.)]:
                if first_result['elapsed_seconds']+time.monotonic()-start>=180:stop='SEARCH_BUDGET';break
                prev=best;root=roots[best['root']]
                row=attempt(index,p1,root,best['parameters'],fraction,len(rows),round_n,ev,roi);rows.append(row);rounds=round_n
                best=best_row(rows)
                improvement=(prev['local']['after_px']-best['local']['after_px'])/max(prev['local']['after_px'],1e-9)
                if best['local']['after_px']<=1.:stop='LOCAL_ERROR_SMALL';break
                if improvement<.01:stop='LOCAL_IMPROVEMENT_BELOW_1_PERCENT';break
                stop='MAX_THREE_ROUNDS'
    acceptance=None;final=p1;status='P1_RETAINED';accept_start=time.monotonic()
    if receipt['screen_decision']!='PASS':status='REJECT_VIDEO_SEVERE_RING_CAD'
    elif best:
        body=dict(np.load(best['candidate_path']));mapping=read(best['mapping_path'])
        try:
            acceptance=native_accept(allfit,p0,p1,body,mapping,roots,best,of)
        except Exception as exc:
            acceptance=dict(status='NOT_EVALUABLE',reasons=[str(exc)],traceback=traceback.format_exc())
        final=formal_body(p1,body,acceptance['status'])
        status='ACCEPTED_CONNECTED_GROWTH' if acceptance['status']=='ACCEPTED' else 'PROVISIONAL_NOT_ACCEPTED'
    np.savez_compressed(out/'P2.npz',**final)
    accepted=status=='ACCEPTED_CONNECTED_GROWTH'
    result=dict(index=index,group=item['group'],configuration=item['configuration'],status=status,stop_reason=stop,
                source_P1_sha256=receipt['P1_sha256'],P2_sha256=sha(out/'P2.npz'),
                root_N=len(roots),candidate_N=len(rows),rounds=rounds,best=best,candidates=rows,acceptance=acceptance,
                accepted_exposed_length_mm=best['exposure']['exposed_stalk_length_mm'] if accepted else None,
                accepted_semiaxes_mm=best['section_semiaxes_mm'] if accepted else None,
                search_seconds=first_result['elapsed_seconds']+accept_start-start,
                acceptance_seconds=time.monotonic()-accept_start,elapsed_seconds=first_result['elapsed_seconds']+time.monotonic()-start,
                GT_read=False,HOLDOUT_used_for_selection=False)
    save(out/'RESULT.json',result);print('013_FINAL_DONE',index,status,stop,flush=True)
    summarize();return result


def summarize(first_only=False):
    rows=[];frames=[];summaries=[]
    for i in range(11):
        out=folder(i);name='FIRST.json' if first_only else 'RESULT.json'
        if (out/name).exists():
            r=read(out/name);b=r.get('best') or {};local=b.get('local') or {}
            rows.append(dict(index=i,group=r['group'],configuration=r['configuration'],status=r['status'],root_N=r['root_N'],
                candidate_N=r.get('candidate_N',len(r.get('candidates',[]))),rounds=r.get('rounds',1 if r.get('candidates') else 0),
                local_before_192px=local.get('before_px'),local_candidate_192px=local.get('after_px'),
                accepted_exposed_length_mm=r.get('accepted_exposed_length_mm'),accepted_semiaxes_mm=r.get('accepted_semiaxes_mm'),
                decisive_reasons=(r.get('acceptance') or {}).get('reasons',r.get('stop_reason',r['status'])),
                elapsed_seconds=r['elapsed_seconds']))
        if (out/'FRAMES.json').exists():
            ff=read(out/'FRAMES.json')['rows'];frames.extend(ff)
            for video in sorted({f['video'] for f in ff}):
                vv=[f for f in ff if f['video']==video];used=[f for f in vv if f['actual_2D_contribution']]
                summaries.append(dict(index=i,video=video,original_FIT_N=sum(f['original_role']=='FIT' for f in vv),
                    original_HOLDOUT_N=sum(f['original_role']=='HOLDOUT' for f in vv),
                    DXY_frozen_pool_N=sum(f['dxy'] for f in vv),DXY_matched_R1_N=sum(f['dxy'] and f.get('R1_DXY_algorithm',False) for f in vv),
                    DXY_new_FIT_N=sum(f['role']=='SUPPLEMENT' and f['selected'] for f in vv),
                    HERO_reference_N=sum(f['HERO_reference'] for f in vv),HERO_support_N=sum(f['HERO_support'] for f in vv),
                    source_overlap_N=sum(sum([f['dxy'],f.get('R1_DXY_algorithm',False),f['HERO_reference'],f['HERO_support']])>1 for f in vv),
                    actual_2D_unique_frames_N=len(used),actual_2D_DXY_frames_N=sum(f['dxy'] for f in used),direction_bins_N=len({f['bin'] for f in used}),
                    P_observations_N=sum(int(f['P_count']) for f in used),Q_observations_N=sum(int(f['Q_count']) for f in used)))
    table(T/'evidence'/('FIRST_COHORT.csv' if first_only else 'RESULTS.csv'),rows)
    table(T/'evidence/FRAME_DETAIL.csv',frames);table(T/'evidence/FRAME_SUMMARY.csv',summaries)


def main():
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['first','finish','summary','audit','freeze','evaluate','report']);p.add_argument('--index',type=int);args=p.parse_args()
    if args.stage=='summary':summarize();return
    if args.stage in ('freeze','evaluate'):
        import post013;getattr(post013,args.stage)();return
    if args.stage=='audit':
        from audit013 import audit
        audit();return
    if args.stage=='report':
        from report013 import build
        build();return
    for index in ([args.index] if args.index is not None else range(11)):
        (first if args.stage=='first' else finish)(index)

if __name__=='__main__':main()
