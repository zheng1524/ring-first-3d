"""Read-only geometric diagnostics after all coarse results, before prediction freeze."""
from context014 import *
from regions014 import prepare,windows
from context005 import project

def audit(i):
    out=folder(i)
    if (out/'DIRECTION_AUDIT.json').exists():return
    first=read(out/'FIRST.json');item,data,fit,p0,p1,receipt,ev,anchors=prepare(i)
    regions=read(out/'REGIONS.json')['regions'];frames={f['case']+'/'+f['id']:f for f in fit['frames']};views={v['id']:v for g in ev.gates for v in g.views}
    rows=[];hero_pairs=[]
    for r in regions:
        candidates=[x for x in first['candidates'] if x['region']==r['index'] and x['status']=='GENERATED'];roi=windows(ev,p1,[r]);maps={}
        for c in candidates:
            if c.get('alias_of'):continue
            body=dict(np.load(c['candidate_path']));maps[(c['arm'],c['variant'])]=ev._rebuild(body)
        contenders=[c for c in candidates if c['arm'] in ('CONTOUR','HERO') and not c.get('alias_of')]
        for uid,v in views.items():
            localmask=roi[uid];pixels=[]
            for aidx,a in enumerate(contenders):
                for b in contenders[:aidx]:
                    ma=maps[(a['arm'],a['variant'])][uid];mb=maps[(b['arm'],b['variant'])][uid]
                    difference=int(((ma['predicted']^mb['predicted'])&localmask&~ma['unknown']).sum())
                    pixels.append(dict(a=a['arm']+str(a['variant']),b=b['arm']+str(b['variant']),disagreement_px=difference))
            root,_=project(np.asarray(r['root_mm'])[None],v['K'],v['C']);center=np.rint(root[0]).astype(int);h,w=v['labels'].shape
            visible=bool(0<=center[0]<w and 0<=center[1]<h and not ev.base[uid]['unknown'][center[1],center[0]])
            # Actual front-facing material correspondences, not center projection alone, establish local visibility.
            p=ev.base[uid]['pairs'];fid=p['face'];valid=(fid>=0)&(fid<len(p1['F']));vertices=np.full(len(fid),-1,int)
            vertices[valid]=p1['F'][fid[valid],np.argmax(p['bary'][valid],axis=1)]
            material_visible=int(np.isin(vertices,r['region_vertex_ids']).sum())
            rows.append(dict(region=r['index'],id=uid,raw_frame=frames[uid]['source014']['raw_frame'],root_known_pixel=visible,visible_material_correspondence_N=material_visible,
                max_disagreement_px=max([p['disagreement_px'] for p in pixels] or [0]),pairs=pixels))
        h=next(x for x in first['HERO'] if x['region']==r['index'])
        if h.get('changed'):
            used={(s['video'],int(s['raw_target'])) for s in h['sources']}
            for c in [x for x in candidates if x['arm']=='CONTOUR']:
                a=next((x for x in candidates if x['arm']=='HERO' and x['variant']==c['variant']),None)
                if not a or a['status']!='GENERATED':continue
                ca=np.asarray(np.load(Path(c['candidate_path']).parent/'SWEEP.npz')['control']);cb=np.asarray(np.load(Path(a['candidate_path']).parent/'SWEEP.npz')['control'])
                by={x['id']:x for x in a['local014']['rows']};pairs=[]
                for x in c['local014']['rows']:
                    uid=x['id'];other=(frames[uid]['case'],frames[uid]['source014']['raw_frame']) not in used
                    vis=next(z['visible_material_correspondence_N'] for z in rows if z['region']==r['index'] and z['id']==uid)>0
                    pairs.append(dict(id=uid,other_than_HERO_reference=other,local_visible=vis,contour_px=x['after_px'],HERO_px=by[uid]['after_px'],delta_px=by[uid]['after_px']-x['after_px']))
                hero_pairs.append(dict(region=r['index'],variant=c['variant'],before_control_mm=ca,after_control_mm=cb,midpoint_change_mm=float(np.linalg.norm(cb[len(cb)//2]-ca[len(ca)//2])),endpoint_change_mm=float(np.linalg.norm(cb[-1]-ca[-1])),
                    angle_deg=h['angle_deg'],FIT_rows=pairs,source_refs=h['sources'],interpretation='matched width/length/variant and sweep budget; relative surface slope is soft cue'))
    save(out/'DIRECTION_AUDIT.json',dict(rows=rows,HERO_matched_pairs=hero_pairs,selection_frame_used=False,diagnostics_only=True,GT_read=False))
    print('014_DIRECTION_AUDIT',i,'paired_HERO',len(hero_pairs),flush=True)
