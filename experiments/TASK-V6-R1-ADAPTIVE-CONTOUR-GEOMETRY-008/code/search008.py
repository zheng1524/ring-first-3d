"""Phenotype-blind composition of historical011 transactions and013 local search.

API: optimize(body,domain,gate_callback,config,out,ablation=None)->body,history,trials.
The callback receives candidate vertices, accepted vertices and proposal metadata;
returns {'reasons': [...], 'checks': {...}}. No accepted-state mutation in callback.
Domain.loss uses torch vertices; optional refresh, per_view_gradients/consensus,
pin_mask, contact_constraints are geometric interfaces, never case metadata.
"""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import torch
from scipy.optimize import minimize
from vendor_search.historical import state_equal, local_normalized


DEFAULTS=dict(stages=['graph','normal','tangent','free'],steps_per_stage=2,
              lr=.02,lr_min=1e-5,backtracks=9,graph_nodes=24,
              local_directions=True,loss_tolerance=1e-9,frozen_prefilter=True)
# trust_mm has no hidden value: the pooled pre-run protocol must provide it.


def _json(x):
    if isinstance(x,dict):return {str(k):_json(v) for k,v in x.items()}
    if isinstance(x,(list,tuple)):return [_json(v) for v in x]
    if torch.is_tensor(x):return x.detach().cpu().numpy().tolist()
    if isinstance(x,np.ndarray):return x.tolist()
    if isinstance(x,np.generic):return x.item()
    return x


def _normals(V,F):
    N=np.zeros_like(V);tri=V[F];fn=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    for j in range(3):np.add.at(N,F[:,j],fn)
    return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-15)


def _graph_class():
    root=Path(__file__).resolve().parents[3]
    path=root/'src/ring_first_3d/mainline/lineage/experiments/TASK-E4-STRUCTURED-BODY-UPDATE-002/code/deformation_graph.py'
    spec=importlib.util.spec_from_file_location('historical002_deformation_graph',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module.DeformationGraph


class Chart:
    def __init__(self,V,F,mode,pin,config):
        self.base=torch.as_tensor(V,dtype=torch.float64);self.c=SimpleNamespace(F=np.asarray(F,int))
        self.mode=mode;self.pin=torch.as_tensor(pin,dtype=torch.bool);self.tau=float(config['trust_mm'])
        self.normal=torch.tensor(_normals(V,F),dtype=torch.float64)
        if mode=='graph':
            n=min(int(config.get('graph_nodes',24)),len(np.unique(F)))
            self.graph=_graph_class()(V,F,nodes=n,neighbors=min(4,n-1))
            self.shape=(n,6)
        elif mode in ('normal','tangent','free'):self.shape=V.shape
        else:raise ValueError('Unknown geometric stage '+mode)
    def vertices(self,q):
        if self.mode=='graph':v=self.graph.mesh(q[:,:3],q[:,3:])
        else:
            normal=(q*self.normal).sum(1,keepdim=True)*self.normal
            d=normal if self.mode=='normal' else q-normal if self.mode=='tangent' else q
            v=self.base+d
        return torch.where(self.pin[:,None],self.base,v)


def _objective(domain,V):
    result=domain.loss(V)
    return result if isinstance(result,tuple) else (result,{})


def _contact_project(chart,before,direction,domain):
    """011 minimum-change contact projection in chart coordinates with Jacobian.

    lower_mm constrains n dot displacement >= lower_mm from accepted geometry.
    Caller provides signed CAD normals and allowed displacement; exact physical
    acceptance still runs after every projected candidate and backtrack.
    """
    if not hasattr(domain,'contact_constraints'):return None,{'status':'NOT_AVAILABLE'}
    V=chart.vertices(before).detach().numpy();constraints=domain.contact_constraints(V)
    ids=np.asarray(constraints.get('vertex_ids',[]),int)
    if not len(ids):return None,{'status':'NO_ACTIVE_CONTACT_SAMPLES'}
    normals=np.asarray(constraints['normals'],float);lower=np.asarray(constraints['lower_mm'],float)
    if normals.shape!=(len(ids),3) or lower.shape!=(len(ids),):raise ValueError('contact shapes')
    x=before.detach().clone().requires_grad_(True);v=chart.vertices(x);rows=[]
    for idx,n in zip(ids,normals):
        row=torch.autograd.grad((v[int(idx)]*torch.tensor(n)).sum(),x,retain_graph=True)[0]
        rows.append(row.detach().numpy().ravel())
    A=np.asarray(rows);target=direction.detach().numpy().ravel()
    active=np.flatnonzero((np.abs(A).max(0)>1e-14)|(np.abs(target)>1e-14))
    if not len(active):return None,{'status':'NO_ACTIVE_PARAMETERS'}
    a=A[:,active];t=target[active]
    # Equivalent minimum-change projection in contact dual space: bounded
    # contact count, instead of dense SLSQP Hessian over all free vertices.
    gram=a@a.T;rhs=lower-a@t
    result=minimize(lambda lam:.5*lam@gram@lam-lam@rhs,np.zeros(len(ids)),
                    jac=lambda lam:gram@lam-rhs,bounds=[(0,None)]*len(ids),
                    method='L-BFGS-B',options=dict(maxiter=200,ftol=1e-14,gtol=1e-11))
    projected=t+a.T@result.x
    violation=float(np.maximum(0,lower-a@projected).max())
    receipt=dict(status='PROJECTED' if result.success and violation<1e-8 else 'QP_FAILED',
                 active_contact_N=len(ids),iterations=int(result.nit),max_linear_violation=violation,
                 message=str(result.message))
    if receipt['status']!='PROJECTED':return None,receipt
    out=np.zeros_like(target);out[active]=projected
    return torch.tensor(out.reshape(direction.shape),dtype=torch.float64),receipt


def optimize(body,domain,gate_callback,config,out,ablation=None):
    config={**DEFAULTS,**config};out=Path(out);out.mkdir(parents=True,exist_ok=True)
    if 'trust_mm' not in config:raise ValueError('pre-frozen trust_mm required')
    if int(config.get('backtracks',9))<9:raise ValueError('008 requires backtracks0..8')
    V0=np.asarray(body['V'],float).copy();V=V0.copy();F=np.asarray(body.get('F_solid',body['F']),int)
    pin=np.asarray(getattr(domain,'pin_mask',np.zeros(len(V),bool)),bool)
    if pin.shape!=(len(V),):raise ValueError('pin_mask must match vertices')
    history=[];trials=[];seen=set();iteration=0
    stages=config.get('stages',['graph','normal','tangent','free'])
    no_local=ablation in ('no_local','no_local_search')
    for stage in stages:
        chart=Chart(V,F,stage,pin,config);q=torch.zeros(chart.shape,dtype=torch.float64,requires_grad=True)
        opt=torch.optim.Adam([q],lr=float(config.get('lr',.02)))
        trust=float(config['trust_mm']);lrmax=float(config.get('lr',.02))
        steps=config.get('steps_per_stage',2)
        steps=int(steps.get(stage,2) if isinstance(steps,dict) else steps)
        for _ in range(steps):
            iteration+=1;before=q.detach().clone();oldV=chart.vertices(before).detach().numpy()
            if hasattr(domain,'refresh'):domain.refresh(oldV)
            if hasattr(domain,'per_view_gradients'):
                deriv=domain.per_view_gradients(torch.tensor(oldV,dtype=torch.float64,requires_grad=True))
            elif hasattr(domain,'consensus'):deriv=domain.consensus(oldV)
            else:deriv={'status':np.asarray('NOT_AVAILABLE')}
            np.savez_compressed(out/f'gradients_{iteration:04d}.npz',**{k:np.asarray(_json(v)) for k,v in deriv.items() if isinstance(v,(np.ndarray,list,tuple,torch.Tensor,int,float,str))})
            # All FIT remain in the scalar objective. Consensus filters only
            # the proposed descent field; it never removes acceptance views.
            if hasattr(domain,'refresh'):domain.refresh(oldV)
            opt.zero_grad();mesh=chart.vertices(q);loss,parts=_objective(domain,mesh)
            consensus_used='consensus_mask' in deriv and ablation!='no_consensus'
            if consensus_used:
                cm=torch.as_tensor(deriv['consensus_mask'],dtype=torch.float64)
                if cm.shape!=(len(oldV),):raise ValueError('consensus_mask must match V')
                if 'filtered_vertex_gradient' in deriv:
                    # Domain filters contour and raw-depth terms separately so
                    # reliable depth does not unlock inconsistent contour force.
                    field=torch.as_tensor(deriv['filtered_vertex_gradient'],dtype=torch.float64)
                    if field.shape!=mesh.shape:raise ValueError('filtered_vertex_gradient must match V')
                    mesh.backward(field)
                else:
                    fullgradient=torch.autograd.grad(loss,mesh,retain_graph=True)[0]
                    mesh.backward(fullgradient*cm[:,None])
            else:loss.backward()
            grad=q.grad.detach().clone();oldloss=float(loss.detach());surrogate_before=oldloss;state=copy.deepcopy(opt.state_dict())
            snapshot=domain.snapshot_correspondences() if hasattr(domain,'snapshot_correspondences') else None
            if hasattr(domain,'evaluate'):oldloss=float(domain.evaluate(oldV)['objective'])
            lr=float(opt.param_groups[0]['lr']);trustbefore=trust
            if not np.isfinite(oldloss) or not torch.isfinite(grad).all():
                history.append(dict(iteration=iteration,stage=stage,accepted=False,reasons=['NONFINITE_GRADIENT_OR_LOSS'],rollback_exact=True));break
            opt.step();delta=q.detach().clone()-before;proposalstate=copy.deepcopy(opt.state_dict())
            with torch.no_grad():q.copy_(before)
            opt.load_state_dict(state)
            rawmove=float(torch.linalg.vector_norm(chart.vertices(before+delta)-chart.vertices(before),dim=1).max())
            delta*=min(1.,trust/max(rawmove,1e-15))
            fallback=-grad
            fm=float(torch.linalg.vector_norm(chart.vertices(before+fallback)-chart.vertices(before),dim=1).max())
            fallback*=trust/max(fm,1e-15)
            directions=[('ADAM',delta,{}),('STEEPEST_RESTART',fallback,{})]
            chart.tau=trust
            if stage!='graph' and config.get('local_directions',True) and not no_local:
                directions.extend((k,d,{}) for k,d in local_normalized(chart,before,grad))
            proposalhash=hashlib.sha256(delta.numpy().tobytes()).hexdigest()
            done=False;rollback=True;allreasons=[];used_alpha=0.;used_method=None
            for method,direction,contact in directions:
                needcontact=False
                for bt in range(int(config.get('backtracks',9))):
                    alpha=.5**bt;candidate=before+alpha*direction
                    cv=chart.vertices(candidate).detach().numpy();motion=float(np.linalg.norm(cv-oldV,axis=1).max())
                    key=hashlib.sha256(cv.tobytes()).hexdigest();reasons=[];checks={};newloss=None;surrogate_candidate=None
                    if key in seen:reasons.append('DUPLICATE_GEOMETRY_NOT_REEVALUATED')
                    elif motion<1e-10:reasons.append('ZERO_GEOMETRIC_STEP')
                    elif motion>trust+1e-9:reasons.append('TRUST_MM')
                    else:
                        seen.add(key)
                        evaluation=None
                        if config['frozen_prefilter'] and snapshot is not None:
                            domain.restore_correspondences(snapshot)
                            with torch.no_grad():surrogate,_=_objective(domain,chart.vertices(candidate));surrogate_candidate=float(surrogate)
                            if not np.isfinite(surrogate_candidate):reasons.append('NONFINITE_SURROGATE')
                            elif surrogate_candidate>surrogate_before+float(config.get('loss_tolerance',1e-9)):
                                reasons.append('FROZEN_SURROGATE_PREFILTER')
                        if not reasons:
                            if hasattr(domain,'evaluate'):
                                evaluation=domain.evaluate(cv);newloss=float(evaluation['objective']);newparts={}
                            else:
                                with torch.no_grad():newL,newparts=_objective(domain,chart.vertices(candidate));newloss=float(newL)
                            if not np.isfinite(newloss):reasons.append('NONFINITE_OBJECTIVE')
                            elif newloss>oldloss+float(config.get('loss_tolerance',1e-9)):reasons.append('FULL_FIT_OBJECTIVE')
                        if not reasons:
                            gate=gate_callback(cv,oldV,dict(iteration=iteration,stage=stage,method=method,alpha=alpha,objective_before=oldloss,objective_candidate=newloss,evaluation=evaluation))
                            reasons.extend(gate.get('reasons',[]));checks=gate.get('checks',{})
                        else:checks={'physical_gate':'NOT_RUN_OBJECTIVE_REJECTED'}
                    trial=dict(iteration=iteration,stage=stage,method=method,backtrack=bt,alpha=alpha,accepted=not reasons,reasons=reasons,objective_before=oldloss,objective_candidate=newloss,surrogate_before=surrogate_before,surrogate_candidate=surrogate_candidate,actual_step_mm=motion,contact=contact,checks=checks,candidate_sha256=key)
                    cid=len(trials)+1;trial['mesh']=f'candidate_{cid:05d}.npz';np.savez_compressed(out/trial['mesh'],V=cv,delta=cv-oldV)
                    trials.append(trial);allreasons.extend(reasons)
                    needcontact|=any('RING' in r or 'CAD' in r for r in reasons)
                    if reasons:continue
                    with torch.no_grad():q.copy_(candidate)
                    opt.load_state_dict(proposalstate)
                    if method!='ADAM':opt.state[q].clear()
                    done=True;used_alpha=alpha;used_method=method;parts=newparts;oldloss=newloss
                    if hasattr(domain,'on_accept'):
                        domain.on_accept(cv,dict(iteration=iteration,stage=stage,method=method,alpha=alpha,evaluation=evaluation))
                    break
                if done:break
                if method=='ADAM' and needcontact:
                    projected,receipt=_contact_project(chart,before,direction,domain)
                    if projected is not None:directions.insert(1,('CONTACT_QP',projected,receipt))
                    else:trials[-1]['contact_attempt']=receipt
            if not done:
                if snapshot is not None:domain.restore_correspondences(snapshot)
                with torch.no_grad():q.copy_(before)
                opt.load_state_dict(state)
                rollback=state_equal(opt.state_dict(),state) and torch.equal(q.detach(),before)
                if not rollback:raise AssertionError('Adam rollback not exact')
                opt.param_groups[0]['lr']=max(float(config.get('lr_min',1e-5)),lr*.5)
                trust=max(float(config.get('trust_min_mm',float(config['trust_mm'])/32)),trust*.5)
            else:
                opt.param_groups[0]['lr']=min(lrmax,lr*1.05) if used_alpha==1 else lr
                trust=min(float(config['trust_mm']),trust*1.2)
            V=chart.vertices(q).detach().numpy()
            h=dict(iteration=iteration,stage=stage,accepted=done,accepted_method=used_method,accepted_alpha=used_alpha,
                   objective=oldloss,gradient_norm=float(grad.norm()),lr_before=lr,lr_after=opt.param_groups[0]['lr'],
                   trust_before_mm=trustbefore,trust_after_mm=trust,rollback_exact=rollback,proposal_hash=proposalhash,
                   adam_state_initialized_before=bool(state['state']),consensus_filtered=consensus_used,
                   actual_step_mm=float(np.linalg.norm(V-oldV,axis=1).max()),total_displacement_mm=float(np.linalg.norm(V-V0,axis=1).max()),
                   reasons=list(dict.fromkeys(allreasons)),parts=_json(parts))
            history.append(h)
            np.savez_compressed(out/f'accepted_{iteration:04d}.npz',V=V,gradient_parameters=grad.numpy(),delta=V-oldV)
            (out/'history.json').write_text(json.dumps(_json(history),indent=2)+'\n')
            (out/'candidates.json').write_text(json.dumps(_json(trials),indent=2)+'\n')
            torch.save(dict(parameters=q.detach(),optimizer=opt.state_dict(),stage=stage,iteration=iteration),out/'checkpoint.pt')
    result=dict(body);result['V']=V
    np.savez_compressed(out/'FINAL.npz',**result)
    return result,history,trials
