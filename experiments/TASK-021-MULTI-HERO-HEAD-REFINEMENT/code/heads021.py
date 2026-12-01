"""Exactly two new baseline fits and six FIT-only 2D updates when C is unavailable."""
from common021 import *
from fit019 import surface_features,estimate_base,load_fit,fit_body
from capture019 import install_guard
from arcs021 import select,extra_objective
from scipy.spatial import cKDTree
import argparse

def extended_features(surface,cameras,cfg,anchor):
 f=surface_features(surface,cameras,cfg)
 for owner in [0,1]:
  ids=np.flatnonzero(f['owner']==owner);ref=np.flatnonzero(anchor['owner']==owner);j=cKDTree(anchor['P'][ref]).query(f['P'][ids])[1];f['head'][ids]=anchor['head'][ref[j]]
 ids=np.flatnonzero(f['owner']>=2);f['head'][ids]=extension_head_gate(f['P'][ids],f['curvature'][ids],f['reliable_inward'][ids],anchor['P'][anchor['head']])
 return f

def write_head(dest,body,rec):
 dest.mkdir(exist_ok=False);check=mesh_checks(body);assert check['watertight'] and check['winding_consistent'] and check['volume_mm3']>0 and check['components_N']==1,check
 np.savez_compressed(dest/'HEAD.npz',**body);save(dest/'FIT.json',rec);save(dest/'CHECK.json',check);export(dest/'head.ply',body)

def main(run):
 assert not (run/'PREDICTION_FREEZE.json').exists();check_freeze(run,'SURFACE_FREEZE.json');cfg=read(ROOT/'experiments/TASK-019-FROZEN-HERO-SOLID-FIT/config.json');cfg.update(cases=CASES,source_max_N=4);save(run/'CONFIG021.json',cfg)
 frames=sum([read(run/c['id']/'FRAMES.json') for c in CASES],[]);seen,blocked=install_guard(frames);statuses=read(run/'HEAD_STATUS.json') if (run/'HEAD_STATUS.json').exists() else []
 for k,case in enumerate(CASES):
  f=run/case['id'];dest=f/'heads'
  if (dest/'CELLS.json').exists():
   assert any(r['case']==case['id'] for r in statuses);print(case['id'],'RESUME_PRESERVED_NO_REFIT',flush=True);continue
  dest.mkdir(exist_ok=True);surface=dict(np.load(f/'AB_SURFACE.npz'));cameras=np.load(f/'AB_CAMERAS.npz')['C'];fit=load_fit(f,cfg)
  if (dest/'AB_BASE/HEAD.npz').exists():
   features=dict(np.load(dest/'AB_FEATURES.npz'));base=read(dest/'BASE.json');body=dict(np.load(dest/'AB_BASE/HEAD.npz'));rec=read(dest/'AB_BASE/FIT.json')
  elif k<4:
   features=dict(np.load(T19/'run'/case['id']/'prediction/FEATURES.npz'));base=read(T19/'run'/case['id']/'prediction/BASE.json');body=dict(np.load(T20/'run'/case['id']/'prediction/HEAD.npz'));rec=read(T20/'run'/case['id']/'prediction/FIT.json');rec['baseline_provenance']=dict(path=str(T20/'run'/case['id']/'prediction/HEAD.npz'),sha256=sha(T20/'run'/case['id']/'prediction/HEAD.npz'),refit=False)
  else:
   features=surface_features(surface,cameras,cfg);base=estimate_base(f,features,cameras,cfg);print(case['id'],'NEW_BASE_FIT',flush=True);body,rec=fit_body(features,base,fit,cfg);rec['baseline_provenance']=dict(method='unchanged020',refit=True)
  if not (dest/'AB_BASE/HEAD.npz').exists():
   np.savez_compressed(dest/'AB_FEATURES.npz',**features);save(dest/'BASE.json',base);write_head(dest/'AB_BASE',body,rec)
  selection=read(f/'arcs/SELECTION.json') if (f/'arcs/SELECTION.json').exists() else select(f,fit['views'],np.array(rec['p'])[:3]);print(case['id'],'ARCS',selection['selected_indices'],'angles',selection['selected_max_angle_deg'],flush=True)
  if selection['selected_indices']:
   extra=extra_objective(f,fit['views'],surface,np.array(base['plane']),selection,'AB');new,nrec=fit_body(features,base,fit,cfg,extra_residual=extra,start_parameters=np.array(rec['p']));np.testing.assert_allclose(nrec['Q0'],rec['Q0'],atol=1e-12);nrec.update(method='020 objective plus frozen actual head arc probabilities and local HERO first depth; warm start row baseline',selection_sha256=sha(f/'arcs/SELECTION.json'));write_head(dest/'AB_2D',new,nrec);arc_status='UPDATED_ON_REAL_ARCS'
  else:new=body;arc_status='NOT_EVALUABLE_NO_ELIGIBLE_REAL_HEAD_ARC';save(dest/'NO_2D_UPDATE.json',dict(status=arc_status,reason='No FIT frame has >=24 observed head arc points under frozen policy. Baseline retained; no update executed.'))
  selected=read(f/'registration/SELECTED.json');cells=dict(AB_BASE='AB_BASE',AB_2D='AB_2D' if selection['selected_indices'] else 'AB_BASE')
  if len(selected)==2:cells.update(MULTI_BASE='AB_BASE',MULTI_2D=cells['AB_2D'])
  else:
   ms=dict(np.load(f/'MULTI_SURFACE.npz'));mf=extended_features(ms,np.load(f/'SOURCE_CAMERAS.npz')['C'],cfg,features);np.savez_compressed(dest/'MULTI_FEATURES.npz',**mf);mb,mr=fit_body(mf,base,fit,cfg);write_head(dest/'MULTI_BASE',mb,mr);extra=extra_objective(f,fit['views'],ms,np.array(base['plane']),selection,'MULTI');nb,nr=fit_body(mf,base,fit,cfg,extra_residual=extra,start_parameters=np.array(mr['p']));write_head(dest/'MULTI_2D',nb,nr);cells.update(MULTI_BASE='MULTI_BASE',MULTI_2D='MULTI_2D')
  save(dest/'CELLS.json',cells);row=dict(case=case['id'],cells=cells,only_two_sources=len(selected)==2,arc_status=arc_status,selected_2D_N=len(selection['selected_indices']),baseline_volume=mesh_checks(body)['volume_mm3'],updated_volume=mesh_checks(new)['volume_mm3']);statuses.append(row);save(run/'HEAD_STATUS.json',statuses);print(row,flush=True)
 save(run/'HEAD_IO.json',dict(accessed=sorted(set(seen)),blocked_HOLDOUT_paths_N=len(blocked),P0_P1_read=False,GT_read=False));save(run/'KERNELS_HEAD.json',KERNELS)
 check_freeze(run,'SURFACE_FREEZE.json');paths=[p for p in run.rglob('*') if p.is_file() and 'upstream' not in p.relative_to(run).parts];frozen(run,'PREDICTION_FREEZE.json',paths,dict(GT_read=False,HOLDOUT_decoded=False,physical_entities_N=6,FIT_N=80,HOLDOUT_N=20,code={str(p.relative_to(ROOT)):sha(p) for p in list((TASK21/'code').glob('*.py'))+[ROOT/'experiments/TASK-019-FROZEN-HERO-SOLID-FIT/code/fit019.py']}));print('ALL SIX PREDICTIONS FROZEN',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,default=TASK21/'run');main(p.parse_args().run)
