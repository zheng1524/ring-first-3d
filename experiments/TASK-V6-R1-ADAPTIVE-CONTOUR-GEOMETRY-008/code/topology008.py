"""Type-blind connected geometry adapter; historical sweeps, actual joint retry.

Only the caller's all-FIT/native/physical gate callback can accept a candidate.
A stalled local search is finite-budget evidence, not proof of non-expressibility.
"""
from pathlib import Path
import sys
import numpy as np

T8=Path(__file__).resolve().parents[1]
ROOT=T8.parents[1]
OLD=T8.parent/'TASK-V6-R1-CONTOUR-SPARSE-HERO-GROWTH-007/code'
RECOVERY=ROOT/'src/ring_first_3d/mainline/lineage/experiments/TASK-E4-G01-G03-GROWTH-RECOVERY-001/code'
for path in (OLD,RECOVERY):
 if str(path)not in sys.path:sys.path.append(str(path))


def trigger(config):
 """No case metadata, image morphology class, or GT is a decision input."""
 c=config.get('topology_context',{});why=[]
 if not c.get('same_topology_completed',False):why.append('SAME_TOPOLOGY_SEARCH_NOT_COMPLETED')
 if c.get('attempted_steps',0)<1:why.append('NO_REAL_SAME_TOPOLOGY_OPTIMIZATION')
 gain=c.get('accepted_relative_improvement')
 if gain is None:why.append('LOCAL_SEARCH_IMPROVEMENT_UNAVAILABLE')
 elif gain>=float(c.get('minimum_sufficient_improvement',.01)):why.append('SAME_TOPOLOGY_STILL_SUFFICIENTLY_IMPROVING')
 if c.get('severe_initial_CAD',False):why.append('SEVERE_INITIAL_CAD')
 return not why,why


def _self_pairs(body):
 from context005 import o3d
 m=o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(body['V']),o3d.utility.Vector3iVector(body['F_solid']))
 p=np.asarray(m.get_self_intersecting_triangles(),int).reshape(-1,2);F=np.asarray(body['F_solid'])
 return [x.tolist()for x in p if not np.intersect1d(F[x[0]],F[x[1]]).size]


def canonicalize(original, merged, tolerance_mm=1e-5):
 """Reindex only: keep old-ID prefix, append new union vertices, preserve XYZ.

 Deleted old IDs survive as explicitly inactive/unreferenced vertices. Distinct
 Boolean vertices are never merged merely because they are numerically close.
 """
 from scipy.spatial import cKDTree
 old=np.asarray(original['V']);q=np.asarray(merged['V']);distance,nearest=cKDTree(old).query(q)
 vertices=[v.copy()for v in old];used=set();index=np.full(len(q),-1,int)
 for j in np.argsort(distance,kind='stable'):
  k=int(nearest[j])
  if distance[j]<=tolerance_mm and k not in used:index[j]=k;vertices[k]=q[j].copy();used.add(k)
  else:index[j]=len(vertices);vertices.append(q[j].copy())
 result=dict(merged,V=np.asarray(vertices),F=index[np.asarray(merged['F'])],F_solid=index[np.asarray(merged['F_solid'])])
 assert np.array_equal(result['V'][result['F_solid']],q[np.asarray(merged['F_solid'])]),'Canonicalization changed triangle coordinates'
 active=np.unique(result['F_solid']);old_active=active[active<len(old)];inactive=np.setdiff1d(np.arange(len(old)),old_active)
 boundary=np.zeros(len(vertices),bool)
 if np.asarray(result['inferred_base_faces']).any():boundary[np.unique(result['F_solid'][result['inferred_base_faces']])]=True
 result['boundary_vertex']=boundary
 result['canonical_old_vertex_count']=np.array(len(old));result['inactive_old_vertex_ids']=inactive;result['union_vertex_to_canonical_vertex']=index
 result['canonical_vertex_to_old_vertex']=np.r_[np.arange(len(old)),np.full(len(vertices)-len(old),-1,int)]
 return result


def mapping(original,candidate,shared=None):
 """Explicit identity mapping survives Boolean vertex reordering and cuts."""
 from scipy.spatial import cKDTree
 from context005 import scene,o3d
 V=np.asarray(original['V']);Q=np.asarray(candidate['V']);F=np.asarray(original['F']);G=np.asarray(candidate['F'])
 dist,ids=cKDTree(V).query(Q);vparent=np.asarray(candidate.get('canonical_vertex_to_old_vertex',np.where(dist<=1e-6,ids,-1)),int)
 if shared is not None:
  parent=np.asarray(shared['material_parent_face'],int);method=shared['method']
 else:
  ss=scene(V,F);centers=Q[G].mean(1);cl=ss.compute_closest_points(o3d.core.Tensor(centers.astype(np.float32)),nthreads=1)
  face=cl['primitive_ids'].numpy().astype(int);err=np.linalg.norm(cl['points'].numpy()-centers,axis=1);operand=np.asarray(candidate['face_operand']);parent=np.where((operand==0)&(err<1e-4),face,-1);method='HISTORICAL_EMBEDDED_SWEEP_EXACT_BOOLEAN'
 new=np.flatnonzero(parent<0);active=np.unique(np.asarray(candidate['F_solid']));old=active[vparent[active]>=0];old_face_keys={tuple(sorted(f)):i for i,f in enumerate(F)};new_face_keys={tuple(sorted(f)) for f in G};old_solid_keys={tuple(sorted(f)):i for i,f in enumerate(original['F_solid'])};new_solid_keys={tuple(sorted(f)) for f in candidate['F_solid']};removed_material=np.array([i for k,i in old_face_keys.items()if k not in new_face_keys],int);removed_solid=np.array([i for k,i in old_solid_keys.items()if k not in new_solid_keys],int)
 return dict(method=method,original_vertex_N=len(V),candidate_vertex_to_original_vertex=vparent,candidate_material_to_original_face=parent,new_material_face_ids=new,removed_material_face_ids=removed_material,removed_solid_face_ids=removed_solid,inactive_original_vertex_ids=np.setdiff1d(np.arange(len(V)),vparent[old]),new_sweep_material_face_ids=np.flatnonzero(np.asarray(candidate.get('face_operand',parent<0))==1),new_vertex_ids=np.flatnonzero(vparent<0),retained_original_vertex_ids=np.unique(vparent[old]),unmatched_original_vertex_ids=np.setdiff1d(np.arange(len(V)),vparent[old]),old_vertex_max_displacement_mm=float(dist[old].max())if len(old)else None,old_displacement_status='ONLY_EXACT_IDENTITY_MATCHES; removed/unmatched vertices not treated as displaced',cap_semantics='inferred_base_faces on F_solid; excluded from material objective and preserved as inferred closure',inferred_base_solid_face_ids=np.flatnonzero(candidate['inferred_base_faces']),anatomical_identity_verified=False,GT_read=False)


def validate_callback(result):
 required=['body','history','reasons','metrics','attempted_steps','stages_N']
 missing=[k for k in required if k not in result]
 if missing:return ['REOPT_CALLBACK_FIELDS_MISSING:'+','.join(missing)]
 reasons=list(result['reasons'])
 if int(result['attempted_steps'])<8 or int(result['stages_N'])<4:reasons.append('INSUFFICIENT_ACTUAL_POST_TOPOLOGY_OPTIMIZATION')
 return sorted(set(reasons))


def consume_budget(counts, key, maximum):
 """Deterministic proposal-order budget; no metric or case-based selection."""
 n=counts.get(key,0)
 if n>=int(maximum):return False
 counts[key]=n+1;return True


def _embedded(original,proposal,folder):
 from embedded_sweep import prepare,EmbeddedSweep
 from union_mesh import union
 from sweep007 import _json
 tag='ALPHA_'+str(proposal['alpha']).replace('.','p')+'_SWEEP.npz'
 src=Path(proposal['source_folder'])/tag;info=dict(np.load(src))
 configuration=prepare(original,info['control'],info['radii_logits'],info)
 _json(folder/'EMBEDDING.json',dict(configuration,source=str(src),input_semantics='Current008 optimized sweep; no historical final shape'))
 model=EmbeddedSweep(configuration,device='cpu');q,generated=model.generate();tube=q.detach().numpy()
 np.savez_compressed(folder/'EMBEDDED_SWEEP.npz',V=tube,F=model.F,**{k:v.detach().numpy()for k,v in generated.items()})
 merged=union(original,tube,model.F,folder/'boolean')
 # Preserve scalar/source metadata; geometry and inferred-cap identities belong
 # to the union output, never to the old vertex order.
 merged={**original,**merged};boundary=np.zeros(len(merged['V']),bool)
 if np.asarray(merged['inferred_base_faces']).any():boundary[np.unique(merged['F_solid'][merged['inferred_base_faces']])]=True
 merged['boundary_vertex']=boundary
 for key in ['original_vertex_ID','intersection_original_edge_ID','original_face_ID']:
  merged.pop(key,None)
 return canonicalize(original,merged)


def grow(data,body,anchors,domain,config,out,optimize_callback):
 """Return body and receipt. callback(tb,out) performs >=8 true steps/4 stages.

 callback contract: dict(body,history,reasons,metrics,attempted_steps,stages_N).
 Its reasons must include every full-FIT/native/CAD/topology/initial-floor gate,
 compared against the SAME pre-growth body and frozen P0 for all candidates.
 Caller commits only the returned chosen body after this function completes.
 """
 from sweep007 import propose_growth,normalize_body,_json
 from objective005 import Domain as SeedDomain
 from objective008 import Domain
 out=Path(out).resolve();assert T8 in out.parents,'008 output boundary required';out.mkdir(parents=True,exist_ok=True)
 ok,why=trigger(config);receipt=dict(status='NOT_TRIGGERED',reasons=why,trigger=config.get('topology_context',{}),attempts=[],GT_read=False,anatomical_prior=False,nonexpressibility='Finite-budget local-search diagnostic only; not a mathematical certificate',accepted=False)
 def finish(result):_json(out/'GROWTH.json',receipt);return result,receipt
 if not ok:return finish(body)
 original=normalize_body(body);seed_dm=SeedDomain(dict(data,body=original))
 class LossAdapter:
  def __init__(self,tb):self.dm=Domain(dict(data,body=tb),anchors,getattr(domain,'cfg',None))
  def loss(self,q,b):return self.dm.loss(q)
 proposals,audit=propose_growth(seed_dm,original['V'],data['bias'],anchors,out/'shared_rim',domain_factory=LossAdapter)
 receipt.update(seed_audit=audit,method='007 missing-contour001-Jacobian seeds +002 cubic shared-rim; embedded exact Boolean only on self-intersection',status='NO_MULTIDIRECTION_MISSING_CONTOUR_SEED'if not proposals else'ALL_CANDIDATES_REJECTED')
 chosen=None;best=float('inf');boolean_attempts={};shared_attempts={};budget=config.get('topology',{});receipt['fixed_budget']=dict(max_shared_reoptimization_per_seed=int(budget.get('max_shared_reoptimization_per_seed',1)),boolean_attempts_per_seed=int(budget.get('boolean_attempts_per_seed',1)),order='Original historical seed score then alpha order; no outcome-based sorting',all_proposals_retained=True)
 def evaluate(tb,folder,record,mp):
  nonlocal chosen,best
  np.savez_compressed(folder/'BEFORE_REOPT.npz',**tb);_json(folder/'MAPPING_BEFORE_REOPT.json',mp)
  result=optimize_callback(tb,folder/'reoptimization');reasons=validate_callback(result);record.update(reasons=reasons,post_topology_attempted_steps=result.get('attempted_steps',0),post_topology_stages_N=result.get('stages_N',0),history=result.get('history'),metrics=result.get('metrics'),accepted=not reasons)
  candidate=result.get('body',tb);np.savez_compressed(folder/'AFTER_REOPT.npz',**candidate)
  # Mapping IDs are fixed by topology; displacement is measured using those
  # IDs after optimization, never inferred by nearest neighbours after motion.
  vp=np.asarray(mp['candidate_vertex_to_original_vertex']);valid=(vp>=0);valid[np.asarray(mp.get('inactive_original_vertex_ids',[]),int)]=False
  mp=dict(mp,old_vertex_max_displacement_mm=float(np.linalg.norm(candidate['V'][valid]-original['V'][vp[valid]],axis=1).max())if valid.any()else None,old_displacement_status='EXPLICIT_PREOPT_IDENTITY_MAPPING_AFTER_REOPT',new_vertex_coordinates_after_reopt=candidate['V'][mp['new_vertex_ids']])
  _json(folder/'MAPPING_AFTER_REOPT.json',mp);record['mapping']=str(folder/'MAPPING_AFTER_REOPT.json')
  metric=result.get('metrics',{});score=metric.get('objective',metric.get('summary',{}).get('objective'))
  if not reasons and(score is None or not np.isfinite(float(score))):record['reasons'].append('MISSING_OR_NONFINITE_SHARED_OBJECTIVE');record['accepted']=False
  _json(folder/'RESULT.json',record)
  if record['accepted']and float(score)<best:chosen=candidate;best=float(score);receipt['selected_attempt']=len(receipt['attempts']);receipt['selected_mapping']=record['mapping']
 for i,p in enumerate(proposals):
  folder=out/('CANDIDATE_'+str(i));folder.mkdir(parents=True,exist_ok=True);tb=p['body'];pairs=_self_pairs(tb);record=dict(candidate=i,alpha=p['alpha'],seed=p['seed'],method='SHARED_RIM',reasons=list(p.get('pre_rejections',[])),self_intersection_pairs=pairs,accepted=False)
  if pairs:record['reasons'].append('SELF_INTERSECTION_RETRY_EMBEDDED_BOOLEAN')
  if not record['reasons']and not consume_budget(shared_attempts,p['source_folder'],receipt['fixed_budget']['max_shared_reoptimization_per_seed']):record['reasons'].append('NOT_RUN_FIXED_BUDGET');record['status']='NOT_RUN_FIXED_BUDGET'
  if not record['reasons']:
   try:evaluate(tb,folder,record,mapping(original,tb,p['mapping']))
   except Exception as exc:record.update(accepted=False,reasons=['REOPT_OR_GATE_ERROR:'+repr(exc)]);_json(folder/'RESULT.json',record)
  else:np.savez_compressed(folder/'REJECTED_SHARED.npz',**tb);_json(folder/'RESULT.json',record)
  receipt['attempts'].append(record)
  key=p['source_folder'];count=boolean_attempts.get(key,0)
  if pairs and count<receipt['fixed_budget']['boolean_attempts_per_seed']:
   boolean_attempts[key]=count+1;bfolder=folder/'EMBEDDED_BOOLEAN';bfolder.mkdir(parents=True,exist_ok=True);br=dict(candidate=i,alpha=p['alpha'],method='EMBEDDED_EXACT_BOOLEAN',reasons=[],accepted=False,mandatory_reoptimization=True)
   try:
    merged=_embedded(original,p,bfolder);evaluate(merged,bfolder,br,mapping(original,merged))
   except Exception as exc:br.update(reasons=['EMBEDDING_BOOLEAN_OR_REOPT_ERROR:'+repr(exc)]);_json(bfolder/'RESULT.json',br)
   receipt['attempts'].append(br)
  elif pairs:
   receipt['attempts'].append(dict(candidate=i,alpha=p['alpha'],method='EMBEDDED_EXACT_BOOLEAN',status='NOT_RUN_FIXED_BUDGET',reasons=['NOT_RUN_FIXED_BUDGET'],accepted=False,source_shared_candidate=str(folder/'REJECTED_SHARED.npz')))
 if chosen is not None:receipt.update(status='ACCEPTED_CONNECTED_NEW_GEOMETRY',accepted=True,selected_objective=best,anatomical_stalk_restored=False);return finish(chosen)
 return finish(body)
