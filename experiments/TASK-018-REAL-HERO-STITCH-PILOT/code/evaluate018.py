"""One post-freeze real evaluation: first-hit visibility, masks, and cross-source consistency."""
from geometry018 import *
import argparse,cv2,traceback
from scipy.ndimage import binary_dilation
TASK=Path(__file__).resolve().parents[1]
NAMES=['RAW','BODY_FIRST','STITCH_FIRST']

def support_scores(labels,visible,unknown):
    support=np.logical_or.reduce(list(visible.values()));domain=(labels==1)&support&~unknown
    known_bg=(labels==0)&~unknown;rows={}
    for name,pred in visible.items():
        covered=pred&domain
        rows[name]=dict(observed_domain_N=int(domain.sum()),covered_in_observed_N=int(covered.sum()),missing_in_observed_N=int((domain&~pred).sum()),coverage_fraction=float(covered.sum()/domain.sum()) if domain.any() else float('nan'),known_background_excess_N=int((pred&known_bg).sum()),unknown_projection_N=int((pred&unknown).sum()),unobserved_foreground_N=int(((labels==1)&~support&~unknown).sum()),total_foreground_N=int((labels==1).sum()))
    return rows

def parent_graph(folder):
    catalog=read(folder/'AVAILABLE_SOURCES.json');rows=[r for r in catalog if r['eligible'] and 'trusted_faces_N' in r]
    parents=[{(r['case'],x) for x in [r['target_raw'],*r['support']]} for r in rows];comp=list(range(len(rows)))
    def root(i):
        while comp[i]!=i:i=comp[i]
        return i
    for i in range(len(rows)):
        for j in range(i):
            if parents[i]&parents[j]:comp[root(i)]=root(j)
    selected=read(folder/'SELECTION.json')['source_ids'];ix=[next(i for i,r in enumerate(rows) if r['source_id']==s) for s in selected]
    return dict(eligible_source_graph_components=len({root(i) for i in range(len(rows))}),selected_direct_shared_parents_N=len(parents[ix[0]]&parents[ix[1]]),selected_connected_via_other_sources=root(ix[0])==root(ix[1]),selected_direct_components=1 if parents[ix[0]]&parents[ix[1]] else 2,independent_physical_entities=1,claim='conditional heldout original-frame evidence; HERO sources are correlated, not independent polyp replicates')

def quadrature(mesh,face_ids):
    tri=mesh['V'][mesh['F'][face_ids]];bary=np.array([[2/3,1/6,1/6],[1/6,2/3,1/6],[1/6,1/6,2/3]])
    P=np.einsum('sk,fkj->fsj',bary,tri).reshape(-1,3)
    w=np.repeat(np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)/6,3)
    return P,w

def area_votes(P,weights,mesh,frames,cads,cfg):
    positive=np.zeros(len(P),int);negative=positive.copy();unknown=positive.copy();seen=positive.copy();rr=scene(mesh['V'],mesh['F'])
    for f in frames:
        labels=f['labels'];K,C=np.asarray(f['K']),np.asarray(f['C']);uv,z=project(P,K,C);xy=np.rint(uv).astype(int)
        valid=(xy[:,0]>=0)&(xy[:,0]<labels.shape[1])&(xy[:,1]>=0)&(xy[:,1]<labels.shape[0])
        xx=np.clip(xy[:,0],0,labels.shape[1]-1);yy=np.clip(xy[:,1],0,labels.shape[0]-1)
        hit=cast(rr,uv,K,C)[0];ringz=cast(cads[f['case']],uv,K,C)[0]
        first=valid&np.isfinite(hit)&(abs(hit-z)<.05)&(z<ringz-.01)
        unk=f['unknown'][yy,xx];lab=labels[yy,xx]
        positive += (first&(lab==1)&~unk);negative += (first&(lab==0)&~unk)
        unknown += (first&unk);seen += first
    return dict(positive=positive,negative=negative,unknown=unknown,seen=seen,weight=weights,
                summary=dict(unique_material_area_mm2=float(weights.sum()),holdout_supported_no_negative_area_mm2=float(weights[(positive>0)&(negative==0)].sum()),holdout_contradicted_area_mm2=float(weights[negative>0].sum()),holdout_unknown_or_unseen_area_mm2=float(weights[(positive==0)&(negative==0)].sum()),positive_and_negative_area_mm2=float(weights[(positive>0)&(negative>0)].sum())))

def evaluate_case(case,run,cfg):
    folder=run/case['id'];pred=folder/'prediction';out=folder/'evaluation';out.mkdir(exist_ok=False)
    estimates=read(pred/'ESTIMATES.json');domain=np.load(pred/'DOMAINS.npz');selection=read(folder/'SELECTION.json');source=read(folder/'SOURCE.json')
    meshes={name:dict(np.load(pred/(name+'_surface.npz'))) for name in NAMES};p1=dict(np.load(folder/'P1.npz'));ps=scene(p1['V'],p1['F'])
    cads={v:dict(np.load(folder/p)) for v,p in read(folder/'CAD_INDEX.json').items()};cadscenes={v:scene(c['V'],c['F']) for v,c in cads.items()}
    frames=[f for f in read(folder/'FRAMES.json') if f['role']=='HOLDOUT']
    seam={name:dict(np.load(pred/(name+'_seam.npz'))) for name in NAMES}
    common={}
    for key in ['A','B']:
        valid=domain[key+'_validation'].copy()
        for name in NAMES:valid &= np.isfinite(seam[name][key+'_other'])&np.isfinite(seam[name][key+'_own'])
        common[key]=valid
    geometry=[]
    for name in NAMES:
        err=np.concatenate([abs(seam[name][k+'_other'][common[k]]-seam[name][k+'_own'][common[k]]) for k in ['A','B']])
        m=meshes[name];P=samples(m,1200)['P'];Q,_,_=closest(ps,P)
        a=trimesh.Trimesh(m['V'],m['F'],process=False).area_faces
        row=dict(case=case['id'],route=name,validation_fixed_N=int(sum(domain[k+'_validation'].sum() for k in ['A','B'])),validation_common_N=len(err),validation_missing_N=int(sum(domain[k+'_validation'].sum() for k in ['A','B']))-len(err),seam_MAE_mm=float(err.mean()) if len(err) else float('nan'),seam_p95_mm=float(np.quantile(err,.95)) if len(err) else float('nan'),P1_shape_distance_median_mm=float(np.median(np.linalg.norm(P-Q,axis=1))),A_kept_area_mm2=float(a[m['face_source']==0].sum()),B_unique_face_area_mm2=float(a[m['face_region']==1].sum()),B_conflict_area_mm2=float(a[m['face_region']==2].sum()),B_mixed_edge_area_mm2=float(a[m['face_region']==3].sum()),submitted_area_mm2=float(a.sum()),unique_area_estimator='3 barycentric points per native B face; A pre-increment first-hit footprint priority; conflicts excluded',depth_GT_status='NOT_EVALUABLE_NO_INDEPENDENT_REAL_DEPTH',**{k:estimates['routes'][name][k] for k in ['status','budget_limited','shared_translation_norm_mm']},translation_bound_hit=bool(estimates['routes'][name]['shared_translation_norm_mm']>=cfg['translation_bound_mm']-1e-6))
        geometry.append(row)
    perframe=[];frameinfo=[]
    for f in frames:
        assert sha(f['RGB'])==f['RGB_sha256'] and sha(f['Mask'])==f['Mask_sha256']
        image=cv2.imread(f['RGB']);labels=cv2.imread(f['Mask'],0);unknown=binary_dilation(labels==2,iterations=cfg['unknown_ring_band_px'])|(labels>2)
        f['labels']=labels;f['unknown']=unknown
        K,C=np.asarray(f['K']),np.asarray(f['C']);cad=cads[f['case']];ring=ray_map(cad['V'],cad['F'],K,C,labels.shape)
        maps={name:ray_map(m['V'],m['F'],K,C,labels.shape) for name,m in meshes.items()}
        p1map=ray_map(p1['V'],p1['F'],K,C,labels.shape)
        vis={name:r['valid']&(r['z']<ring['z']-.01) for name,r in maps.items()}
        rows=support_scores(labels,vis,unknown)
        framekey=f['case'][-3:]+'_'+f['id'];arrays=dict(labels=labels,unknown=unknown,ring_z=ring['z'],P1_z=p1map['z'],P1_visible=p1map['valid']&(p1map['z']<ring['z']-.01))
        for name in NAMES:
            r=maps[name];m=meshes[name];fid=np.maximum(r['face'],0);owners=np.where(vis[name],m['face_source'][fid],-1);regions=np.where(vis[name],m['face_region'][fid],-1)
            arrays[name+'_visible']=vis[name];arrays[name+'_owner']=owners;arrays[name+'_region']=regions;arrays[name+'_z']=r['z']
            perframe.append(dict(case=case['id'],route=name,frame=f['case']+'/'+f['id'],**rows[name],ring_occluded_N=int((r['valid']&~vis[name]).sum()),unique_B_visible_N=int((vis[name]&(regions==1)).sum()),unique_B_known_background_N=int((vis[name]&(regions==1)&(labels==0)&~unknown).sum()),depth_MAE_mm=float('nan'),depth_status='NOT_EVALUABLE_NO_INDEPENDENT_REAL_DEPTH'))
        np.savez_compressed(out/(framekey+'_MAPS.npz'),**arrays)
        frameinfo.append(dict(framekey=framekey,frame=f['case']+'/'+f['id'],RGB=f['RGB'],RGB_sha256=f['RGB_sha256'],K=K,C=C,DXY_frozen=f['DXY_frozen'],DXY_algorithm=f['DXY_algorithm']))
    area_rows=[]
    for name,m in meshes.items():
        ids=np.flatnonzero(m['face_region']==1);P,w=quadrature(m,ids)
        votes=area_votes(P,w,m,frames,cadscenes,cfg)
        area_rows.append(dict(case=case['id'],route=name,**votes['summary']))
        np.savez_compressed(out/(name+'_UNIQUE_VOTES.npz'),P=P,**{k:v for k,v in votes.items() if k!='summary'})
    totals=[]
    for name in NAMES:
        rr=[r for r in perframe if r['route']==name];s=lambda k:sum(r[k] for r in rr)
        totals.append(dict(case=case['id'],route=name,heldout_N=len(rr),observed_domain_N=s('observed_domain_N'),covered_in_observed_N=s('covered_in_observed_N'),missing_in_observed_N=s('missing_in_observed_N'),coverage_fraction=s('covered_in_observed_N')/s('observed_domain_N') if s('observed_domain_N') else float('nan'),known_background_excess_N=s('known_background_excess_N'),unknown_projection_N=s('unknown_projection_N'),unobserved_foreground_N=s('unobserved_foreground_N'),ring_occluded_N=s('ring_occluded_N'),unique_B_visible_N=s('unique_B_visible_N'),unique_B_known_background_N=s('unique_B_known_background_N')))
    table(out/'GEOMETRY.csv',geometry);save(out/'GEOMETRY.json',geometry);table(out/'HELDOUT_FRAMES.csv',perframe);table(out/'HELDOUT_SUMMARY.csv',totals);save(out/'HELDOUT_SUMMARY.json',totals);table(out/'UNIQUE_AREA.csv',area_rows);save(out/'UNIQUE_AREA.json',area_rows);save(out/'VIEWS.json',frameinfo);save(out/'INDEPENDENCE.json',parent_graph(folder))
    # Explicit separate pieces for a reviewer; these are exports of the frozen prediction.
    for k,i in [('A',0),('B',1)]:
        m=dict(np.load(pred/('STITCH_FIRST_'+k+'.npz')));export_ply(folder/'delivery'/('source_'+k+'_separate.ply'),m,np.full(len(m['F']),i))
    save(out/'PROTOCOL.json',dict(physical_entities_N=1,no_GT_read=True,no_real_depth_score=True,domain='shared union of first-visible projections of the SAME observed material faces under RAW/BODY_FIRST/STITCH_FIRST; intersect foreground excluding Ring boundary unknown. Unprojected backside is not a false negative.',unknown='3px dilation of observed Ring plus labels>2',visibility='actual ray_map first intersection before per-video frozen Ring, 0.01mm ordering tolerance',supported_unique_area='3 area-weighted barycentric samples/native unique B face, first-hit in HOLDOUT at tolerance0.05mm; >=1 foreground vote and 0 known-background votes. Only silhouette compatibility, not proof of shape accuracy.',source_fit_validation='8px blocks in native projected coordinates; subpixel rays on trusted original triangles; not independent physical samples',camera_calibration='frozen upstream cameras; no new camera/GT fitting',source_parent_independence=parent_graph(folder)))
    return geometry,totals,area_rows

def main(run):
    run=run.resolve();frozen=read(run/'PREDICTION_FREEZE.json');assert all(sha(run/p)==h for p,h in frozen['files'].items())
    cfg=read(run/'CONFIG.json');allg=[];allh=[];alla=[];statuses=[]
    for case in cfg['cases']:
        try:
            g,h,a=evaluate_case(case,run,cfg);allg+=g;allh+=h;alla+=a;statuses.append(dict(case=case['id'],status='EVALUATED'));print(case['id'],'EVALUATED',[(r['route'],r['seam_MAE_mm']) for r in g],flush=True)
        except Exception as exc:
            save(run/case['id']/'EVALUATION_ERROR.json',dict(error=repr(exc),trace=traceback.format_exc()));statuses.append(dict(case=case['id'],status='EVALUATION_FAILED',error=repr(exc)));print(case['id'],'FAILED',repr(exc),flush=True)
    save(run/'EVALUATION_STATUS.json',statuses);table(run/'ALL_GEOMETRY.csv',allg);table(run/'ALL_HELDOUT.csv',allh);table(run/'ALL_UNIQUE_AREA.csv',alla)
    summary=[]
    for case in cfg['cases']:
        row=dict(case=case['id'],status=next(s['status'] for s in statuses if s['case']==case['id']))
        for name in NAMES:
            g=next((r for r in allg if r['case']==case['id'] and r['route']==name),None)
            h=next((r for r in allh if r['case']==case['id'] and r['route']==name),None)
            a=next((r for r in alla if r['case']==case['id'] and r['route']==name),None)
            if g:
                for k in ['seam_MAE_mm','validation_common_N','B_unique_face_area_mm2','B_conflict_area_mm2','shared_translation_norm_mm','budget_limited']:row[name+'_'+k]=g[k]
                for k in ['observed_domain_N','covered_in_observed_N','missing_in_observed_N','known_background_excess_N','unknown_projection_N','ring_occluded_N']:row[name+'_'+k]=h[k]
                for k in ['holdout_supported_no_negative_area_mm2','holdout_contradicted_area_mm2','holdout_unknown_or_unseen_area_mm2']:row[name+'_'+k]=a[k]
        summary.append(row)
    save(run/'SUMMARY.json',summary);table(run/'SUMMARY.csv',summary)
    assert all(sha(run/p)==h for p,h in frozen['files'].items()),'POSTFREEZE_PREDICTION_CHANGED'
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);main(p.parse_args().run)
