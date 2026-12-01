"""Bounded engineering correction: fixed-chart HERO rotation and null-safe depth-only comparison."""
from context014 import *
from regions014 import prepare,windows
from candidates014 import generate,body_depth_score
import shutil

def repair_candidates():
    mutable();audits=[]
    for i in range(11):
        out=folder(i);first=read(out/'FIRST.json')
        if first.get('engineering_corrected014'):continue
        needs_hero=any(h.get('changed') for h in first['HERO'])
        needs_depth=any(c['arm']=='BODY' and c['status']=='GENERATED' and not finite_number(c['local014']['after_px']) for c in first['candidates'])
        if not needs_hero and not needs_depth:continue
        history=out/'history/PRE_CHART_CORRECTION';history.mkdir(parents=True,exist_ok=True)
        shutil.copy2(out/'FIRST.json',history/'FIRST.json')
        if (out/'RESULT.json').exists():
            (out/'RESULT.json').rename(history/'RESULT.json');shutil.copy2(out/'P2.npz',history/'P2.npz')
        if needs_hero and (out/'DIRECTION_AUDIT.json').exists():(out/'DIRECTION_AUDIT.json').rename(history/'DIRECTION_AUDIT.json')
        item,data,fit,p0,p1,receipt,ev,anchors=prepare(i);regions=read(out/'REGIONS.json')['regions'];new=[]
        for c in first['candidates']:
            h=next(x for x in first['HERO'] if x['region']==c['region'])
            if c['arm']=='HERO' and h.get('changed'):
                root=regions[c['region']];contour=next(x for x in first['candidates'] if x['arm']=='CONTOUR' and x['region']==c['region'] and x['variant']==c['variant'])
                params=turned_parameters(root,contour['parameters'],h['direction_after']);p=out/('region_%02d'%c['region'])/('HERO_R2_%02d'%c['variant'])/'RECEIPT.json'
                corrected=read(p) if p.exists() else generate(i,p1,root,ev,windows(ev,p1,[root]),'HERO',c['variant'],parameters=params,round_n=2)
                corrected['parameters']=params;new.append(corrected)
            else:
                if c['arm']=='BODY' and c['status']=='GENERATED' and not finite_number(c['local014']['after_px']):
                    c['depth014']=body_depth_score(fit,p1,dict(np.load(c['candidate_path'])),anchors)
                    save(Path(c['candidate_path']).parent/'RECEIPT.json',c)
                new.append(c)
        first['candidates']=new;first['engineering_corrected014']=True;first['engineering_correction']=dict(fixed_original_chart_rotation=needs_hero,null_contour_depth_only_comparison=needs_depth,previous_receipt=str(history/'FIRST.json'),GT_read=False)
        save(out/'FIRST.json',first);audits.append(dict(index=i,**first['engineering_correction']))
        print('014_CANDIDATE_ENGINEERING_REPAIR',i,needs_hero,needs_depth,flush=True)
    save(T/'evidence/CANDIDATE_ENGINEERING_REPAIR.json',dict(status='PASS',rows=audits,GT_read=False,original_body_and_contour_geometries_unchanged=True,
        policy='HERO effective final budget still same three matched variants; old chart-switch geometries retained as invalid diagnostics, never ranked against corrected variants'))
if __name__=='__main__':repair_candidates()
