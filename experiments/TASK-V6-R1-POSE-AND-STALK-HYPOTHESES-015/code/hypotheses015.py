"""Scale-bounded ray-depth endpoints with connected roots across the material surface."""
from context015 import *
from regions014 import score
from contracts014 import balanced_mean
from sweep007 import one_ring_patch,boundary_loop
from search008 import _normals
from context005 import rays,scene,cast
from ring_first_3d.synthetic.raster import ray_map
import model012,traceback

_original_parameters=model012.generator_parameters
_original_initializer=model012.initialize_model

def neutral_initializer(parent,seed,start):
    # Original initializer only supplies topology/radii. model012 then writes every control
    # to the requested target direction, including inward/side/back hypotheses.
    tri=parent['V'][parent['F'][seed['patch']]]
    normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]).sum(0)
    normal/=np.linalg.norm(normal)
    return _original_initializer(parent,dict(seed,delta_mm=normal.copy()),start)
model012.initialize_model=neutral_initializer

def scaled_parameters(parent,root,parameters):
    # Adapt only the obsolete absolute length bound; generator, controls, radii and union remain original.
    limit=float(root.get('scale_length_limit_mm',6.));length=float(parameters['length_mm'])
    if not .2<=length<=limit:raise ValueError('SCALE_LENGTH_BOUND')
    patch,d,e,length_clipped,bend,axes=_original_parameters(parent,root,dict(parameters,length_mm=min(length,6.)))
    return patch,d,e,length,bend,axes
model012.generator_parameters=scaled_parameters

def full_windows(ev):return {uid:np.ones(a['target'].shape,bool) for uid,a in ev.base.items()}
def view_weights(ev):
    result={};videos={b['video'] for b in ev.bins}
    for b in ev.bins:
        for uid in b['views']:result[uid]=1/(len(videos)*sum(x['video']==b['video'] for x in ev.bins)*len(b['views']))
    return result

def proposal_pool(p1,ev,correspondences):
    views={v['id']:v for g in ev.gates for v in g.views};weight=view_weights(ev);V=p1['V'];F=p1['F'];normals=_normals(V,F);scale=float(np.linalg.norm(np.ptp(V,axis=0)))
    cap=set(np.unique(p1['F_solid'][np.asarray(p1['inferred_base_faces'],bool)]));valid=np.array([v for v in range(len(V)) if v not in cap]);spatial=[int(valid[j]) for j in diverse_points(V[valid],24)]
    missing=[r for r in correspondences if r['kind']=='missing_P'];chosen=[]
    # Each FIT contributes before any global region ranking; DXY origin is retained, not a cap on admission.
    for uid in sorted({r['view'] for r in missing}):
        rr=[r for r in missing if r['view']==uid];ids=diverse_points(np.asarray([r['target_uv'] for r in rr]),2)
        chosen.extend(rr[j] for j in ids)
    # Spatial pool includes former visible roots explicitly, but every side/back seed stays eligible.
    visible=list(dict.fromkeys(int(r['vertex']) for r in chosen));vertices=list(dict.fromkeys(spatial+visible))
    roots=[];excluded=[]
    for vertex in vertices:
        try:
            patch=one_ring_patch(p1,vertex);loop=boundary_loop(F,patch)
            if np.asarray(p1['inferred_base_faces'])[patch].any():raise ValueError('INFERRED_BASE_PATCH')
            roots.append(dict(vertex=vertex,patch=np.asarray(patch).tolist(),root_mm=V[loop].mean(0).tolist(),normal=normals[vertex].tolist()))
        except ValueError as e:excluded.append(dict(vertex=vertex,reason=str(e)))
    endpoints=[]
    for r in chosen:
        v=views[r['view']];X=np.asarray(r['point_mm']);z=float(((X-v['C'][:3,3])@v['C'][:3,:3])[2]);ray=rays(np.asarray(r['target_uv'])[None],v['K'],v['C'])[0]
        for fraction in (-.4,-.2,0.,.2,.4):
            depth=z+fraction*scale
            if depth<=0:continue
            endpoints.append(dict(point=(ray[:3]+depth*ray[3:]),view=r['view'],depth_fraction=fraction,ray_depth_mm=depth,old_vertex=r['vertex']))
    if not endpoints:return [],dict(scale_mm=scale,root_pool=roots,root_exclusions=excluded,ray_N=0,proposals=[])
    proposals=[];allpoints=[]
    for root_id,r in enumerate(roots):
        root=np.asarray(r['root_mm'])
        for e in endpoints:
            length=float(np.linalg.norm(e['point']-root))
            if not .2<=length<=1.25*scale:continue
            delta=(e['point']-root)/length
            # Sample exposed portion of centerline as a diagnostic only; full meshes decide later.
            samples=root[None]+np.linspace(.15,1,8)[:,None]*(e['point']-root)[None]
            proposals.append(dict(root_id=root_id,endpoint=e['point'].tolist(),support_view=e['view'],depth_fraction=e['depth_fraction'],ray_depth_mm=e['ray_depth_mm'],length_mm=length,direction=delta.tolist(),normal_dot=float(delta@np.asarray(r['normal'])),old_visible_vertex=e['old_vertex']))
            allpoints.append(samples)
    points=np.concatenate(allpoints) if allpoints else np.empty((0,3));benefit=np.zeros(len(proposals));harm=benefit.copy();view_rows=[[] for _ in proposals]
    for uid,v in views.items():
        uv=project_world(points,v['K'],v['C']);z=((points-v['C'][:3,3])@v['C'][:3,:3])[:,2];h,w=v['labels'].shape;xy=np.rint(uv).astype(int);ok=(xy[:,0]>=0)&(xy[:,0]<w)&(xy[:,1]>=0)&(xy[:,1]<h)&(z>0)
        x=np.clip(xy[:,0],0,w-1);y=np.clip(xy[:,1],0,h-1);base=ev.base[uid];g=next(g for g in ev.gates if uid in g.ringz)
        # Cast original surface at the exact diagnostic rays, not only its silhouette.
        zz,_=cast(scene(p1['V'],p1['F_solid']),rays(uv,v['K'],v['C']));ring=g.ringz[uid][y,x]
        cls=visibility_class(z,zz,ring,base['predicted'][y,x],base['target'][y,x],~base['unknown'][y,x]&ok).reshape(-1,8)
        plus=(cls=='EXPOSED_POLYP').sum(1);minus=(cls=='EXPOSED_BACKGROUND').sum(1);benefit+=weight[uid]*plus;harm+=weight[uid]*minus
        for j in range(len(proposals)):view_rows[j].append(dict(id=uid,fill_samples=int(plus[j]),background_samples=int(minus[j]),occluded_samples=int(np.isin(cls[j],['OCCLUDED_BODY','OCCLUDED_RING']).sum())))
    for j,r in enumerate(proposals):r.update(proxy_fill=float(benefit[j]),proxy_background=float(harm[j]),proxy_score=float(benefit[j]-2*harm[j]),views=view_rows[j])
    eligible=[r for r in proposals if r['proxy_fill']>0]
    # Budget reserves spatially distinct roots, then length/depth alternatives. No normal-angle or visible-root gate.
    bestby={}
    for r in sorted(eligible,key=lambda r:r['proxy_score'],reverse=True):bestby.setdefault(r['root_id'],r)
    ids=list(bestby);centers=np.array([roots[k]['root_mm'] for k in ids]);selected=[]
    if ids:
        first=max(range(len(ids)),key=lambda j:bestby[ids[j]]['proxy_score'])
        selected=[bestby[ids[j]] for j in diverse_points(centers,12,first)]
    for r in sorted(eligible,key=lambda r:r['proxy_score'],reverse=True):
        if len(selected)>=18:break
        if any(r is s for s in selected):continue
        if any(r['root_id']==s['root_id'] and abs(r['length_mm']-s['length_mm'])<.12*scale and np.dot(r['direction'],s['direction'])>.95 for s in selected):continue
        selected.append(r)
    for j,r in enumerate(selected):
        root=dict(roots[r['root_id']],index=j,direction=r['direction'],displacement_mm=(np.asarray(r['endpoint'])-roots[r['root_id']]['root_mm']).tolist(),support_views=[r['support_view']],scale_length_limit_mm=1.25*scale)
        root['width']=growth.transverse_width(root,ev);r['root']=root
        v=views[r['support_view']];uv=project_world(np.asarray(root['root_mm'])[None],v['K'],v['C']);ray=rays(uv,v['K'],v['C']);zroot=float(((np.asarray(root['root_mm'])-v['C'][:3,3])@v['C'][:3,:3])[2]);zbody=float(cast(scene(p1['V'],p1['F_solid']),ray)[0][0]);r['root_depth_mm']=zroot;r['support_first_body_depth_mm']=zbody;r['root_hidden_from_support']=bool(zbody<zroot-.05)
    return selected,dict(scale_mm=scale,length_limit_mm=1.25*scale,depth_fractions=[-.4,-.2,0,.2,.4],root_pool=roots,root_exclusions=excluded,ray_N=len(chosen),endpoint_N=len(endpoints),proposal_N=len(proposals),positive_proxy_N=len(eligible),selected_N=len(selected),proposals=proposals,criterion='Point samples are geometry diagnostics only; compatibility across all FIT before exact geometry. Reserve 12 spatial roots +6 length/depth alternatives; no visible-root/front-two/normal-angle restriction.')

def visibility(ev,p1,body,mapping,sweep_path=None):
    maps=ev._rebuild(body);rows=[];new=np.asarray(mapping.get('new_material_face_ids',[]),int)
    tube=dict(np.load(sweep_path)) if sweep_path and Path(sweep_path).exists() else None
    for g in ev.gates:
        for v in g.views:
            uid=v['id'];a=maps[uid];b=ev.base[uid];added=a['predicted']&~b['predicted'];known=~a['unknown'];nf=np.isin(a['visible_face'],new)&a['predicted']
            counts=dict(exposed_fill_px=int((added&a['target']&known).sum()),exposed_background_px=int((added&~a['target']&known).sum()),inside_visible_new_px=int((nf&b['predicted']&known).sum()),unknown_new_px=int((nf&~known).sum()))
            if tube is not None:
                z=ray_map(tube['V'],tube['F'],v['K'],v['C'],v['labels'].shape)['z'];bz=ray_map(p1['V'],p1['F_solid'],v['K'],v['C'],v['labels'].shape)['z']
                cls=visibility_class(z,bz,g.ringz[uid],b['predicted'],a['target'],known)
                counts.update(occluded_body_px=int((cls=='OCCLUDED_BODY').sum()),occluded_ring_px=int((cls=='OCCLUDED_RING').sum()))
            rows.append(dict(id=uid,**counts))
    return rows

def first(i):
    mutable();out=folder(i)
    if (out/'FIRST.json').exists():
        cached=read(out/'FIRST.json')
        if cached['HERO'].get('version')==2:return
        item,data,fit,p0,p1,receipt,ev,anchors=prepare(i)
        from hero015 import compare_batch
        save(out/'history/RAW_SOURCE_PCA_GUARD/FIRST.json',cached)
        cached['HERO']=compare_batch(fit,p1,cached['candidates'],anchors);save(out/'FIRST.json',cached)
        print('015_HERO_GUARD_RECHECK',i,cached['HERO']['status'],flush=True);return
    assert read(out/'POSE.json')['status']=='PASS';start=time.monotonic();item,data,fit,p0,p1,receipt,ev,anchors=prepare(i)
    import ast
    cp=oldfolder(i)/'CORRESPONDENCES.csv';corr=[]
    if cp.exists():
        for r in csv.DictReader(cp.open()):
            for k in ('target_uv','source_uv','point_mm'):r[k]=json.loads(r[k])
            r['vertex']=int(r['vertex']);corr.append(r)
    selected,pool=proposal_pool(p1,ev,corr);save(out/'PROPOSALS.json',pool);roi=full_windows(ev);candidates=[]
    old=read(oldfolder(i)/'FIRST.json');seen=set()
    # Same P1; all historical BODY and visible-root CONTOUR meshes are actual matched baselines.
    for c in old['candidates']:
        path=c.get('candidate_path')
        if c['status']!='GENERATED' or c['arm'] not in ('BODY','CONTOUR') or path in seen:continue
        seen.add(path);body=dict(np.load(path));local=score(ev,body,roi)
        candidates.append(dict(id='014_'+c['arm']+'_'+str(c['region'])+'_'+str(c['variant']),arm='BODY014' if c['arm']=='BODY' else 'VISIBLE014',candidate_path=path,candidate_sha256=sha(path),mapping_path=c['mapping_path'],sweep_path=str(Path(path).parent/'SWEEP.npz'),local=local,exposure=c.get('exposure'),generator_control_mm=c.get('generator_control_mm'),old_region=c['region'],status='GENERATED'))
    for j,p in enumerate(selected):
        root=p['root'];params=growth.starting_parameters(p1,root,root['width'],.7);params.update(length_mm=p['length_mm'],yaw_deg=0.,pitch_deg=0.,bend_mm=0.)
        dest=out/'expanded'/('%02d'%j)
        try:
            row,body,mapping=growth.candidate(p1,root,params,1.,dest,ev,roi);local=score(ev,body,roi);embedding=read(dest/'EMBEDDING.json')
            row.update(id='EXPANDED_%02d'%j,arm='EXPANDED',status='GENERATED',local=local,proposal=p,generator_control_mm=embedding['generator']['control_mm'],candidate_sha256=sha(dest/'CANDIDATE.npz'))
        except Exception as exc:
            row=dict(id='EXPANDED_%02d'%j,arm='EXPANDED',status='CANDIDATE_ERROR',proposal=p,error=repr(exc),traceback=traceback.format_exc())
        save(dest/'RECEIPT.json',row);candidates.append(row);print('015_CANDIDATE',i,j,row['status'],flush=True)
    from hero015 import compare_batch
    hero=compare_batch(fit,p1,candidates,anchors)
    for c in candidates:
        if c['status']!='GENERATED':continue
        c['visibility']=visibility(ev,p1,dict(np.load(c['candidate_path'])),read(c['mapping_path']),c.get('sweep_path'))
    result=dict(index=i,group=item['group'],configuration=item['configuration'],candidates=candidates,HERO=hero,proposal_count=len(selected),elapsed_seconds=time.monotonic()-start,GT_read=False,HOLDOUT_used_for_selection=False)
    save(out/'FIRST.json',result);print('015_FIRST_DONE',i,'new',len(selected),'hero',hero['status'],flush=True)
