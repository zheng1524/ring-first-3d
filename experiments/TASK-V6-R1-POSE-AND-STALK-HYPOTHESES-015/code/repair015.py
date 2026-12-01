"""Replay exactly the two meshes blocked by the legacy degenerate-boundary exception."""
from context015 import *
from hypotheses015 import full_windows,visibility
from regions014 import score
from hero015 import compare_batch

def repair():
    mutable();i=3;out=folder(i);first=read(out/'FIRST.json');bad=[(j,c) for j,c in enumerate(first['candidates']) if c['status']=='CANDIDATE_ERROR' and 'need at least one array to concatenate' in c['error']]
    if not bad:return
    item,data,fit,p0,p1,receipt,ev,anchors=prepare(i);roi=full_windows(ev);save(out/'history/DEGENERATE_BOUNDARY/FIRST.json',first)
    for j,c in bad:
        k=int(c['id'].split('_')[-1]);old=out/'expanded'/('%02d'%k);history=out/'history/DEGENERATE_BOUNDARY'/('%02d'%k);old.rename(history);embedding=read(history/'EMBEDDING.json');p=c['proposal'];row,body,mapping=growth.candidate(p1,p['root'],embedding['parameters'],1.,old,ev,roi)
        row.update(id=c['id'],arm='EXPANDED',status='GENERATED',local=score(ev,body,roi),proposal=p,generator_control_mm=read(old/'EMBEDDING.json')['generator']['control_mm'],candidate_sha256=sha(old/'CANDIDATE.npz'));row['visibility']=visibility(ev,p1,body,mapping,row['sweep_path']);save(old/'RECEIPT.json',row);first['candidates'][j]=row
    first['HERO']=compare_batch(fit,p1,first['candidates'],anchors);save(out/'FIRST.json',first)
    save(T/'evidence/DEGENERATE_BOUNDARY_REPAIR.json',dict(status='PASS',configuration=i,candidates=[c['id'] for _,c in bad],scope='Identical root/axis/length; legacy <=2 pixel contour has empty boundary, not exception; full FIT/physical admission unchanged. Prior receipts retained.'))
    print('015_BOUNDARY_REPAIR_PASS',flush=True)
