"""Boundary adapters for frozen 021 heads and existing 022 part/stalk stages."""
from pathlib import Path
import sys,os,argparse
TASK=Path(__file__).resolve().parents[1];ROOT=TASK.parents[1]
sys.path.insert(0,str(ROOT/'experiments/TASK-022-FROZEN-HEAD-STALK-PILOT/code'))
from common022 import *
from fit019 import load_fit,projection_metrics
SOURCE22=TASK22
TASK=Path(__file__).resolve().parents[1]

def capture(case):
 name=case['id'];work=TASK/'work'/name;run=work/'run';f=run/name;f.mkdir(parents=True,exist_ok=True);(f/'delivery').mkdir(exist_ok=True)
 if (run/'INPUT_FREEZE.json').exists():check_freeze(run,'INPUT_FREEZE.json');return work,run,f
 src=T21/'run'/name if case['phase']=='existing' else TASK/'head_inputs'/name
 cells=read(src/'heads/CELLS.json');chosen=cells['AB_2D'];X=dict(np.load(src/'heads/AB_FEATURES.npz'));trusted=X['head']&X['reliable_inward'];quality={}
 for cell in set(['AB_BASE',chosen]):
  m=dict(np.load(src/'heads'/cell/'HEAD.npz'));d=signed_distance(m,X['P'][trusted]);quality[cell]=float(np.mean(d<=.12)) if len(d) else None
 fallback=quality[chosen] is not None and quality['AB_BASE']-quality[chosen]>.05
 if fallback:chosen='AB_BASE'
 save(f/'HEAD_SELECTION.json',dict(selected=chosen,quality=quality,update_rejected=fallback,rule='Reject update if trusted HERO inclusion drops by more than 5 percentage points; same FIT-only gate for all new decisions',GT_used=False))
 files={'HEAD.npz':f'heads/{chosen}/HEAD.npz','HEAD_FIT.json':f'heads/{chosen}/FIT.json','FEATURES.npz':'heads/AB_FEATURES.npz','BASE.json':'heads/BASE.json','AB_SURFACE.npz':'AB_SURFACE.npz','AB_CAMERAS.npz':'AB_CAMERAS.npz','CELLS.json':'heads/CELLS.json','FRAMES.json':'FRAMES.json','CAD_INDEX.json':'CAD_INDEX.json','SOURCES.json':'registration/SELECTED.json'}
 original={};receipt=read(T21/'run/PREDICTION_FREEZE.json') if case['phase']=='existing' else None
 for label,rel in files.items():
  p=src/rel
  if receipt:assert sha(p)==receipt['files'][name+'/'+rel],str(p)
  shutil.copy2(p,f/label);original[str(p)]=sha(p)
 sources=read(f/'SOURCES.json');held={(r['case'],int(r['id'].split('_')[-1])) for r in read(f/'FRAMES.json') if r['role']=='HOLDOUT'}
 for s in sources:
  assert not held&set(map(tuple,s['parents']));p=src/s['file'];assert sha(p)==s['sha256'];shutil.copy2(p,f/(s['label']+'_NATIVE.npz'));obs=s['meta']['observations'];assert sha(obs['path'])==obs['sha256'];shutil.copy2(obs['path'],f/(s['label']+'_OBS.npz'));original[str(p)]=sha(p);original[obs['path']]=obs['sha256']
 for ring in read(f/'CAD_INDEX.json').values():shutil.copy2(src/ring,f/ring);original[str(src/ring)]=sha(src/ring)
 shared=set(map(tuple,sources[0]['parents']))&set(map(tuple,sources[1]['parents']));save(f/'INPUT.json',dict(case=case,sources=sources,shared_parent_N=len(shared),source_independence=dict(videos=sorted({s['video'] for s in sources}),shared_parents=sorted(shared),independent_lesion_N=1),files=original))
 cfg=read(SOURCE22/'run/CONFIG.json');cfg.update(cases=[case],tube_max_candidates=1);save(run/'CONFIG.json',cfg);freeze(run,'INPUT_FREEZE.json',dict(original_files=original,GT_read=False,HOLDOUT_decoded=False));return work,run,f

def parts(case,work,run):
 import parts_descriptors022 as desc,parts022 as part
 desc.TASK22=work;desc.CASES=[case];desc.main()
 # The reused classifier's historical run verifier is replaced by this task's input verifier.
 part.TASK22=work;part.OUT=work/'parts_review';part.CASES=[case]
 part.verify_prediction=lambda _:check_freeze(run,'INPUT_FREEZE.json')
 (part.OUT/'PLAN.md').write_text((TASK/'PLAN.md').read_text())
 part.main()

def predict(case):
 work,run,f=capture(case);dest=f/'prediction';dest.mkdir(exist_ok=True)
 if (run/'PREDICTION_FREEZE.json').exists():check_freeze(run,'PREDICTION_FREEZE.json');return
 if case['id'] in ['Ip103_R5','Ip20_R10_005'] and case['phase']=='existing':
  src=SOURCE22/'connected_prior/run'/case['id']/'prediction/FINAL.npz';audit=read(SOURCE22/'final_gt_audit'/f"{case['id']}_AUDIT.json");assert sha(src)==audit['final_npz_sha256'];shutil.copy2(src,dest/'FINAL.npz');save(dest/'RESULT.json',dict(status='REUSED_USER_ACCEPTED_CONNECTED_FINAL',new_fits_N=0,source=str(src),sha256=sha(src),GT_used=False,historical_GT_exposure=True));freeze(run,'PREDICTION_FREEZE.json',dict(GT_read=False,HOLDOUT_decoded=False,historical_exposure=True));return
 checkpoint=guard(read(f/'FRAMES.json'),run,'PARTS');parts(case,work,run);checkpoint()
 M=np.load(work/'parts_review'/case['id']/'PARTS_MAPPING.npz');ids=np.flatnonzero(M['sample_class']==1);summary=read(work/'parts_review'/case['id']/'SUMMARY.json')
 if not len(ids):
  shutil.copy2(f/'HEAD.npz',dest/'FINAL.npz');save(dest/'RESULT.json',dict(status='HEAD_ONLY_NO_INDEPENDENT_MORPHOLOGY',candidate_N=0,new_coarse_fits_N=0,parts=summary,GT_used=False,HOLDOUT_used=False))
 else:
  import approved_run022 as approved
  from approved_proposal022 import propose_approved
  from connect_prior022 import extend_to_head
  from evidence022 import tube_classes
  # Select one independently localized region, not a union of distant residuals.
  regions=summary['candidate_regions'];best=max(regions,key=lambda r:r['original_face_area_mm2']);keep=M['sample_part']==best['region'];original=dict(M);original['sample_class']=np.where(keep,1,np.where(M['sample_class']==0,0,2));original['face_class']=np.where(M['face_part']==best['region'],1,np.where(M['face_class']==0,0,2));np.savez_compressed(work/'parts_review'/case['id']/'PARTS_MAPPING.npz',**original)
  save(run/'USER_APPROVAL.json',dict(parts={case['id']:sha(work/'parts_review'/case['id']/'PARTS_MAPPING.npz')},basis='User authorized same evidence-based pipeline and connectedness prior; not unconditional stalk adoption'))
  approved.CASES=[case];approved.TASK22=work
  if not (work/'code').exists():(work/'code').symlink_to(SOURCE22/'code',target_is_directory=True)
  def freeze_one(folder,name,extra):
   extra.update(cases_N=1,new_coarse_fits_N=1)
   return freeze(folder,name,extra)
  approved.freeze=freeze_one
  def proposal(X,ids,body,model,base,cache=None):
   tube,p=propose_approved(X,ids,body,model,base,cache=cache)
   if not p['connection_constructed']:
    tube,kind,ex=extend_to_head(body,tube,np.full(len(tube['F_solid']),2,int));p.update(connection_constructed=True,root_bridge_length_mm=ex['centerline_ray_hit_mm'],connection_prior=True,root_status='USER_PRIOR_AXIS_INTERSECTION');save(cache/'EXTENSION.json',ex)
   return tube,p
  approved.propose_approved=proposal
  try:approved.main(run)
  except Exception as exc:
   if isinstance(exc,(FileNotFoundError,KeyError,TypeError,ImportError)):raise
   save(dest/'CANDIDATE_FAILURE.json',dict(error=repr(exc),trace=traceback.format_exc()));shutil.copy2(f/'HEAD.npz',dest/'FINAL.npz');save(dest/'RESULT.json',dict(status='HEAD_ONLY_CANDIDATE_FAILED',candidate_N=1,error=repr(exc),GT_used=False,HOLDOUT_used=False));print('CANDIDATE_FAILURE',case['id'],repr(exc),flush=True)
 if not (run/'PREDICTION_FREEZE.json').exists():freeze(run,'PREDICTION_FREEZE.json',dict(GT_read=False,HOLDOUT_decoded=False,historical_exposure=True,code={str(Path(__file__).relative_to(ROOT)):sha(__file__)}))
 print(case['id'],read(dest/'RESULT.json')['status'],flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('case');a=p.parse_args();case=next(c for c in read(TASK/'CASES.json') if c['id']==a.case);predict(case)
