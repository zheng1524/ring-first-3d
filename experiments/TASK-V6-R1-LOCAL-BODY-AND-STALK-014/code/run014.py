from context014 import *
import argparse

from regions014 import prepare,locate
from candidates014 import first_candidates,best

def first(i):
    mutable();out=folder(i)
    if (out/'FIRST.json').exists():return
    start=time.monotonic();item,data,fit,p0,p1,receipt,ev,anchors=prepare(i)
    regions,audit,correspondences,frame_rows=locate(fit,p1,ev,anchors)
    save(out/'REGIONS.json',dict(regions=regions,audit=audit));table(out/'CORRESPONDENCES.csv',correspondences);table(out/'FRAME_PROJECTIONS.csv',frame_rows)
    save(out/'ANCHORS014.json',anchors)
    candidates,hero=first_candidates(i,fit,p1,regions,ev,anchors) if receipt['screen_decision']=='PASS' else ([],[])
    old=read(oldfolder(i)/'FIRST.json');oldframes=read(oldfolder(i)/'FRAMES.json')
    r=dict(index=i,group=item['group'],configuration=item['configuration'],frames013=old['selected_FIT_N'],frames014=len(fit['frames']),
        directions013=len({(r['video'],r['bin']) for r in oldframes['rows'] if r['selected']}),directions014=len(ev.bins),
        roots013=old['root_N'],regions014=audit['connected_region_N'],supported_regions014=audit['multiview_region_N'],selected_regions014=len(regions),
        candidates=candidates,HERO=hero,elapsed_seconds=time.monotonic()-start,GT_read=False,HOLDOUT_used_for_selection=False)
    save(out/'FIRST.json',r);summarize_first();print('014_FIRST_DONE',i,'frames',r['frames014'],'regions',r['supported_regions014'],'seconds',r['elapsed_seconds'],flush=True)

def summarize_first():
    rows=[];ff=[]
    for i in range(11):
        out=folder(i)
        if not (out/'FIRST.json').exists():continue
        r=read(out/'FIRST.json');rows.append({k:v for k,v in r.items() if k not in ('candidates','HERO')})
        ff.extend(read(out/'FRAMES.json')['rows'])
    table(T/'evidence/FIRST_COHORT.csv',rows);table(T/'evidence/FRAME_DETAIL.csv',ff)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['first','finish','freeze','evaluate','report','verify']);p.add_argument('--index',type=int);args=p.parse_args()
    indices=[args.index] if args.index is not None else list(range(11))
    if args.stage=='first':
        for i in indices:first(i)
    elif args.stage=='finish':
        from acceptance014 import finish
        assert all((folder(i)/'FIRST.json').exists() for i in range(11)), 'FIRST_WHOLE_COHORT_REQUIRED'
        from audit014 import audit
        for i in indices:
            audit(i)
            finish(i)
    elif args.stage=='verify':
        from verify014 import verify
        verify()
    else:
        from post014 import freeze,evaluate,report
        dict(freeze=freeze,evaluate=evaluate,report=report)[args.stage]()
