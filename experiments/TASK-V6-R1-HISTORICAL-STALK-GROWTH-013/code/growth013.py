"""Adapters around historical embedded sweep/union, with a bounded common schedule."""
from context013 import *
from scipy.spatial import cKDTree
from contracts013 import fixed_pair_means,clipped_box
from evidence010 import ProjectionEvidence
from evidence011 import assess_growth,measure_exposure
from proposal011 import broad_roots
from width012 import spatial_roots,transverse_width
from model012 import generate_candidate
from search012 import starting_parameters
from embedded_sweep import prepare as embed_prepare,EmbeddedSweep
from union_mesh import union
from run010 import physical
from audit012 import fcl_candidate


def parent_native(frames):
    return dict(frames=[dict(id=f['case']+'/'+f['id'],role='FIT',IoU=1.,target_N=1) for f in frames])


def evidence_for(data,p1,native=False):
    return ProjectionEvidence(data,p1,parent_native(data['frames']),reliable_iou=0.,long_side=None if native else 192)


def visible_roots(data,p1,evidence):
    """Admit root constraints only near measured P, excluding Q and X."""
    import cv2
    diagnostics=[]
    for f in data['frames']:
        uid=f['case']+'/'+f['id'];b=evidence.base[uid];pairs=b['pairs'];h,w=cv2.imread(f['Mask'],0).shape
        hh,ww=b['target'].shape;P=np.asarray(f['P_full'])*[ww/w,hh/h]+[(ww/w-1)/2,(hh/h-1)/2]
        distance=cKDTree(P).query(pairs['target_uv'])[0] if len(P) else np.full(len(pairs['distance']),np.inf)
        keep=distance<=2.0
        pairs['distance']=np.where(keep,pairs['distance'],0.)
        diagnostics.append(dict(id=uid,P_supported_pair_N=int(keep.sum()),excluded_non_P_pair_N=int((~keep).sum())))
    roots,audit=broad_roots(p1,evidence)
    # Same rule for all configurations, independent of names and morphology.
    usable=[r for r in roots if len(r['support_views'])>=2]
    chosen=[dict(usable[i]) for i in spatial_roots(usable,limit=3)]
    for i,r in enumerate(chosen):r['index']=i;r['width']=transverse_width(r,evidence)
    return chosen,dict(audit,P_filter=diagnostics,multiview_root_N=len(usable),selected_root_N=len(chosen))


def rois(evidence,roots):
    result={}
    for gate in evidence.gates:
        for v in gate.views:
            h,w=v['labels'].shape;mask=np.zeros((h,w),bool)
            for root in roots:
                X=np.asarray(root['root_mm']);direction=np.asarray(root['direction'])
                length=float(np.clip(np.linalg.norm(root['displacement_mm']),1.,4.))
                pts=np.stack([X,X+length*direction]);q=(pts-v['C'][:3,3])@v['C'][:3,:3]
                if np.any(q[:,2]<=0):continue
                uv=q@v['K'].T;uv=uv[:,:2]/uv[:,2:]
                pad=max(5.,.055*max(h,w))
                lo=np.floor(uv.min(0)-pad).astype(int);hi=np.ceil(uv.max(0)+pad).astype(int)
                box=clipped_box(lo,hi+1,(h,w))
                if box is not None:
                    x0,y0,x1,y1=box;mask[y0:y1,x0:x1]=True
            result[v['id']]=mask
    return result


def local_score(evidence,body,roi):
    maps=evidence._rebuild(body);rows=[]
    for uid,a in maps.items():
        value=local_residual(a['predicted'],a['target'],roi[uid],~a['unknown'])
        base=evidence.base[uid]
        before=local_residual(base['predicted'],base['target'],roi[uid],~base['unknown'])
        rows.append(dict(id=uid,video=a['stats']['video'],before_px=before,after_px=value,
                         local_gap_pixels=int((a['R_plus']&roi[uid]).sum()),domain=evidence.domain))
    # One vote per direction, equal video mass.
    bins=[]
    for b in evidence.bins:
        rr=[r for r in rows if r['id'] in b['views'] and np.isfinite(r['before_px'])]
        if rr:
            before,after=fixed_pair_means(rr)
            bins.append(dict(video=b['video'],bin=b['bin'],before_px=before,after_px=after))
    def mean(k):
        videos=sorted({b['video'] for b in bins})
        return float(np.mean([np.mean([b[k] for b in bins if b['video']==v]) for v in videos])) if videos else float('nan')
    return dict(before_px=mean('before_px'),after_px=mean('after_px'),rows=rows,bins=bins,domain=evidence.domain,
                improved_bins_N=sum(b['after_px']<b['before_px']-1e-6 for b in bins))


def candidate(p1,root,parameters,fraction,out,evidence,roi):
    """Always embedded + exact union; shared-rim generator only supplies initial controls."""
    import time
    start=time.monotonic();out.mkdir(parents=True,exist_ok=False)
    _,generator,proposal=generate_candidate(p1,root,parameters)
    _,info=proposal.generate(torch.as_tensor(p1['V'],dtype=torch.float64))
    info={k:v.detach().numpy() for k,v in info.items()}
    info.update(root_loop=proposal.loop,removed_faces=proposal.patch)
    config=embed_prepare(p1,proposal.control.detach().numpy(),proposal.radii.detach().numpy(),info)
    model=EmbeddedSweep(config);model.continuation(fraction)
    q,generated=model.generate();tube=q.detach().numpy()
    save(out/'EMBEDDING.json',dict(config,fraction=fraction,parameters=parameters,root=root,generator=generator))
    np.savez_compressed(out/'SWEEP.npz',V=tube,F=model.F,**{k:v.detach().numpy() for k,v in generated.items()})
    exposure=measure_exposure(model.controls().detach().numpy(),p1)
    merged=union(p1,tube,model.F,out/'boolean')
    merged=ENV['topology008'].canonicalize(p1,{**p1,**merged})
    mapping=ENV['topology008'].mapping(p1,merged)
    score=local_score(evidence,merged,roi)
    risk=evidence.evaluate(merged,mapping['new_material_face_ids'],root['support_views'])
    decision=assess_growth(risk)
    pairs=ENV['topology008']._self_pairs(merged)
    axes=generated['axes'].detach().numpy()
    row=dict(root=root['index'],parameters=parameters,fraction=fraction,local=score,risk=risk,decision=decision,
        exposure=exposure,section_semiaxes_mm=dict(root=axes[0].tolist(),middle=axes[8].tolist(),tip=axes[-1].tolist()),
        self_intersection_pairs_N=len(pairs),candidate_path=str(out/'CANDIDATE.npz'),
        sweep_path=str(out/'SWEEP.npz'),mapping_path=str(out/'MAPPING.json'),status='PROVISIONAL',elapsed_seconds=time.monotonic()-start,
        GT_read=False,HOLDOUT_used_for_selection=False)
    np.savez_compressed(out/'CANDIDATE.npz',**merged);save(out/'MAPPING.json',mapping);save(out/'SCORE.json',row)
    return row,merged,mapping


def native_accept(data,p0,p1,body,mapping,roots,row,original_fit):
    native=evidence_for(data,p1,native=True)
    risk=native.evaluate(body,mapping['new_material_face_ids'],roots[row['root']]['support_views'])
    decision=assess_growth(risk)
    local=local_score(native,body,rois(native,roots))
    r9=ENV['run009'];r8=r9.r8
    # Preserve upstream HERO anchor selection, never add a gradient experiment.
    raw_before=ENV['RawDomain'](original_fit)
    anchors=ENV['select_anchors'](raw_before)
    domain=ENV['Domain'](dict(data,body=p1),anchors,r9.b8.CFG['objective008'])
    acc=r8.Acceptance(data,domain,p0,body=p1)
    phys=physical(data,p0,p1,body,acc,ENV)
    final_domain=ENV['Domain'](dict(data,body=body),anchors,r9.b8.CFG['objective008'])
    low=final_domain.evaluate(body['V']);full=final_domain.evaluate(body['V'],native=True)
    _,lr=final_domain.accept(low,acc.ev,acc.e0);_,nr=final_domain.accept(full,acc.nv,acc.n0)
    why=sorted(set(decision['reasons']+phys['reasons']+lr+nr))
    # Reuse 005 native visible-edge matching and its one-sided Q interval residual.
    pq_before=raw_before.evaluate(p1['V'],original_fit['bias'],hero=False)
    pq_after=ENV['RawDomain'](dict(original_fit,body=body)).evaluate(body['V'],original_fit['bias'],hero=False)
    import objective005
    qrows=[]
    for a,b in zip(pq_before['frames'],pq_after['frames']):
        if 'Q' not in a['PQ']:continue
        qa,qb=a['PQ']['Q'],b['PQ']['Q'];qrows.append(dict(id=a['case']+'/'+a['frame'],before=qa,after=qb))
        if qb['mean_px']>qa['mean_px']+objective005.CFG['FIT_PQ_increase_max_px']:why.append('Q_INTERVAL_WORSENED:'+a['frame'])
    if row['exposure']['status']!='EVALUATED_UNIQUE_FIRST_EXIT':why.append('EXPOSED_LENGTH_NOT_EVALUABLE')
    if not np.isfinite(local['after_px']) or local['after_px']>=local['before_px']:why.append('NO_LOCAL_VISIBLE_CONTOUR_IMPROVEMENT')
    fcl=fcl_candidate(data,p1,body,mapping) if not why else dict(status='NOT_RUN_EARLIER_GATE_FAILED')
    if fcl['status'] not in ('PASS','NOT_RUN_EARLIER_GATE_FAILED'):why.append('HARD_FCL_CONTACT_CHANGE')
    return dict(status='ACCEPTED' if not why else 'REJECTED',reasons=why,native_direction=decision,local_native=local,
                Q_interval=dict(rows=qrows,rule='005 one-sided normal interval; X ignored',tolerance_px=objective005.CFG['FIT_PQ_increase_max_px']),physical=phys,FCL=fcl,FIT_LOW=low,FIT_NATIVE=full,HERO_anchor_N=len(anchors['selected']))
