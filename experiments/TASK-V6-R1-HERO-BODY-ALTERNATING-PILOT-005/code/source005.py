"""005 A1: source-level evidence review, never attraction to the current Body.

Existing 003 world-surface pairs retain their original identity and denominator.
A1 only proposes a foreground axial scalar; the caller owns full-domain Body
acceptance. 003 background offsets, cameras and Ring remain fixed.
"""
from pathlib import Path
import numpy as np
import re
from scipy.optimize import least_squares

DELTA_BOUND=.05
TOTAL_BOUND=.4
MIN_SUPPORT=12
AGREEMENT=.06

def bounded_delta(A,e,w,b0,sw,allowed):
 """Small version of 003 relative_fit with explicit bounds; no global mutation."""
 A=np.asarray(A,float);e=np.asarray(e,float);w=np.asarray(w,float);b0=np.asarray(b0,float);sw=np.asarray(sw,float)
 assert A.shape==(len(e),len(b0)) and w.shape==e.shape
 assert np.isfinite(b0).all() and np.all(abs(b0)<=TOTAL_BOUND+1e-8)
 active=np.flatnonzero(np.asarray(allowed,bool)&np.any(abs(A)>1e-10,axis=0)) if len(A) else np.empty(0,int)
 d=np.zeros(len(b0))
 if not len(active):return d,dict(status='NO_RELATIVE_EVIDENCE',accepted=False,active=[])
 lo=np.maximum(-DELTA_BOUND,-TOTAL_BOUND-b0)[active];hi=np.minimum(DELTA_BOUND,TOTAL_BOUND-b0)[active]
 def residual(x):
  dd=np.zeros(len(b0));dd[active]=x
  return np.r_[(e+A@dd)/.12*np.sqrt(w),x/.15*np.sqrt(sw[active])*.12,(sw@dd)/.03]
 def cost(x):return float(np.sum(np.sqrt(1+residual(x)**2)-1))
 x0=np.clip(np.zeros(len(active)),lo+1e-12,hi-1e-12)
 opt=least_squares(residual,x0,bounds=(lo,hi),loss='soft_l1',f_scale=1.,max_nfev=60,ftol=1e-8,xtol=1e-8,gtol=1e-8)
 accepted=cost(opt.x)<=cost(np.zeros(len(active)))+1e-12
 if accepted:d[active]=opt.x
 return d,dict(status='RELATIVE_OPTIMIZED' if accepted else 'REJECT_RELATIVE_OBJECTIVE',accepted=accepted,active=active.tolist(),nfev=int(opt.nfev),optimizer_success=bool(opt.success),objective_before=cost(np.zeros(len(active))),objective_after=cost(d[active]))

def evidence_mask(fg_count,bg_count,fg_delta,bg_delta):
 return (np.asarray(fg_count)>=MIN_SUPPORT)&(np.asarray(bg_count)>=MIN_SUPPORT)&(np.asarray(fg_delta)*np.asarray(bg_delta)>0)&(abs(np.asarray(fg_delta)-np.asarray(bg_delta))<=AGREEMENT)

def source_fit_mask(frames,sources):
 """Reference is ledger index; Target/Support are raw-frame numbers, never mix.

 Actual 003 identity example: frame(index=1,id=raw_000035); source reference=12,
 raw_target=660, support=[330,413,495]. Reference/target agreement is checked
 whenever the referenced frame is in the fixed observation subset.
 """
 index_to_raw={};held_index=set();held_raw=set()
 for f in frames:
  match=re.fullmatch(r'raw_(\d+)',str(f['id']))
  if match is None:raise ValueError('UNVERIFIED_RAW_FRAME_ID:'+str(f['id']))
  raw=int(match.group(1));identity=(f['case'],int(f['index']))
  if 'RGB' in f:
   assert Path(f['RGB']).stem==f['id'],'FRAME_RGB_ID_MISMATCH'
  assert identity not in index_to_raw or index_to_raw[identity]==raw,'FRAME_INDEX_ALIAS'
  index_to_raw[identity]=raw
  if f['role']!='FIT':held_index.add(identity);held_raw.add((f['case'],raw))
 out=[]
 for s in sources:
  m=s['meta'];case=m['case'];reference=int(m['reference']);target=int(m['raw_target']);support=[int(x) for x in m['support']]
  if (case,reference) in index_to_raw:assert index_to_raw[case,reference]==target,'SOURCE_REFERENCE_TARGET_MISMATCH'
  if 'source' in m:
   original=m['source'];assert int(original['reference'])==reference and int(original['target'])==target and list(original['support'])==support,'SOURCE_IDENTITY_DRIFT'
  out.append((case,reference) not in held_index and not any((case,x) in held_raw for x in [target,*support]))
 return np.asarray(out,bool)

def source_fit_weights(frames,sources):
 """Recompute correlation/video/direction weights on FIT subset, map to full N."""
 from context005 import weights
 mask=source_fit_mask(frames,sources);out=np.zeros(len(sources))
 if mask.any():out[mask]=weights([s for s,keep in zip(sources,mask) if keep])
 return out

def fit_source_mask(sources,frames):
 # Compatibility for the first explicit-reference-only caller.
 return source_fit_mask(frames,sources)

def _fit_equations(rows,sources,bias,mask):
 """Reuse 003 equations on FIT sources; held metadata cannot alter weights."""
 from alignment003 import equations
 ids=np.flatnonzero(mask);inverse={int(j):i for i,j in enumerate(ids)}
 local=[dict(r,i=inverse[int(r['i'])],j=inverse[int(r['j'])]) for r in rows]
 A,e,w,sw,counts=equations(local,[sources[i] for i in ids],np.asarray(bias)[ids])
 fullA=np.zeros((len(e),len(sources)));fullA[:,ids]=A
 fullsw=np.zeros(len(sources));fullsw[ids]=sw;fullcounts=np.zeros(len(sources),int);fullcounts[ids]=counts
 return fullA,e,w,fullsw,fullcounts

def fit_pairs(rows,source_fit):
 return [r for r in rows if source_fit[int(r['i'])] and source_fit[int(r['j'])]]

def _rows(a,prefix=''):
 names=('i','j','Xi','Xj','ri','rj','normal')
 # 003 foreground stores source_i/source_j, background stores background_i/j.
 keys={k:prefix+k if prefix or k not in ('i','j') else 'source_'+k for k in names}
 n=len(a[keys['i']]);return [{k:a[v][j] for k,v in keys.items()} for j in range(n)]

def _stats(e,w):
 return dict(fixed_N=len(e),median_abs_mm=float(np.median(abs(e))) if len(e) else None,p95_abs_mm=float(np.percentile(abs(e),95)) if len(e) else None,weighted_square_mm2=float(np.sum(w*e*e)) if len(e) else None)

def _crossview_ok(before,after):
 x=before.get('by_role',{}).get('FIT');y=after.get('by_role',{}).get('FIT')
 if x is None or y is None:return False
 ok=y['outside_fraction']<=x['outside_fraction']+.02 and y['mean_outside_px']<=x['mean_outside_px']+.5
 for k,v in before.get('DXY_outer_bounds',{}).get('FIT',{}).items():
  if v['fixed_N']:ok=ok and after['DXY_outer_bounds']['FIT'][k]['mean_excess_px']<=v['mean_excess_px']+.5
 return bool(ok)

def propose_sources(data,b0=None):
 """Return proposed_b, audit, arrays; caller must accept against full Body domain."""
 from context005 import asset,weights
 from alignment003 import equations,source_mesh,crossview_domain,crossview_score
 sources=data['sources'];record=data['record'];frozen=np.array([x['b_mm'] for x in record['bias']],float)
 b0=frozen.copy() if b0 is None else np.asarray(b0,float).copy()
 assert b0.shape==frozen.shape and np.allclose(b0,frozen,rtol=0,atol=1e-10),'A1_START_MUST_BE_003'
 n=len(b0);info=dict(status='NO_RELATIVE_EVIDENCE',uses_Body_target=False,uses_GT=False,uses_HOLDOUT=False,background_unchanged=True,delta_bound_mm=DELTA_BOUND,total_bound_mm=TOTAL_BOUND,min_support_each_domain=MIN_SUPPORT,agreement_mm=AGREEMENT,relative_sigma_mm=.12,delta_prior_sigma_mm=.15,common_delta_sigma_mm=.03,prior_multiplier=.12)
 if not n:return b0,dict(info,sources=[],changed_source_N=0),{}
 folder=Path(data['item']['result']['path']).parent;path=folder/'OVERLAP.npz'
 # The official 003 consumer validates this file through COMPLETE before entry.
 info['overlap_input']=asset(path)
 a=dict(np.load(path));full_fg=_rows(a);full_bg=_rows(a,'background_')
 source_fit=fit_source_mask(sources,data['frames']);fg=fit_pairs(full_fg,source_fit);bg=fit_pairs(full_bg,source_fit)
 A,e,w,sw,counts=_fit_equations(fg,sources,b0,source_fit)
 bg0=np.array([x['background_delta_mm'] for x in record['bias']],float);B,eb,wb,_,bc=_fit_equations(bg,sources,bg0,source_fit)
 # Full original pair domain is retained for independent reporting only.
 FA,fe,fw,_,fc=equations(full_fg,sources,b0);FB,feb,fbw,_,fbc=equations(full_bg,sources,bg0)
 info.update(source_fit=source_fit.tolist(),FIT_foreground_pair_N=len(fg),FIT_background_pair_N=len(bg),full_foreground_pair_N=len(full_fg),full_background_pair_N=len(full_bg),held_reference_source_N=int((~source_fit).sum()),upstream_support_limitation='003 P0/HERO were already generated upstream and may contain held RGB information. 005 fitting excludes every source with reference, raw Target or any raw Support identity touching HOLDOUT, and excludes all incident pairs; all sources remain in evaluation. This cannot retroactively make P0 independent of upstream held data.')
 fd,fsolve=bounded_delta(A,e,w,b0,sw,source_fit&(counts>=MIN_SUPPORT))
 bd,bsolve=bounded_delta(B,eb,wb,bg0,sw,source_fit&(bc>=MIN_SUPPORT))
 eligible=source_fit&evidence_mask(counts,bc,fd,bd)
 delta,solve=bounded_delta(A,e,w,b0,sw,eligible)
 # A restricted re-solve must retain independent direction/agreement evidence.
 eligible &= evidence_mask(counts,bc,delta,bd);delta[~eligible]=0
 alpha=1.;before=None;after=None;reason='NO_INDEPENDENT_BACKGROUND_SUPPORT'
 if np.any(abs(delta)>1e-8):
  fit=[f for f in data['frames'] if f['role']=='FIT']
  # Only the scene survives, limiting memory; the historical implementation is
  # used unchanged, including visibility and independent camera requirements.
  meshes=[{'scene':source_mesh(s,b0[i])['scene']} for i,s in enumerate(sources)]
  domain=[row for row in crossview_domain(fit,sources,meshes,b0) if source_fit[row['i']]];before=crossview_score(domain,sources,b0)
  base_cost=float(np.sum(w*e*e))
  while True:
   candidate=alpha*delta;after=crossview_score(domain,sources,b0+candidate)
   ok=float(np.sum(w*(e+A@candidate)**2))<=base_cost+1e-12 and _crossview_ok(before,after)
   if ok:reason='PROPOSED_PENDING_FULL_BODY_ACCEPTANCE';break
   if alpha==0:reason='REJECT_RELATIVE_OR_CROSSVIEW';break
   alpha=alpha/2 if alpha>1/16 else 0.
  delta*=alpha
 else:alpha=0.
 info['full_pair_reporting_only']=dict(foreground_before=_stats(fe,fw),foreground_after=_stats(fe+FA@delta,fw),background_before=_stats(feb,fbw),background_after=_stats(feb,fbw))
 assert np.all(delta[~source_fit]==0),'HELD_REFERENCE_SOURCE_CHANGED'
 info.update(status=reason,foreground_solver=fsolve,background_solver=bsolve,restricted_solver=solve,overlap_before=_stats(e,w),overlap_after=_stats(e+A@delta,w),background_before=_stats(eb,wb),background_after=_stats(eb,wb),crossview_before=before,crossview_after=after,crossview_alpha=alpha,changed_source_N=int(np.sum(abs(delta)>1e-8)),sources=[])
 for i,s in enumerate(sources):
  info['sources'].append(dict(source_id=s['meta']['source_id'],case=s['meta']['case'],reference=s['meta']['reference'],target=s['meta']['raw_target'],support=s['meta']['support'],bias_003_mm=b0[i],delta_005_mm=delta[i],proposed_b_mm=b0[i]+delta[i],background_003_mm=bg0[i],background_005_delta_mm=0.,foreground_support_N=int(counts[i]),background_support_N=int(bc[i]),foreground_diagnostic_delta_mm=fd[i],background_diagnostic_delta_mm=bd[i],eligible=bool(eligible[i]),FIT_source=bool(source_fit[i]),full_foreground_support_N=int(fc[i]),full_background_support_N=int(fbc[i]),scope='FOREGROUND_ONLY_REVIEW' if abs(delta[i])>1e-8 else 'RETAIN_003',correlation_balanced_weight=sw[i]))
 arrays=dict(A=A,offset=e,weight=w,B_background=B,background_offset=eb,background_weight=wb,bias003=b0,background_bias003=bg0,delta005=delta,foreground_diagnostic_delta=fd,background_diagnostic_delta=bd,source_fit=source_fit,full_A_reporting_only=FA,full_offset_reporting_only=fe,full_weight_reporting_only=fw,full_B_background_reporting_only=FB,full_background_offset_reporting_only=feb,full_background_weight_reporting_only=fbw)
 return b0+delta,info,arrays
