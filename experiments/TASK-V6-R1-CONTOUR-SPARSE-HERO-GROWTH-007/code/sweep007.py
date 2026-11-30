"""007 boundary adapter to historical002's actual cubic elliptical sweep.

No 006 extrusion code, GT, final005/006 Body, camera adjustment or surface scale.
The old-body multi-face attachment is exact; the historical generator owns all
new triangles and learned centerline / both radius variables. Seed identity is
an inferred protrusion, never an anatomical-stalk label.
"""
from pathlib import Path
import sys
import numpy as np
import torch

ROOT=Path(__file__).resolve().parents[3]
KERNEL=ROOT/'src/ring_first_3d/mainline/lineage/experiments/TASK-E4-STRUCTURED-BODY-UPDATE-002/code'
if str(KERNEL)not in sys.path:sys.path.append(str(KERNEL))
from bspline_sweep import BSplineSweep,boundary_loop


def normalize_body(body):
    out=dict(body)
    if "boundary_vertex" not in out:
        boundary=np.zeros(len(out["V"]),bool);cap=np.asarray(out["inferred_base_faces"],bool)
        if cap.any():boundary[np.unique(np.asarray(out["F_solid"])[cap])]=True
        out["boundary_vertex"]=boundary
    return out


def one_ring_patch(body,vertex):
    """Material one-ring is a disk; never attach on an inferred base boundary."""
    body=normalize_body(body);F=np.asarray(body['F']);patch=np.flatnonzero((F==int(vertex)).any(1))
    if len(patch)<3:raise ValueError('INSUFFICIENT_MATERIAL_ATTACHMENT')
    if np.asarray(body['boundary_vertex'],bool)[np.unique(F[patch])].any():raise ValueError('BASE_ATTACHMENT')
    if np.asarray(body['inferred_base_faces'],bool)[:len(F)][patch].any():raise ValueError('BASE_ATTACHMENT')
    boundary_loop(F,patch)
    return patch


def make_sweep(body,patch,direction,length):
    direction=np.asarray(direction,float);length=float(length)
    if not np.isfinite(direction).all() or np.linalg.norm(direction)<1e-8 or not np.isfinite(length)or length<=0:
        raise ValueError('INVALID_SWEEP_DIRECTION_OR_LENGTH')
    tri=np.asarray(body['V'])[np.asarray(body['F'])[patch]]
    outward=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]).sum(0)
    if outward@direction<=1e-8:raise ValueError('INWARD_SWEEP')
    return BSplineSweep(body,np.asarray(patch,int),direction,length,samples=16,angles=16,controls=5,device='cpu')


def mapping_for(model,original,candidate):
    keep=np.flatnonzero(model.keep);n=len(original['F']);m=len(candidate['F'])
    return dict(method='HISTORICAL002_CUBIC_BSPLINE_ELLIPTICAL_SHARED_RIM',original_vertex_N=len(original['V']),original_material_face_N=n,
        original_material_faces=np.asarray(original['F']).copy(),candidate_material_faces=np.asarray(candidate['F']).copy(),
        material_parent_face=np.r_[keep,np.full(m-len(keep),-1,int)],replaced_material_face_ids=np.asarray(model.patch).copy(),
        attachment_original_vertex_ids=np.asarray(model.loop).copy(),new_vertex_ids=np.arange(len(original['V']),len(candidate['V'])),
        new_material_face_ids=np.arange(len(keep),m),anatomical_stalk_identity_verified=False,GT_read=False)


def fit_seed_displacement(rows,anchor_delta=None):
    """Historical multiview Jacobian initializer with per-view balanced rows.

    Metric information comes from fixed calibrated cameras and current Body
    point for the linearization. Optional independent raw anchor is a weak
    initializer constraint, never a replacement for multi-view rank evidence.
    """
    groups={}
    for row in rows:
        if row.get('role')=='FIT':groups.setdefault(str(row['view']),[]).append(row)
    if len(groups)<3:raise ValueError('INSUFFICIENT_MULTIVIEW_SUPPORT')
    J=np.concatenate([np.mean([r['J']for r in rr],axis=0)for rr in groups.values()]);res=np.concatenate([np.mean([r['residual']for r in rr],axis=0)for rr in groups.values()])
    dirs=[np.mean([r['direction']for r in rr],axis=0)for rr in groups.values()];dirs=[d/max(np.linalg.norm(d),1e-15)for d in dirs]
    maxangle=max(np.rad2deg(np.arccos(np.clip(a@b,-1,1)))for j,a in enumerate(dirs)for b in dirs[j+1:])
    singular=np.linalg.svd(J,compute_uv=False);ratio=float(singular[-1]/max(singular[0],1e-15))
    if ratio<.02 or maxangle<10:raise ValueError('UNDERCONSTRAINED_GROWTH')
    d=np.linalg.lstsq(J,res,rcond=None)[0];plain=d.copy()
    if anchor_delta is not None:
        strength=.12*np.trace(J.T@J)/3
        d=np.linalg.solve(J.T@J+strength*np.eye(3),J.T@res+strength*np.asarray(anchor_delta,float))
    mismatch=float(np.linalg.norm(J@d-res)/max(np.linalg.norm(res),1e-15))
    info=dict(fit_views_N=len(groups),singular_ratio=ratio,max_direction_angle_deg=float(maxangle),residual_inconsistency=mismatch,
        contour_only_delta_mm=plain,raw_anchor_used_for_seed=anchor_delta is not None)
    if mismatch>.5:raise ValueError('CONFLICTING_MULTIVIEW_RESIDUALS')
    if np.linalg.norm(d)<.1:raise ValueError('NO_SIGNIFICANT_MISSING_LENGTH')
    return d,info


def _legacy_jacobian():
    """Import historical projection Jacobian; importing does not load old data."""
    import importlib.util
    name='frozen_structural001_for007'
    if name not in sys.modules:
        path=KERNEL.parent.parent/'TASK-E4-MULTIVIEW-STRUCTURAL-UPDATE-001/code/body_update.py'
        spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
    return sys.modules[name].projection_jacobian


def seed_candidates(dm,V,b,anchors,control=False,limit=2):
    """Current visible silhouette to observed missing contour, grouped by root.

    No fixed desired stalk length is used. The candidate is the identifiable
    metric displacement jointly supported by >=3 separated FIT projections.
    The raw-anchor arm may use a nearby selected anchor as soft axis evidence;
    contour-only uses precisely the same observed contour rows and P0-based
    metric linearization, and consumes no HERO point.
    """
    from context005 import project,rays,cast
    import cv2
    V=np.asarray(V,float);body=dict(dm.body,V=V);F=np.asarray(body['F']);_,bound=dm.correspondences(V,b);Jfun=_legacy_jacobian();evidence=[]
    for j,(f,bc)in enumerate(zip(dm.frames,bound)):
        if f['role']!='FIT' or 'P'not in bc or bc['P']['edge']is None:continue
        x=bc['P'];edges=np.asarray(x['edge']);u=np.asarray(x['t']);points=V[edges[:,0]]*(1-u[:,None])+V[edges[:,1]]*u[:,None];uv,z=project(points,f['K'],f['C']);target=np.asarray(x['target']);mask=cv2.imread(f['Mask'],0);h,w=mask.shape
        # True missing observation: target ray lacks visible current Body.
        from context005 import scene
        zz=cast(scene(V,dm.F),rays(target,f['K'],f['C']))[0];cz=cast(dm.cadscenes[f['case']],rays(target,f['K'],f['C']))[0]
        for k in np.flatnonzero((np.asarray(x['dist'])>2)&(np.asarray(x['dist'])<40)&(z>0)):
            xx,yy=np.rint(target[k]).astype(int)
            if not(0<=xx<w and 0<=yy<h and mask[yy,xx]==1):continue
            if np.isfinite(zz[k])and zz[k]<cz[k]-.05:continue
            direction=points[k]-f['C'][:3,3];direction/=max(np.linalg.norm(direction),1e-15)
            evidence.append(dict(vertex=int(edges[k,int(u[k]>.5)]),view=f['case']+':'+str(f['id']),case=f['case'],frame=f['id'],role='FIT',
                J=Jfun(points[k],f['K'],f['C']),residual=target[k]-uv[k],direction=direction,world=points[k],target_uv=target[k],source_uv=uv[k]))
    selected=anchors.get('selected',[])if isinstance(anchors,dict)else anchors
    selected=[]if control else selected
    proposals=[];audit=[];seen=set()
    for vertex in sorted({r['vertex']for r in evidence}):
        record=dict(vertex=vertex,rejections=[])
        try:
            patch=one_ring_patch(body,vertex);key=tuple(patch)
            if key in seen:continue
            seen.add(key);nodes=np.unique(F[patch]);rows=[r for r in evidence if r['vertex']in nodes]
            loop=boundary_loop(F,patch);root=V[loop].mean(0);tri=V[F[patch]];normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]).sum(0);normal/=max(np.linalg.norm(normal),1e-15)
            near=[]
            for a in selected:
                X=np.asarray(a['world'],float);delta=X-root;length=np.linalg.norm(delta)
                if .1<length<3 and delta@normal>.1:near.append(a)
            anchor_delta=np.median([np.asarray(a['world'])-root for a in near],axis=0)if near else None
            delta,info=fit_seed_displacement(rows,anchor_delta)
            length=float(np.linalg.norm(delta))
            if delta@normal<=.05:raise ValueError('INWARD_GROWTH')
            if length>6:raise ValueError('SWEEP_LENGTH_SAFETY_BOUND')
            record.update(info,patch=patch,root_mm=root,delta_mm=delta,length_mm=length,anchor_support_N=len(near),
                anchor_source_ids=sorted({int(a['source_index'])for a in near}),support_views=sorted({r['view']for r in rows}),
                evidence_kind='CONTOUR_PLUS_RAW_ANCHOR'if near else'CONTOUR_METRIC_LINEARIZATION',
                depth_identifiability='RAW_ANCHOR_SUPPORTED'if near else'NO_LOCAL_TRUSTED_DEPTH_ANCHOR',
                anatomical_root_verified=False,score=float(sum(np.linalg.norm(r['residual'])for r in rows)/max(len(rows),1)*len({r['view']for r in rows})))
            proposals.append(record)
        except ValueError as exc:record['rejections'].append(str(exc))
        audit.append(record)
    proposals.sort(key=lambda x:(-x['score'],x['vertex']));chosen=[]
    for item in proposals:
        if any(np.linalg.norm(item['root_mm']-x['root_mm'])<.5 for x in chosen):continue
        chosen.append(item)
        if len(chosen)>=limit:break
    return chosen,dict(FIT_only=True,HOLDOUT_read=False,GT_read=False,raw_depth_consumed=not control,contour_evidence_rows_N=len(evidence),
        eligible_seed_N=len(proposals),selected_seed_N=len(chosen),seed_diagnostics=audit,
        status='SPLINE_SEEDS'if chosen else'NO_IDENTIFIABLE_STALK',root_anatomy_verified=False)


def _json(path,data):
    import json
    def clean(x):
        if isinstance(x,np.ndarray):return clean(x.tolist())
        if isinstance(x,np.generic):return clean(x.item())
        if isinstance(x,dict):return {str(k):clean(v)for k,v in x.items()}
        if isinstance(x,(tuple,list)):return [clean(v)for v in x]
        if isinstance(x,float)and not np.isfinite(x):return None
        return x
    Path(path).write_text(json.dumps(clean(data),ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def optimize_sweep(body,seed,loss_fn,out):
    """12 real Adam updates to centerline and separate elliptical semi-axes.

    Old Body is fixed in this local topology proposal, after the parent Body
    update. No arbitrary per-vertex relaxation and no new surface rescaling.
    Caller must validate every returned geometry using fresh projection/CAD.
    """
    out=Path(out);out.mkdir(parents=True,exist_ok=True);body=normalize_body(body)
    model=make_sweep(body,seed['patch'],seed['delta_mm'],seed['length_mm']);ref=torch.as_tensor(body['V'],dtype=torch.float64)
    parameters=list(model.parameters());before=[p.detach().clone()for p in parameters];opt=torch.optim.Adam(parameters,lr=.01);steps=[]
    q,inf=model.generate(ref);np.savez_compressed(out/'SEED.npz',**model.body(q.detach().numpy(),body));np.savez_compressed(out/'SEED_SWEEP.npz',**{k:v.detach().numpy()for k,v in inf.items()},control=model.control.detach().numpy(),radii_logits=model.radii.detach().numpy())
    for step in range(12):
        opt.zero_grad();q,inf=model.generate(ref);data=loss_fn(q);bend,radius,attach=model.penalties(q,inf);regularizer=.01*(bend+radius+attach);loss=data+regularizer
        if not torch.isfinite(loss):raise ValueError('NONFINITE_SWEEP_LOSS')
        loss.backward();grads=[float(torch.linalg.vector_norm(p.grad))if p.grad is not None else 0. for p in parameters]
        if not np.isfinite(grads).all():raise ValueError('NONFINITE_SWEEP_GRADIENT')
        torch.nn.utils.clip_grad_norm_(parameters,1.);opt.step()
        steps.append(dict(step=step,loss=float(loss.detach()),data_loss=float(data.detach()),regularizer=float(regularizer.detach()),parameter_gradient_norms=grads))
    delta=[p.detach()-p0 for p,p0 in zip(parameters,before)];maxchange=max(float(x.abs().max())for x in delta);result=[]
    for alpha in [1.,.5,.25,.125,.0625]:
        with torch.no_grad():
            for p,p0,d in zip(parameters,before,delta):p.copy_(p0+alpha*d)
        q,inf=model.generate(ref);candidate=model.body(q.detach().numpy(),body);info={k:v.detach().numpy()for k,v in inf.items()};controls=model.control.detach().numpy().copy();controls[0]=body['V'][model.loop].mean(0)
        reasons=[];length=float(np.linalg.norm(np.diff(info['centerline'],axis=0),axis=1).sum())
        if info['axes'].min()<.05 or info['axes'].max()>3 or length>6:reasons.append('SWEEP_DIMENSION_SAFETY_BOUND')
        measure=dict(total_centerline_length_mm=length,exposed_stalk_length_mm=None,status='NOT_EVALUABLE')
        try:
            recovery=KERNEL.parent.parent/'TASK-E4-G01-G03-GROWTH-RECOVERY-001/code'
            if str(recovery)not in sys.path:sys.path.append(str(recovery))
            from lengths import measure as historical_length
            measure=dict(historical_length(controls,body),status='EVALUATED_WITH_ORIGINAL_BODY')
        except (ValueError,RuntimeError,ImportError)as exc:measure['reason']=str(exc)
        mapping=mapping_for(model,body,candidate);name='ALPHA_'+str(alpha).replace('.','p')
        np.savez_compressed(out/(name+'.npz'),**candidate);np.savez_compressed(out/(name+'_SWEEP.npz'),**info,control=controls,radii_logits=model.radii.detach().numpy(),root_loop=model.loop,removed_faces=model.patch)
        result.append(dict(body=candidate,mapping=mapping,sweep_info=info,seed=seed,alpha=alpha,steps=12,pre_rejections=reasons,
            lengths=measure,cross_section_semiaxes_min_mm=info['axes'].min(0),cross_section_semiaxes_max_mm=info['axes'].max(0),
            source_folder=str(out),added_vertex_N=len(candidate['V'])-len(body['V']),new_material_faces_N=len(model.added_faces)))
    audit=dict(steps=12,optimizer='torch.optim.Adam',parameterization='5 cubic control points; separate softplus elliptical a,b; historical002 RMF',
        parameter_max_change=maxchange,old_Body_fixed_in_local_sweep=True,step_log=steps,seed=seed,GT_read=False,anatomical_root_verified=False)
    _json(out/'OPTIMIZER.json',audit)
    return result,audit


def propose_growth(dm,V,b,anchors,out,control=False,domain_factory=None):
    """Return frozen-evidence proposals; parent applies all acceptance gates."""
    if domain_factory is None:raise ValueError('domain_factory required for new topology')
    Path(out).mkdir(parents=True,exist_ok=True)
    seeds,audit=seed_candidates(dm,V,b,anchors,control=control,limit=2);body=normalize_body(dict(dm.body,V=np.asarray(V).copy()));result=[];audits=[]
    for i,seed in enumerate(seeds):
        folder=Path(out)/('SWEEP_SEED_'+str(i));folder.mkdir(parents=True,exist_ok=True)
        try:
            model=make_sweep(body,seed['patch'],seed['delta_mm'],seed['length_mm']);q,_=model.generate(torch.tensor(V,dtype=torch.float64));domain=domain_factory(model.body(q.detach().numpy(),body))
            candidates,info=optimize_sweep(body,seed,lambda x:domain.loss(x,b),folder);result.extend(candidates);audits.append(info)
        except (ValueError,RuntimeError)as exc:
            failure=dict(seed=seed,status='REJECTED_OPTIMIZER_OR_ATTACHMENT',reason=str(exc));_json(folder/'FAILURE.json',failure);audits.append(failure)
    audit.update(optimizers=audits,optimizer_steps=sum(x.get('steps',0)for x in audits),proposals_N=len(result),method='HISTORICAL002_SHARED_RIM_BSPLINE',
        embedded_boolean='Historical bac3fc89 inspected; not needed for exact shared-rim disk attachment. It remains a separate alternative, not silently substituted.')
    _json(Path(out)/'GROWTH_PROPOSALS.json',audit)
    return result,audit
