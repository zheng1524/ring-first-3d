"""All FIT evidence, localized through connected material-surface distances."""
from context014 import *
from scipy.spatial import cKDTree
from objective008 import solve_consensus
from search008 import _normals
from sweep007 import one_ring_patch,boundary_loop,_legacy_jacobian
from hero012 import trusted_anchor_rows
import cv2

def prepare(i):
    result,receipt=source(i);item,data,original,p0,p1,upstream,pnative=result
    out=folder(i);out.mkdir(parents=True,exist_ok=True)
    ledger=read(oldfolder(i)/'FRAMES.json');ledger_rows,by=identity_ledger(ledger['rows'])
    frames=[]
    for f in original['frames']:
        assert f['role']=='FIT'
        f=dict(f);r=by[(f['case'],f['id'])]
        for k in ['RGB','Mask','camera']:
            path=r[k] if k!='camera' else r['camera_path']
            assert sha(path)==r[k+'_sha256']
        cp=Path(r['R1_DXY_algorithm_record']).parent/'CURVES.npz'
        for row in read(cp.parent/'COMPLETE.json')['files']:assert sha(row['path'])==row['sha256']
        curves=dict(np.load(cp));f['P_full']=curves.get('P',np.empty((0,2)));f['source014']=r
        r.update(selected014=True,actual_2D014=True,eligible014=True,P_count=len(f['P_full']),Q_count=len(curves.get('Q',[])),curves_path=str(cp),curves_sha256=sha(cp))
        frames.append(f)
    ids={(f['case'],f['id']) for f in frames}
    assert len(ids)==receipt['FIT_N']
    assert len({f['source014']['original_frame_ID'] for f in frames})==len(frames)
    for r in ledger_rows:
        if (r['video'],r.get('frame_id')) not in ids:r.update(selected014=False,actual_2D014=False)
    fit=dict(original,body=p1,frames=frames)
    ev=growth.evidence_for(fit,p1)
    bins={uid:b['bin'] for b in ev.bins for uid in b['views']}
    for f in frames:f['source014']['bin014']=bins[f['case']+'/'+f['id']]
    anchors=ENV['select_anchors'](ENV['RawDomain'](fit))
    save(out/'SOURCE.json',receipt);save(out/'FRAMES.json',dict(rows=ledger_rows,original_FIT_N=len(frames),HOLDOUT_N=receipt['HOLDOUT_N'],selection='ALL_ORIGINAL_FIT; no same-bin pruning'))
    return item,data,fit,p0,p1,receipt,ev,anchors

def locate(fit,p1,ev,anchors):
    from context005 import scene,cast
    V=p1['V'];F=p1['F'];N=_normals(V,F);jac=_legacy_jacobian();rows=[];frames=[]
    views={v['id']:v for g in ev.gates for v in g.views};ff={f['case']+'/'+f['id']:f for f in fit['frames']}
    bins={uid:b['bin'] for b in ev.bins for uid in b['views']}
    for uid,a in ev.base.items():
        v=views[uid];f=ff[uid];p=a['pairs'];hh,ww=a['target'].shape;h,w=cv2.imread(f['Mask'],0).shape
        P=np.asarray(f['P_full'])*[ww/w,hh/h]+[(ww/w-1)/2,(hh/h-1)/2]
        pd=cKDTree(P).query(p['target_uv'])[0] if len(P) else np.full(len(p['face']),np.inf)
        counts={'missing_P':0,'excess_background':0}
        for j in range(len(p['face'])):
            face=int(p['face'][j]);bar=np.asarray(p['bary'][j]);dist=float(p['distance'][j])
            if face<0 or face>=len(F) or not np.isfinite(bar).all() or dist<1.:continue
            target=np.rint(p['target_uv'][j]).astype(int);src=np.rint(p['source_uv'][j]).astype(int)
            inside=lambda q:0<=q[0]<ww and 0<=q[1]<hh
            missing=int(p['direction'][j])==1 and pd[j]<=2 and inside(target) and bool(a['R_plus'][target[1],target[0]])
            excess=int(p['direction'][j])==0 and inside(src) and bool(a['R_minus'][src[1],src[0]])
            if not missing and not excess:continue
            X=bar@V[F[face]];vertex=int(F[face][np.argmax(bar)]);kind='missing_P' if missing else 'excess_background';counts[kind]+=1
            rows.append(dict(view=uid,video=v['video'],bin=bins[uid],vertex=vertex,face=face,bary=bar.tolist(),point_mm=X.tolist(),
                J=jac(X,v['K'],v['C']).tolist(),residual=(p['target_uv'][j]-p['source_uv'][j]).tolist(),kind=kind,distance_px=dist,
                source_uv=p['source_uv'][j].tolist(),target_uv=p['target_uv'][j].tolist(),DXY_original=f['source014']['dxy']))
        frames.append(dict(id=uid,video=v['video'],bin=bins[uid],P_N=len(P),Q_N=f['source014']['Q_count'],
            missing_P_rows=counts['missing_P'],excess_rows=counts['excess_background'],missing_pixels=int(a['R_plus'].sum()),excess_pixels=int(a['R_minus'].sum()),unknown_pixels=int(a['unknown'].sum()),depth_source_N=sum(s['meta']['case']==v['video'] for s in fit['sources'])))
    # Existing 007 quality filter, original rays, visible material hit; depth can seed a body patch even with no P.
    ss=scene(V,p1['F_solid']);depthrows=[]
    for row in trusted_anchor_rows(anchors):
        s=fit['sources'][row['source_index']];ray=s['rays'][row['sample_index']:row['sample_index']+1];z,face=cast(ss,ray);fi=int(face[0])
        if not np.isfinite(z[0]) or fi<0 or fi>=len(F):continue
        difference=float(row['corrected_axial_Z']-z[0]);vertex=int(F[fi][0])
        depthrows.append(dict(vertex=vertex,face=fi,source_id=row['source_id'],source_index=row['source_index'],native_pixel_id=row['native_pixel_id'],quality=row['quality'],delta_axial_mm=difference,video=row['video'],world=row['world']))
    seed=set(r['vertex'] for r in rows)|set(r['vertex'] for r in depthrows if abs(r['delta_axial_mm'])>=.15)
    edges=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]);radius=float(np.clip(3*np.median(np.linalg.norm(V[edges[:,0]]-V[edges[:,1]],axis=1)),.6,2.))
    candidates=[]
    for vertex in sorted(seed):
        distance=geodesic_distances(V,F,vertex);local=[r for r in rows if distance[r['vertex']]<=radius];dr=[r for r in depthrows if distance[r['vertex']]<=radius]
        missing=[r for r in local if r['kind']=='missing_P'];support=sorted({r['view'] for r in missing})
        allsupport=sorted({r['view'] for r in local});axes=[]
        for uid in support:
            a=views[uid]['C'][:3,3]-V[vertex];axes.append(a/np.linalg.norm(a))
        parallax=max([np.degrees(np.arccos(np.clip(a@b,-1,1))) for a in axes for b in axes] or [0.])
        pairs=[]
        for uid in support:
            rr=[r for r in missing if r['view']==uid];pairs.append(dict(view=uid,video=rr[0]['video'],bin=rr[0]['bin'],J=np.mean([r['J'] for r in rr],0),r=np.mean([r['residual'] for r in rr],0)))
        weights=[]
        for r in pairs:
            nv=len({q['video'] for q in pairs});nb=len({q['bin'] for q in pairs if q['video']==r['video']});nf=sum(q['video']==r['video'] and q['bin']==r['bin'] for q in pairs);weights.append(1/(nv*nb*nf))
        c=solve_consensus([r['J']*np.sqrt(w) for r,w in zip(pairs,weights)],[r['r']*np.sqrt(w) for r,w in zip(pairs,weights)])
        delta=np.asarray(c['delta']);outward=delta@N[vertex]>0
        direction=delta+.25*N[vertex]
        if direction@N[vertex]<=0:direction=N[vertex].copy()
        direction/=max(np.linalg.norm(direction),1e-12)
        try:patch=one_ring_patch(p1,vertex);loop=boundary_loop(F,patch)
        except ValueError:continue
        multiview=len(support)>=2 and parallax>=3.
        quality=(multiview,len({(r['video'],r['bin']) for r in missing}),len(support),len(missing),len(local),len(dr))
        candidates.append(dict(vertex=vertex,patch=np.asarray(patch).tolist(),root_mm=V[loop].mean(0).tolist(),direction=direction.tolist(),displacement_mm=delta.tolist(),
            support_views=support,support_videos=sorted({r['video'] for r in missing}),support_rows_N=len(missing),all_support_views=allsupport,
            geodesic_radius_mm=radius,region_vertex_ids=np.flatnonzero(distance<=radius).tolist(),region_weights=np.where(distance<=radius,np.exp(-2*(distance/radius)**2),0).tolist(),
            multiview_supported=multiview,outward_supported=bool(outward),parallax_deg=float(parallax),direction_solve=c,
            direction_status='IDENTIFIABLE_LOCAL_LINEAR' if multiview and c['singular_ratio']>=.03 and c['relative_residual']<=.7 else 'PERSISTENT_GAP_DIRECTION_UNDETERMINED' if len(support)>=2 else 'NO_CROSS_VIEW_MISSING_P_SUPPORT',
            missing_rows_N=len(missing),excess_rows_N=sum(r['kind']=='excess_background' for r in local),depth_N=len(dr),
            depth_axial_median_mm=float(np.median([r['delta_axial_mm'] for r in dr])) if dr else float('nan'),quality=quality))
    candidates.sort(key=lambda r:r['quality'],reverse=True);distinct=[]
    for r in candidates:
        if any(r['vertex'] in old['region_vertex_ids'] for old in distinct):continue
        r['index']=len(distinct);r['width']=growth.transverse_width(r,ev);distinct.append(r)
    chosen=distinct[:2]
    audit=dict(raw_seed_N=len(seed),connected_region_N=len(distinct),multiview_region_N=sum(r['multiview_supported'] for r in distinct),selected_region_N=len(chosen),
        body_only_region_N=sum(not r['multiview_supported'] for r in distinct),geodesic_radius_mm=radius,all_regions=[{k:v for k,v in r.items() if k not in ('region_weights','region_vertex_ids')} for r in distinct],depth_rows=depthrows,
        root_definition='connected material surface geodesic neighborhood; >=2 distinct FIT and >=3deg actual ray parallax',GT_read=False)
    return chosen,audit,rows,frames

def windows(ev,p1,regions):
    from contracts013 import clipped_box
    result={}
    for g in ev.gates:
        for v in g.views:
            h,w=v['labels'].shape;mask=np.zeros((h,w),bool)
            for r in regions:
                X=np.asarray(r['root_mm']);length=float(np.clip(np.linalg.norm(r['displacement_mm']),1.,3.))
                # Envelope fixed before candidate ranking, includes all allowed turns and body displacements.
                pts=np.r_[p1['V'][r['region_vertex_ids']],(X+np.array([[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]])*(length+2.))]
                q=(pts-v['C'][:3,3])@v['C'][:3,:3];q=q[q[:,2]>0]
                if not len(q):continue
                uv=q@v['K'].T;uv=uv[:,:2]/uv[:,2:];box=clipped_box(np.floor(uv.min(0)-4).astype(int),np.ceil(uv.max(0)+5).astype(int),(h,w))
                if box is not None:x0,y0,x1,y1=box;mask[y0:y1,x0:x1]=True
            result[v['id']]=mask
    return result

def score(ev,body,roi):
    from contracts013 import local_residual
    maps=ev._rebuild(body);rows=[];bins={uid:b['bin'] for b in ev.bins for uid in b['views']}
    for uid,a in maps.items():
        b=ev.base[uid];known=~a['unknown'];r=dict(id=uid,video=a['stats']['video'],bin=bins[uid],
            before_px=local_residual(b['predicted'],b['target'],roi[uid],known),after_px=local_residual(a['predicted'],a['target'],roi[uid],known),
            **window_changes(b['predicted'],a['predicted'],a['target'],known,roi[uid]))
        r['net_px']=r['filled_polyp_px']+r['removed_background_px']-r['new_background_px']-r['lost_polyp_px'];rows.append(r)
    fixed=[r for r in rows if np.isfinite(r['before_px'])]
    return dict(before_px=balanced_mean(fixed,'before_px'),after_px=balanced_mean(fixed,'after_px'),net_px=balanced_mean(rows,'net_px'),rows=rows,domain=ev.domain)
