"""Compact observation-only tables; optional same-P0 007 native reevaluation.

No GT geometry, GT manifest, shape scores or alignment transform is read here.
"""
from pathlib import Path
import sys,json,csv,argparse,hashlib
import numpy as np
T=Path(__file__).resolve().parents[1]
H=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-R1-GROWTH-007/experiments/TASK-V6-R1-CONTOUR-SPARSE-HERO-GROWTH-007')

def read(p,default=None):
 p=Path(p)
 return json.loads(p.read_text())if p.exists()else default

def table(name,rows):
 p=T/'evidence'/name;p.parent.mkdir(exist_ok=True,parents=True)
 keys=list(dict.fromkeys(k for r in rows for k in r))
 with p.open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=keys or ['status'],lineterminator='\n');w.writeheader()
  for r in rows:w.writerow({k:json.dumps(v,ensure_ascii=False)if isinstance(v,(dict,list,tuple))else v for k,v in r.items()})

def scalars(d,prefix=''):
 return {prefix+k:v for k,v in d.items()if not isinstance(v,(dict,list))}

def view_summary(ev,role):
 rows=[f for f in ev.get('frames',[])if f.get('role')==role]
 out={role+'_N':len(rows)}
 out[role+'_boundary_at_missing_penalty_N']=sum(f.get('Boundary_MAE_px')==max(f.get('native_shape',[float('inf')]))for f in rows)
 for k in ['IoU','Boundary_MAE_px','R_plus_N','R_minus_N']:
  values=[f[k]for f in rows if f.get(k)is not None]
  out[role+'_'+k+'_mean']=float(np.mean(values))if values else None
  out[role+'_'+k+'_N_evaluable']=len(values)
  if k=='Boundary_MAE_px':
   measured=[f[k]for f in rows if f.get(k)is not None and f[k]!=max(f.get('native_shape',[float('inf')]))]
   out[role+'_Boundary_penalized_mean_px']=out[role+'_'+k+'_mean']
   out[role+'_'+k+'_N_evaluable']=len(measured)
   if len(measured)!=len(rows):out[role+'_'+k+'_mean']=None
   out[role+'_Boundary_status']='EVALUABLE_ALL_FRAMES'if len(measured)==len(rows)and rows else'NOT_EVALUABLE_FULL_DENOMINATOR'
 return out

def normal_movement(folder):
 """Signed old-vertex displacement, not an anatomical/volume thickness claim."""
 a=dict(np.load(folder/'P0.npz'));b=dict(np.load(folder/'P2.npz'));V=a['V'];F=a['F'];N=np.zeros_like(V);tri=V[F];fn=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
 for j in range(3):np.add.at(N,F[:,j],fn)
 N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-15);active=np.intersect1d(np.unique(F),np.unique(b['F']));active=active[active<len(V)];d=b['V'][:len(V)]-V;signed=np.einsum('ij,ij->i',d,N)[active]
 return dict(normal_outward_max_mm=float(max(0,signed.max())),normal_inward_max_mm=float(max(0,-signed.min())),normal_outward_N_above_0p01mm=int((signed>.01).sum()),normal_inward_N_above_0p01mm=int((signed<-.01).sum()),normal_mean_mm=float(signed.mean()),old_active_material_vertex_N=len(active),normal_scope='Explicit old vertex IDs and outward P0 material normals; no inferred anatomical axis')

def common_objective(ev,cfg):
 """Recombine logged native terms with MAIN weights, including NO_ANCHORS.

 Different arm training objectives are not subtracted from one another.
 """
 parts=ev.get('parts',{});rows=parts.get('per_view',[])
 if not rows or parts.get('anchor_loss')is None:return None
 return float(sum(v['weight']*(v['region']+cfg['contour_weight']*v['contour'])for v in rows)+cfg['anchor_weight']*parts['anchor_loss'])


def ablation_row(folder):
 group=folder.parent.name;configuration=folder.name;main=folder.with_name(configuration.split('__')[0]);cfg=read(T/'config.json')['objective008'];row=dict(group=group,configuration=configuration,comparison='MAIN_P1_VS_ABLATION_P1',Body_stage='P1',growth_included=False,expected_optimizer_steps_per_arm=8)
 required=[main/'EVALUATION.json',folder/'EVALUATION.json',main/'P0.npz',folder/'P0.npz',main/'P1.npz',folder/'P1.npz',main/'STAGES.json',folder/'STAGES.json']
 if not all(p.exists()for p in required):return dict(row,status='NOT_EVALUABLE_MISSING_P1',missing=[str(p)for p in required if not p.exists()])
 p=np.load(main/'P0.npz');q=np.load(folder/'P0.npz');same={k:np.array_equal(p[k],q[k])for k in ['V','F','F_solid','b']};row['same_P0']=same
 counts={label:len(read(f/'STAGES.json',[]))for label,f in [('MAIN',main),('ABLATION',folder)]};row.update({k+'_actual_body_steps':v for k,v in counts.items()});comparable=all(same.values())and all(n==8 for n in counts.values());row['status']='SAME_P0_EQUAL_8_STEP_BODY_COMPARISON'if comparable else'NOT_COMPARABLE_P0_OR_STEP_BUDGET'
 for label,f in [('MAIN',main),('ABLATION',folder)]:
  evs=read(f/'EVALUATION.json');ev=evs.get('P1_NATIVE')
  if ev is None:row['status']='NOT_EVALUABLE_MISSING_P1_NATIVE';continue
  row[label+'_common_native_objective']=common_objective(ev,cfg);row[label+'_arm_training_native_objective']=ev.get('objective')
  for role in ['FIT','HOLDOUT']:row.update({label+'_'+k:v for k,v in view_summary(ev,role).items()})
  row.update({label+'_anchor_'+k:v for k,v in scalars(ev.get('anchors',{})).items()})
  p1=np.load(f/'P1.npz');p0=np.load(f/'P0.npz');move=np.linalg.norm(p1['V']-p0['V'],axis=1);row[label+'_max_displacement_mm']=float(move.max());row[label+'_mean_displacement_mm']=float(move.mean());row[label+'_added_faces']=len(p1['F'])-len(p0['F'])
  if row[label+'_added_faces']!=0:row['status']='NOT_COMPARABLE_P1_TOPOLOGY_CHANGED'
 if row['status']=='SAME_P0_EQUAL_8_STEP_BODY_COMPARISON':
  a,b=row.get('ABLATION_common_native_objective'),row.get('MAIN_common_native_objective');row['ABLATION_minus_MAIN_common_objective']=a-b if a is not None and b is not None else None
 return row


def engineering_debug():
 """Archived integration trials are engineering evidence, not 11 MAIN cases."""
 rows=[];candidates=[]
 for attempt in sorted(list((T/'runs').glob('integration_attempt*'))+list((T/'runs').glob('interrupted_attempt*'))):
  for folder in sorted((attempt/'results').glob('*/*')):
   if not folder.is_dir():continue
   identity=dict(scope='ENGINEERING_DEBUG_EXCLUDED_FROM_MAIN_DENOMINATOR',attempt=attempt.name,group=folder.parent.name,configuration=folder.name)
   failure=read(folder/'FAILURE.json');h=read(folder/'body/history.json',[]);rr=read(folder/'RESULT.json',{});row=dict(identity,status=rr.get('status','PARTIAL_INTEGRATION_RUN'),failure=failure,attempted_steps=len(h),accepted_steps=sum(bool(x.get('accepted'))for x in h),source=str(folder));count=0
   for p in sorted(folder.rglob('candidates.json')):
    for c in read(p,[]):candidates.append(dict(identity,run=str(p.relative_to(folder).parent),**scalars(c),reasons=c.get('reasons'),source=str(p)));count+=1
   row['candidate_N']=count;rows.append(row)
 table('ENGINEERING_DEBUG_RUNS.csv',rows);table('ENGINEERING_DEBUG_CANDIDATES.csv',candidates)
 return rows


def summarize():
 main=[];abl=[];views=[];stages=[];candidates=[];grad=[];growth=[];physical=[];failures=[]
 expected=[T/'runs/results'/i['group']/i['configuration']for c in read(T/'CASES.json')['cases']for i in c['configurations']]
 extra=[p.parent for p in (T/'runs/results').glob('*/*/RESULT.json')if p.parent not in expected]
 for folder in expected+sorted(extra):
  identity=dict(group=folder.parent.name,configuration=folder.name);result=read(folder/'RESULT.json');failure=read(folder/'FAILURE.json');is_main='__'not in folder.name
  if result is None:
   row=dict(identity,status='FAILURE'if failure else'NOT_COMPLETED',failure=failure);(main if is_main else abl).append(row)
   if failure:failures.append(row)
  else:
   row=dict(identity,**{k:v for k,v in scalars(result).items()if k not in identity},**scalars(result.get('displacement',{}),'displacement_'),**normal_movement(folder))
   gg=read(folder/'GROWTH.json',{});p0=np.load(folder/'P0.npz');p2=np.load(folder/'P2.npz');row['topology_identity_changed']=not np.array_equal(p0['F'],p2['F']);row['growth_accepted_receipt']=bool(gg.get('accepted',False));row['growth_status']=gg.get('status');row['net_added_faces_is_not_topology_identity']=True
   evs=read(folder/'EVALUATION.json',{});final=evs.get('P2_NATIVE',evs.get('P2',{}));row.update(view_summary(final,'FIT'),**view_summary(final,'HOLDOUT'));row['final_objective']=final.get('objective');row['P0_objective']=evs.get('P0_NATIVE',evs.get('P0',{})).get('objective')
   for key,val in scalars(final.get('anchors',{})).items():row['anchor_'+key]=val
   (main if is_main else abl).append(row)
   if result['status'].startswith('REJECT')or result['status']=='NO_ACCEPTED_UPDATE':failures.append(dict(identity,status=result['status'],failure_scope='SCIENTIFIC_RESULT_RETAINED',source=str(folder/'RESULT.json')))
   for state,ev in evs.items():
    per={v['id']:v for v in ev.get('per_view',[])}
    for v in ev.get('frames',[]):views.append(dict(identity,state=state,native=ev.get('native'),boundary_status='NOT_EVALUABLE_AT_MISSING_BOUNDARY_PENALTY'if v.get('Boundary_MAE_px')==max(v.get('native_shape',[float('inf')]))else'MEASURED_BOUNDARY_DISTANCE',**scalars(v),**{'loss_'+k:z for k,z in scalars(per.get(v['id'],{})).items()if k!='id'}))
  for path in sorted(folder.rglob('history.json')):
   for h in read(path,[]):stages.append(dict(identity,run=str(path.relative_to(folder).parent),**scalars(h),reasons=h.get('reasons')))
  for path in sorted(folder.rglob('candidates.json')):
   for c in read(path,[]):candidates.append(dict(identity,run=str(path.relative_to(folder).parent),**scalars(c),reasons=c.get('reasons'),checks_file=str(path)))
  for path in sorted(folder.rglob('gradients_*.npz')):
   a=np.load(path,allow_pickle=True)
   if 'per_view_gradients'not in a:continue
   G=a['per_view_gradients'];ids=a['view_ids'];stat=a['view_stats'].tolist()if 'view_stats'in a else [{}for _ in ids]
   for uid,g,s in zip(ids,G,stat):
    norms=np.linalg.norm(g,axis=1);grad.append(dict(identity,run=str(path.relative_to(folder).parent),iteration=path.stem.rsplit('_',1)[-1],view=str(uid),gradient_weighted_norm=float(np.linalg.norm(g)),gradient_vertex_max=float(norms.max()),gradient_active_vertex_N=int((norms>1e-12).sum()),**scalars(s,'reported_'),source=str(path)))
  g=read(folder/'GROWTH.json',{})
  for a in g.get('attempts',[]):growth.append(dict(identity,**scalars(a),reasons=a.get('reasons'),mapping=a.get('mapping')))
  for name in ['P0','P1','P2']:
   ge=read(folder/('GEOMETRY_'+name+'.json'),{})
   for video,gg in ge.get('per_video',{}).items():
    rec=dict(identity,state=name,video=video,**scalars(gg));rec.update(scalars(gg.get('material_ring',{}),'CAD_'));rec.update(scalars(gg.get('reverse_CAD_inside_body')or{},'reverse_CAD_'));physical.append(rec)
 abl=[ablation_row(p)for p in sorted(extra)];debug=engineering_debug()
 for name,rows in [('MAIN_RESULTS.csv',main),('ABLATIONS.csv',abl),('VIEW_RESULTS.csv',views),('STAGES.csv',stages),('CANDIDATES.csv',candidates),('GRADIENT_STATS.csv',grad),('TOPOLOGY_CANDIDATES.csv',growth),('RING_BASE_TOPOLOGY.csv',physical),('FAILURES.csv',failures)]:table(name,rows)
 receipt=dict(GT_read=False,physical_groups=len(read(T/'CASES.json')['cases']),main_configuration_denominator=len(expected),completed_main=sum(r.get('status')not in ['FAILURE','NOT_COMPLETED']for r in main),pending_or_failed_main=sum(r.get('status')in ['FAILURE','NOT_COMPLETED']for r in main),observed_ablations=len(abl),engineering_debug_runs=len(debug),engineering_debug_in_main_denominator=False,ablation_domain='P1 body-only MAIN vs P1 ablation; same exact P0 and 8 true steps each; no growth',tables=['MAIN_RESULTS.csv','ABLATIONS.csv','VIEW_RESULTS.csv','STAGES.csv','CANDIDATES.csv','GRADIENT_STATS.csv','TOPOLOGY_CANDIDATES.csv','RING_BASE_TOPOLOGY.csv','FAILURES.csv','ENGINEERING_DEBUG_RUNS.csv','ENGINEERING_DEBUG_CANDIDATES.csv'],scope='Every declared MAIN configuration retained, including incomplete/failed; all candidate tables preserve rejected trials; no GT access')
 (T/'evidence/SUMMARY008.json').write_text(json.dumps(receipt,indent=2)+'\n');return receipt

def compare007():
 """Both finals evaluated through identical008 Domain native projection rules."""
 assert(T/'PREDICTION_FREEZE.json').exists(),'Same-P0 historical comparison only after prediction freeze'
 from bootstrap008 import load,CFG,asset,save
 from objective008 import Domain
 controls=read(T/'evidence/READONLY007.json');protected={r['path']:r['sha256']for r in controls['files']};rows=[]
 for c in read(T/'CASES.json')['cases']:
  for item in c['configurations']:
   folder=T/'runs/results'/item['group']/item['configuration'];old=H/'runs/results'/item['group']/item['configuration'];row=dict(group=item['group'],configuration=item['configuration'],GT_read=False)
   needed=[folder/'P0.npz',folder/'P2.npz',old/'P0.npz',old/'P2.npz',folder/'ANCHORS.json']
   if not all(p.exists()for p in needed):row.update(status='NOT_EVALUABLE_MISSING_OUTPUT',missing=[str(p)for p in needed if not p.exists()]);rows.append(row);continue
   try:
    for p in [old/'P0.npz',old/'P2.npz']:asset(p,protected[str(p)])
    p0=dict(np.load(folder/'P0.npz'));q0=dict(np.load(old/'P0.npz'));same={k:np.array_equal(p0[k],q0[k])for k in ['V','F','F_solid','b']};row['same_P0_fields']=same
    if not all(same.values()):raise ValueError('SAME_P0_BIT_IDENTITY_FAILED')
    d=load(item);anchors=read(folder/'ANCHORS.json');results={}
    for label,p in [('P0',folder/'P0.npz'),('007',old/'P2.npz'),('008',folder/'P2.npz')]:
     body=dict(np.load(p));dm=Domain(dict(d,body=body),anchors,CFG['objective008']);ev=dm.evaluate(body['V'],native=True);results[label]=ev;row[label+'_objective']=ev['objective']
     for role in ['FIT','HOLDOUT']:row.update({label+'_'+k:v for k,v in view_summary(ev,role).items()})
     for k,v in scalars(ev.get('anchors',{})).items():row[label+'_anchor_'+k]=v
    row['status']='EVALUATED_COMMON_008_NATIVE_DOMAIN';save(folder/'COMPARE007_NATIVE.json',dict(same_P0=same,source007=asset(old/'P2.npz'),source008=asset(folder/'P2.npz'),evaluations=results,GT_read=False,scope='Frozen predictions, original008 anchors/frames/source budgets; no fitting or selection'))
   except Exception as exc:row.update(status='NOT_EVALUABLE',failure=repr(exc))
   rows.append(row);table('COMPARE007_NATIVE.csv',rows)
 return rows

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--compare007',action='store_true');a=p.parse_args()
 if a.compare007:compare007()
 print(json.dumps(summarize(),ensure_ascii=False))
