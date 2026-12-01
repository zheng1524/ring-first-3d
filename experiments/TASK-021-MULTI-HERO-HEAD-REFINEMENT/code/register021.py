"""One multi-source registration round using unchanged 018 pair/ownership kernels."""
from common021 import *
import argparse

def evaluate_candidate(m,meta,refs,refmeta,cfg,ABarea):
 m=attach(m,cfg['sample_faces']);links=[];proposals=[];all_support=[]
 for ref,rm in zip(refs,refmeta):
  p=geo.pair_support(ref,m,ref['samples'],m['samples'],cfg);uv=p['uv'];split=((np.floor(uv[:,0]/cfg['block_px'])+np.floor(uv[:,1]/cfg['block_px'])).astype(int)%2)==0
  train=p['stable']&split;val=p['stable']&~split;valid=train.sum()>=cfg['min_fit_samples'] and val.sum()>=cfg['min_fit_samples']
  proposed=float(np.median((p['native_z']-p['hit'])[train])) if train.any() else None
  link=dict(reference=rm['source_id'],train_N=int(train.sum()),validation_N=int(val.sum()),reliable=bool(valid),proposed_candidate_ray_axial_mm=proposed,shared_parents_N=len(set(map(tuple,meta['parents']))&set(map(tuple,rm['parents']))))
  links.append(link);all_support.append((p,train,val))
  if valid:proposals.append((p['native_z']-p['hit'])[train])
 reasons=[]
 if not proposals:reasons.append('NO_RELIABLE_STABLE_CONNECTION');delta=0.
 else:delta=geo.bounded_increment(meta['old_bias_mm'],float(np.median(np.concatenate(proposals))),cfg['delta_bound_mm'],cfg['total_axial_bound_mm'])
 vals=[l['proposed_candidate_ray_axial_mm'] for l in links if l['reliable']]
 spread=max(vals)-min(vals) if vals else float('nan')
 if len(vals)>1 and spread>.20:reasons.append('INCONSISTENT_REFERENCE_OFFSETS_IN_CANDIDATE_RAYS')
 corrected=attach(dict(m,V=geo.apply_axial(m['V'],m['C'],delta)),cfg['sample_faces'])
 for link,(pair,train,val) in zip(links,all_support):
  if not link['reliable']:continue
  # Frozen support and native C rays; all reference measurements expressed in C's depth.
  residual=(pair['native_z']-delta-pair['hit'])[train|val];v=(pair['native_z']-delta-pair['hit'])[val]
  link.update(corrected_abs_median_mm=float(np.median(abs(residual))),corrected_abs_P95_mm=float(np.percentile(abs(residual),95)),validation_abs_median_mm=float(np.median(abs(v))))
  if link['corrected_abs_median_mm']>.20 or link['corrected_abs_P95_mm']>.40:reasons.append('POSTCORRECTION_FIRST_HIT_MISMATCH')
 owners=[geo.ownership(ref,corrected,cfg) for ref in refs];novel=trusted_new_mask(owners);conflict=np.logical_or.reduce([o['conflict'] for o in owners]);duplicate=np.logical_or.reduce([o['duplicate'] for o in owners]);area=trimesh.Trimesh(corrected['V'],corrected['F'],process=False).area_faces
 gain=float(area[novel].sum());conflict_area=float(area[conflict].sum());minimum=max(.30,.01*ABarea)
 if gain<minimum:reasons.append('INSUFFICIENT_INCREMENTAL_TRUSTED_AREA')
 if conflict_area/max(1e-12,area.sum())>.25:reasons.append('EXCESS_CONTRADICTORY_AREA')
 result=dict(source_id=meta['source_id'],target_raw=meta['target_raw'],video=meta['video'],accepted=not reasons,reasons=sorted(set(reasons)),increment_mm=delta,old_bias_mm=meta['old_bias_mm'],cumulative_mm=meta['old_bias_mm']+delta,unique_area_mm2=gain,conflict_area_mm2=conflict_area,duplicate_area_mm2=float(area[duplicate].sum()),unknown_or_partial_area_mm2=float(area[~novel&~conflict&~duplicate].sum()),minimum_unique_mm2=minimum,reference_offset_spread_mm=spread,stable_samples_N=sum(l['train_N']+l['validation_N'] for l in links if l['reliable']),reliable_links_N=len(vals),connection_certainty='MULTI_EDGE_CHECKED' if len(vals)>1 else ('SINGLE_EDGE_UNCERTAIN' if len(vals)==1 else 'NO_EDGE'),shared_parents_N=sum(l['shared_parents_N'] for l in links),links=links)
 return corrected,novel,result

def split_AB(surface,source):
 ids=np.flatnonzero(surface['face_source']==source);F=surface['F'][ids];used,inv=np.unique(F,return_inverse=True)
 return dict(V=surface['V'][used],F=inv.reshape(-1,3),original_face_id=surface['original_face_id'][ids],original_vertex_id=surface['original_vertex_id'][used])
def main(run):
 check_freeze(run,'INPUT_FREEZE.json');cfg=read(run/'CONFIG018.json');statuses=[]
 for case in CASES:
  f=run/case['id'];out=f/'registration';out.mkdir(exist_ok=False);delivery=f/'delivery';delivery.mkdir(exist_ok=True)
  if (f/'FAILED.json').exists():statuses.append(dict(case=case['id'],status='INPUT_MISSING'));continue
  catalog=read(f/'SOURCES.json');pool=[r for r in catalog if r['status']=='ELIGIBLE_LOADED'];selected=[next(r for r in pool if r['label']==x) for x in ['A','B']];refs=[attach(dict(np.load(f/r['file'])),cfg['sample_faces']) for r in selected];surface=dict(np.load(f/'AB_SURFACE.npz'));area=geo.area(surface);meshes=[split_AB(surface,i) for i in range(2)];keeps=[np.ones(len(m['F']),bool) for m in meshes];attempts=[]
  for label in ['C','D']:
   choices=[]
   for meta in pool:
    if meta['source_id'] in {r['source_id'] for r in selected}:continue
    m=dict(np.load(f/meta['file']));corrected,keep,result=evaluate_candidate(m,meta,refs,selected,cfg,area);result['stage']=label;attempts.append(result)
    if result['accepted']:choices.append((result,meta,corrected,keep))
   if not choices:break
   result,meta,m,keep=max(choices,key=lambda x:(x[0]['unique_area_mm2'],x[0]['stable_samples_N'],-x[0]['shared_parents_N'],x[0]['source_id']))
   adopted=dict(meta,label=label,increment_mm=result['increment_mm'],registration=result);selected.append(adopted);refs.append(m);meshes.append(m);keeps.append(keep);np.savez_compressed(out/(label+'_ALIGNED_FULL.npz'),**{k:v for k,v in m.items() if isinstance(v,np.ndarray)});np.savez_compressed(out/(label+'_MASK.npz'),novel=keep)
  merged=geo.merge_sources(meshes,keeps);nAB=len(surface['F']);np.testing.assert_array_equal(merged['F'][:nAB],surface['F']);np.testing.assert_allclose(merged['V'][:len(surface['V'])],surface['V'],atol=1e-12,rtol=0);np.testing.assert_array_equal(merged['original_face_id'][:nAB],surface['original_face_id']);np.savez_compressed(f/'MULTI_SURFACE.npz',**merged)
  np.savez_compressed(f/'SOURCE_CAMERAS.npz',C=np.array([m['C'] for m in refs]));np.savez_compressed(f/'AB_CAMERAS.npz',C=np.array([m['C'] for m in refs[:2]]))
  for label,m in zip(['A','B'],refs[:2]):np.savez_compressed(f/(label+'_BACKGROUND.npz'),P=m['background'])
  export(delivery/'AB_surface.ply',surface,COLORS[surface['face_source']]);export(delivery/'MULTI_surface.ply',merged,COLORS[merged['face_source']]);np.savez_compressed(delivery/'SOURCE_MAPPING.npz',**{k:v for k,v in merged.items() if k not in ['V','F']})
  closure=[]
  for i in range(len(refs)):
   for j in range(i+1,len(refs)):
    if j<2:continue
    p=geo.pair_support(refs[i],refs[j],refs[i]['samples'],refs[j]['samples'],cfg);ok=p['stable'];r=(p['native_z']-p['hit'])[ok];closure.append(dict(reference=selected[i]['label'],source=selected[j]['label'],stable_N=int(ok.sum()),median_abs_mm=float(np.median(abs(r))) if len(r) else None,P95_abs_mm=float(np.percentile(abs(r),95)) if len(r) else None,scope='common world geometry projected into source own camera rays; never compare two camera-axis scalars directly'))
  save(out/'ATTEMPTS.json',attempts);save(out/'SELECTED.json',selected);save(out/'CLOSURE.json',closure)
  row=dict(case=case['id'],available_N=len(catalog),eligible_N=sum(r['eligible'] for r in catalog),loaded_N=len(pool),registration_success_N=len({r['source_id'] for r in attempts if r['accepted']}),selected_N=len(selected),status='MULTI_SOURCE' if len(selected)>2 else 'ONLY_TWO_SOURCES',AB_area_mm2=area,multi_area_mm2=geo.area(merged),added_trusted_area_mm2=geo.area(merged)-area,AB_identity='same faces/IDs/vertices to 1e-12 mm');statuses.append(row);print(row,flush=True)
 save(run/'REGISTRATION_STATUS.json',statuses);check_freeze(run,'INPUT_FREEZE.json');paths=[p for p in run.rglob('*') if p.is_file() and 'upstream' not in p.relative_to(run).parts];frozen(run,'SURFACE_FREEZE.json',paths,dict(GT_read=False,HOLDOUT_decoded=False,downstream_head_used=False,P1_scope='historical stable region flags only; no head or GT used for C/D'))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,default=TASK21/'run');main(p.parse_args().run)
