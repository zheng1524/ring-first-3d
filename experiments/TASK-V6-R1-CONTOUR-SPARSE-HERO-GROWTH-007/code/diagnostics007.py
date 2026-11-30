"""Additive fixed-domain raw-HERO/contour diagnostics; no prediction selection.

Uses frozen007 receipts and unchanged005 correspondence/geometry kernels.
Post-fit HERO residuals are deliberately not substituted for raw Body scores.
"""
from bootstrap007 import *
from objective005 import Domain
from posthero007 import expected_outputs,verify_prediction
from freeze005 import table
import argparse


def _stats(x,prefix):
 x=np.asarray(x,float)
 return {prefix+'_N':len(x),prefix+'_MAE_mm':float(np.mean(abs(x)))if len(x)else None,prefix+'_P95_mm':float(np.percentile(abs(x),95))if len(x)else None}


def compare_valid(a,b):
 va=np.asarray(a['valid'],bool);vb=np.asarray(b['valid'],bool);assert va.shape==vb.shape
 both=va&vb
 return dict(fixed_N=len(va),P0_valid_N=int(va.sum()),final_valid_N=int(vb.sum()),P0_missing_N=int((~va).sum()),final_missing_N=int((~vb).sum()),common_valid_N=int(both.sum()),lost_N=int((va&~vb).sum()),gained_N=int((~va&vb).sum()),missing_both_N=int((~va&~vb).sum()),**_stats(a['residual'][both],'common_P0'),**_stats(b['residual'][both],'common_final'),**_stats(a['residual'][va],'conditional_P0'),**_stats(b['residual'][vb],'conditional_final'))


def audit(out):
 frozen=verify_prediction(out);r=read(out/'RESULT.json');data=load(r['input']);dm=Domain(data);raw=read(out/'RAW_HERO_EVALUATION.json');tag=dict(group=r['group'],configuration=out.name,status=r['status'],control=r['control']);depth={};arrays={}
 for state in ['P0','P2']:
  body=dict(np.load(out/(state+'.npz')));dm.F=np.asarray(body['F_solid']);dm.cap=np.asarray(body['inferred_base_faces'],bool);corr,_=dm.correspondences(body['V'],body['b']);depth[state]=corr;arrays[state]=[dict(valid=a['valid'],residual=a['axial_z']+body['b'][i]-s['D'])for i,(s,a)in enumerate(zip(dm.sources,corr))]
 source=[];conflicts=[];frames=[];ring=[];summary=[]
 for i,s in enumerate(dm.sources):
  role='FIT'if dm.source_fit[i]else'HOLDOUT';a,b=arrays['P0'][i],arrays['P2'][i];z=np.asarray(s['D'])-dm.b0[i];cad=s['cad_z005'];X=corrected_points(s['rays'],s['D'],dm.b0[i]);base=data['base'];pl=np.asarray(base['plane'])if base.get('apply')else None
  identity=dict(source_index=i,source_id=s['meta']['source_id'],case=s['meta']['case'],role=role)
  conflict=dict(**tag,**identity,fixed_N=len(z),raw_native_nonpositive_N=int((np.asarray(s['D'])<=0).sum()),b003_corrected_nonpositive_N=int((z<=0).sum()),raw_native_Ring_occluded_N=int((s['D']>=cad-.05).sum()),b003_corrected_Ring_occluded_N=int((z>=cad-.05).sum()),b003_base_wrong_side_N=int((X@pl[:3]+pl[3]<0).sum())if pl is not None else None,raw_source_path=s['meta']['source']['native_depth'],raw_source_sha256=s['meta']['source']['native_sha256'],raw_depth_sha256=hashlib.sha256(np.asarray(s['D']).tobytes()).hexdigest(),b003_mm=float(dm.b0[i]),scope='Frozen raw D and b003; conflicts retained, not deleted or whole-patch veto')
  conflicts.append(conflict);source.append(dict(**tag,**identity,**compare_valid(a,b),P0_body_cap_N=raw['P0']['depth'][i]['cap_N'],final_body_cap_N=raw['final']['depth'][i]['cap_N']))
 for name,ev in raw.items():
  if name not in ['P0','final']:continue
  for f in ev['frames']:
   row=dict(**tag,state=name,case=f['case'],frame=f['frame'],role=f['role'],fixed_N=f['fixed_N'],foreground_fixed_N=f['foreground_fixed_N'],missing_N=f['missing_N'],IoU=f['IoU'],mask_loss=f['mask_loss'])
   for kind,v in f['PQ'].items():row.update({kind+'_'+k:x for k,x in v.items()})
   frames.append(row)
 for state,rr in read(out/'RING_IMAGES.json').items():
  for row in rr:ring.append(dict(**tag,state=state,**row))
 for role in ['FIT','HOLDOUT','ALL']:
  ids=[i for i in range(len(dm.sources))if role=='ALL'or ('FIT'if dm.source_fit[i]else'HOLDOUT')==role]
  def concatenate(state,key):return np.concatenate([arrays[state][i][key]for i in ids])if ids else np.empty(0,bool if key=='valid'else float)
  a={k:concatenate('P0',k)for k in ['valid','residual']};b={k:concatenate('P2',k)for k in ['valid','residual']}
  summary.append(dict(**tag,role=role,source_N=len(ids),**compare_valid(a,b),independent_unit='physical group; sources/rays are correlated'))
 result=dict(**tag,**r['displacement'],optimizer_steps=r['optimizer_steps'],source_N=r['source_N'],anchor_N=r['anchor_N'],added_vertex_N=r['added_vertex_N'],added_material_face_N=r['added_material_face_N'],P0_raw_complete_objective=raw['P0']['summary']['objective'],final_raw_complete_objective=raw['final']['summary']['objective'],P0_FIT_IoU=raw['P0']['summary']['FIT_IoU'],final_FIT_IoU=raw['final']['summary']['FIT_IoU'],P0_HOLDOUT_IoU=raw['P0']['summary']['HOLDOUT_IoU'],final_HOLDOUT_IoU=raw['final']['summary']['HOLDOUT_IoU'],P0_FIT_PQ_px=raw['P0']['summary']['FIT_PQ_px'],final_FIT_PQ_px=raw['final']['summary']['FIT_PQ_px'])
 growth=read(out/'GROWTH.json');result['growth_status']=growth['status'];anchors=read(out/'ANCHORS.json');result['anchor_missing_regions']='|'.join(anchors['coverage']['missing_regions']);ev=read(out/'EVALUATION.json');result['P0_sparse_anchor_MAE_mm']=ev['P0']['anchors']['MAE_mm'];result['final_sparse_anchor_MAE_mm']=ev['P2']['anchors']['MAE_mm'];result['P0_sparse_anchor_missing_N']=ev['P0']['anchors']['missing_N'];result['final_sparse_anchor_missing_N']=ev['P2']['anchors']['missing_N']
 if(out/'SWEEP_SELECTED.json').exists():
  g=read(out/'SWEEP_SELECTED.json');result.update(exposed_stalk_length_mm=g['lengths'].get('exposed_stalk_length_mm'),length_status=g['lengths'].get('status'),cross_section_semiaxes_min_mm=g['cross_section_semiaxes_min_mm'],cross_section_semiaxes_max_mm=g['cross_section_semiaxes_max_mm'])
 else:result.update(exposed_stalk_length_mm=None,length_status='NO_ACCEPTED_STALK_GEOMETRY')
 stages=[]
 for block in read(out/'STAGES.json'):
  for trial in block['trials']:stages.append(dict(**tag,stage=block['stage'],actual_optimizer_steps=block['steps'],alpha=trial['alpha'],accepted=trial['accepted'],reasons='|'.join(trial['reasons']),objective=trial['summary']['objective']))
 for trial in growth.get('gate_trials',[]):stages.append(dict(**tag,stage='BSPLINE_SWEEP',actual_optimizer_steps=None,candidate=trial['candidate'],accepted=trial['accepted'],reasons='|'.join(trial['reasons']),objective=trial['summary']['objective']))
 assert sha(out/'P2.npz')==frozen['mesh']['sha256']
 return dict(result=result,sources=source,conflicts=conflicts,frames=frames,ring=ring,summary=summary,stages=stages)


def main():
 p=argparse.ArgumentParser();p.add_argument('--group');a=p.parse_args();outputs=expected_outputs(a.group);rows={k:[]for k in ['results','sources','conflicts','frames','ring','summary','stages']}
 for out in outputs:
  print('DIAGNOSTIC',out.parent.name,out.name,flush=True);x=audit(out);rows['results'].append(x.pop('result'))
  for k,v in x.items():rows[k].extend(v)
 folder=T7/'evidence/diagnostics007'/('ALL'if not a.group else a.group)
 for k,v in rows.items():table(folder/(k+'.csv'),v)
 save(folder/'DIAGNOSTICS.json',dict(scope='ALL_EXPECTED'if not a.group else'PARTIAL_COMPLETED_GROUP',physical_entities=len({o.parent.name for o in outputs}),configuration_N=len(outputs),GT_read=False,predictions_changed=False,source=asset(Path(__file__)),**rows))
 if not a.group:
  for filename,k in [('FINAL_RESULTS.csv','results'),('RAW_HERO_COMMON_DOMAIN.csv','sources'),('HERO_CONFLICT_SOURCES.csv','conflicts'),('FRAME_RESULTS.csv','frames'),('STAGES.csv','stages')]:table(T7/'evidence'/filename,rows[k])
 print('DIAGNOSTICS_SAVED',folder,flush=True)

if __name__=='__main__':main()
