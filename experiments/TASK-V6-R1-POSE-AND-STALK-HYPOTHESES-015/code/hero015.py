"""Same native observations for every coarse mesh; compare the first visible surface."""
from context015 import *
from context005 import scene,cast,rays
from hero012 import trusted_anchor_rows,admitted_source_degrees,local_native_gradient,native_depth,relative_gradient_score,candidate_overlap
from collections import defaultdict
import cv2

def compare_batch(fit,p1,candidates,anchors):
    good=[c for c in candidates if c['status']=='GENERATED'];body=[p1]+[dict(np.load(c['candidate_path'])) for c in good];meshes=[scene(b['V'],b['F_solid']) for b in body]
    mappings=[set()]+[set(read(c['mapping_path']).get('new_material_face_ids',[])) for c in good];trusted=trusted_anchor_rows(anchors);degrees=admitted_source_degrees(trusted);by=defaultdict(list)
    for r in trusted:by[int(r['source_index'])].append(r)
    per=[[] for _ in body];source_records=[];gradient_samples=[[] for _ in body];allcentral=[[] for _ in body]
    for si,rr in sorted(by.items()):
        s=fit['sources'][si];video=s['meta']['case'];ring=scene(fit['video_cads'][video]['V'],fit['video_cads'][video]['F']);ids=np.array([r['sample_index'] for r in rr],int);uv=s['uv'][ids];ray=s['rays'][ids];rz,_=cast(ring,ray);obs=np.array([r['corrected_axial_Z'] for r in rr]);valid=np.isfinite(obs)&(obs>0)&(obs<rz-.05)
        hit=[cast(sc,ray) for sc in meshes];z=np.array([x[0] for x in hit]);fid=np.array([x[1] for x in hit]);changed=np.zeros(len(rr),bool)
        for j in range(1,len(body)):
            delta=np.zeros(len(rr));np.subtract(z[j],z[0],out=delta,where=np.isfinite(z[j])&np.isfinite(z[0]));changed|=(np.abs(delta)>.03)|(~np.isfinite(z[0])&np.isfinite(z[j]));changed|=np.isin(fid[j],list(mappings[j]))
        selected=np.flatnonzero(valid&changed)
        if not len(selected):continue
        # Native pixel locations fixed by union of all hypotheses, before any contour or depth winner.
        if len(selected)>32:selected=selected[diverse_points(uv[selected],32)]
        center=uv[selected].mean(0);axis=np.linalg.svd(uv[selected]-center,full_matrices=False)[2][0] if len(selected)>1 else np.array([1.,0.]);axis*=1 if axis[np.argmax(abs(axis))]>=0 else -1
        depth=native_depth(s['meta']['source']['native_depth']);gradient=[];qualified=[]
        for k in selected:
            grad=local_native_gradient(depth,uv[k],axis)
            if grad['status']=='TRUSTED_LOCAL_PLANE':qualified.append(int(k));gradient.append(grad['slope_mm_per_px'])
        if not qualified:continue
        selected=np.asarray(qualified);observed=obs[selected];nuv=uv[selected,None,:]+np.array([-2.,2.])[None,:,None]*axis[None,None,:];nray=rays(nuv.reshape(-1,2),s['K'],s['C']);nring=cast(ring,nray)[0].reshape(-1,2);grad=np.asarray(gradient)
        source_id=rr[0]['source_id'];parents=rr[0]['parent_ids'];degree=degrees[si];source_record=dict(source_id=source_id,video=video,raw_target=s['meta']['raw_target'],parent_ids=parents,source_index=si,N=len(selected),spatial_span_px=float(np.ptp(uv[selected]@axis)) if len(selected)>1 else 0.,axis_uv=axis,native_depth_path=s['meta']['source']['native_depth'],native_depth_sha256=sha(s['meta']['source']['native_depth']),correlated_source_degree=degree,independence='Not used to propose directions; all FIT silhouettes used for proposals. Shared HERO parent sets explicitly retained.')
        source_records.append(source_record)
        all_neighbor=[cast(sc,nray) for sc in meshes]
        all_pred=z[:,selected].copy()
        all_pred[(all_pred<=0)|~np.isfinite(all_pred)|(all_pred>=rz[selected][None]-.05)]=np.nan
        all_slopes=[]
        for nz,nf in all_neighbor:
            nz=nz.reshape(-1,2);ok=np.isfinite(nz).all(1)&(nz>0).all(1)&(nz<nring-.05).all(1)
            slope=np.full(len(selected),np.nan);slope[ok]=(nz[ok,1]-nz[ok,0])/4;all_slopes.append(slope)
        absolute_errors=common_depth_errors(observed,all_pred)
        relative_errors=common_depth_errors(10*grad,10*np.asarray(all_slopes))
        for j,sc in enumerate(meshes):
            ndepth,nface=all_neighbor[j];ndepth=ndepth.reshape(-1,2);nface=nface.reshape(-1,2);pred=z[j,selected].copy();bad=(pred<=0)|~np.isfinite(pred)|(pred>=rz[selected]-.05);pred[bad]=np.nan
            okneigh=np.isfinite(ndepth).all(1)&(ndepth>0).all(1)&(ndepth<nring-.05).all(1)
            slope=np.asarray(all_slopes[j]);relative=relative_errors[j]
            abs_loss=float(np.mean(absolute_errors[j]));rel_loss=float(np.mean(relative));loss=.5*abs_loss+.5*rel_loss
            types=['NEW_STALK' if int(fid[j,k]) in mappings[j] else 'BODY_FIRST' if int(fid[j,k])<len(body[j]['F']) else 'INFERRED_CAP' for k in selected]
            detail=[]
            for n,k in enumerate(selected):
                row=dict(source_id=source_id,video=video,native_pixel_id=rr[k]['native_pixel_id'],uv=uv[k],observed_mm=float(obs[k]),predicted_mm=float(pred[n]),observed_slope_mm_per_px=float(grad[n]),predicted_slope_mm_per_px=float(slope[n]),first_surface=types[n],neighbor_first_surfaces=['NEW_STALK' if int(f) in mappings[j] else 'BODY_FIRST' for f in nface[n]],coverage_valid=bool(not bad[n] and okneigh[n]))
                detail.append(row)
                for offset in (-2.,2.):gradient_samples[j].append(dict(source_id=source_id,video=video,axis_px=offset,observed_mm=float(obs[k]+offset*grad[n]),candidate_mm=float(pred[n]+offset*slope[n]) if okneigh[n] else float('nan'),quality=float(rr[k]['quality']),parent_ids=parents,correlated_source_degree=degree))
            per[j].append(dict(source_id=source_id,video=video,loss_mm=loss,absolute_mm=abs_loss,relative_per_10px_mm=rel_loss,fixed_N=len(selected),missing_N=int(bad.sum()),neighbor_missing_N=int((~okneigh).sum()),new_stalk_first_N=types.count('NEW_STALK'),body_first_N=types.count('BODY_FIRST'),weight=1/degree,pixels=detail))
    outcomes=[]
    for j in range(len(body)):
        rows=per[j];videos=sorted({r['video'] for r in rows});loss=float(np.mean([np.average([r['loss_mm'] for r in rows if r['video']==v],weights=[r['weight'] for r in rows if r['video']==v]) for v in videos])) if rows else float('nan');g=relative_gradient_score(gradient_samples[j])
        outcomes.append(dict(status=g['status'],loss_mm=loss,fixed_pixel_N=sum(r['fixed_N'] for r in rows),new_stalk_first_N=sum(r['new_stalk_first_N'] for r in rows),body_first_N=sum(r['body_first_N'] for r in rows),missing_N=sum(r['missing_N']+r['neighbor_missing_N'] for r in rows),sources=rows,relative_gradient_guard=g))
    # A source-local PCA axis differs across positions. Its raw cross-source slope guard
    # is diagnostic only, not a valid cross-source conflict test. Reuse the original
    # 012 test along each actual candidate root-to-tip direction for that purpose.
    for c,b in zip(good,body[1:]):
        control=c.get('generator_control_mm')
        c['direction_overlap']=candidate_overlap(fit,b,read(c['mapping_path']),np.asarray(control),anchors) if control is not None else dict(status='BODY_FIRST_DEPTH_ONLY',effective_source_N=0)
    meaningful=[x['loss_mm'] for x in outcomes if np.isfinite(x['loss_mm'])];discrimination=float(np.ptp(meaningful)) if meaningful else 0.
    conflict=any(c['direction_overlap']['status']=='CONFLICTING_HERO_SOURCES' for c in good)
    axial=sum(c['direction_overlap']['status']=='TRUSTED_LOCAL_GRADIENT' for c in good)
    status='CONFLICTING_HERO_SOURCES' if conflict else ('DIRECTION_DISCRIMINATING' if axial>=2 else 'FIRST_HIT_DISCRIMINATING') if len(source_records)>=2 and sum(s['N'] for s in source_records)>=4 and discrimination>=.05 else 'DEPTH_NOT_DISCRIMINATING' if source_records else 'DEPTH_NOT_EVALUABLE'
    for c,o in zip(good,outcomes[1:]):
        a=c['local']['after_px'];c['rank_contour']=float(a)*640/192 if a is not None and np.isfinite(a) else 0.
        c['HERO']=o;c['rank_hero']=c['rank_contour']+(o['loss_mm']/.30 if status in ('DIRECTION_DISCRIMINATING','FIRST_HIT_DISCRIMINATING') else 0.)
    contour=sorted(good,key=lambda c:(c['rank_contour'],c['id']));hero=sorted(good,key=lambda c:(c['rank_hero'],c['id']))
    components=[set([j]) for j in range(len(source_records))]
    for j,a in enumerate(source_records):
        for k,b in enumerate(source_records[:j]):
            if a['video']==b['video'] and set(a['parent_ids'])&set(b['parent_ids']):
                aa=next(g for g in components if j in g);bb=next(g for g in components if k in g)
                if aa is not bb:aa.update(bb);components.remove(bb)
    return dict(disjoint_parent_groups_N=len(components),parent_groups=[[source_records[j]['source_id'] for j in sorted(g)] for g in components],version=2,status=status,axial_profile_trusted_candidate_N=axial,sources=source_records,P1=outcomes[0],loss_spread_mm=discrimination,contour_order=[c['id'] for c in contour],hero_order=[c['id'] for c in hero],top_changed=bool(contour and hero and contour[0]['id']!=hero[0]['id']),order_changed=[c['id'] for c in contour]!=[c['id'] for c in hero],weight='1 native-pixel-equivalent per 0.30 mm combined absolute/relative error; 50% each; source correlation and equal video weighting',fixed_denominator='Same union-impact native pixels and fixed source-local principal direction for all hypotheses, before ranking; missing candidate coverage gets per-pixel worst finite competitor error +0.30mm, never dropped; penalty fixed before ranking',independence='HERO not used for root/axis generation. All FIT silhouettes are proposal constraints; no independent FIT claim. Different first-hit faces are retained; BODY_FIRST depth is not credited to a hidden stalk.')
