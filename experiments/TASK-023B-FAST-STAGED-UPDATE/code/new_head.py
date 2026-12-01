"""Generic qualified003 -> existing018 -> existing020/021 head adapter. FIT only."""
from pathlib import Path
import sys,types,copy,os,argparse
TASK=Path(__file__).resolve().parents[1];ROOT=TASK.parents[1];WT=ROOT.parent
sys.path[:0]=[str(ROOT/'experiments'/n/'code') for n in ['TASK-022-FROZEN-HEAD-STALK-PILOT','TASK-021-MULTI-HERO-HEAD-REFINEMENT','TASK-019-FROZEN-HERO-SOLID-FIT','TASK-018-REAL-HERO-STITCH-PILOT']]
from common022 import *
TASK=Path(__file__).resolve().parents[1]
T003=WT/'TASK-V6-R1-BASE-FIRST-003/experiments/TASK-V6-R1-BASE-FIRST-HERO-ALIGNMENT-003';T018=WT/'TASK-018/experiments/TASK-018-REAL-HERO-STITCH-PILOT'

def prepare(case):
 sys.path.insert(0,str(T003/'code'))
 import consume003,context003
 import capture018,predict018
 work=TASK/'source_inputs'/case['id'];work.mkdir(parents=True,exist_ok=True);item=case['record'];assert sha(item['result']['path'])==item['result']['sha256']
 # The frozen validator reads and discards DXY JSON. Defer held measurements even at validation.
 import consume_revision as validator
 rawrecord=read(item['result']['path']);deferred={str(Path(f['DXY']['path']).resolve()) for path in rawrecord['source_indices'] for f in read(path)['frames'] if f['role']=='HOLDOUT'};original_read=validator.read
 validator.read=lambda p: {} if str(Path(p).resolve()) in deferred else original_read(p)
 data003=consume003.load_configuration(item['result']['path']);record=data003['record'];indices=[];allframes=[];ledger=[];cads={};excluded=[];original={}
 save(work/'STRICT_VALIDATION.json',dict(deferred_HOLDOUT_DXY_JSON=sorted(deferred),original_validator='Hash/qualification checks unchanged; unused held DXY JSON is not parsed',scientific_inputs_changed=False))
 # Hash verification above may read frozen held-out bytes, but never decodes held-out observations.
 for path in record['source_indices']:
  idx=read(path);M=np.array(record['video_transforms'][idx['case']]);cam=dict(np.load(idx['camera']['path']));cad=dict(np.load(idx['cad']['path']));cads[idx['case']]=dict(V=cad['V']@M[:3,:3].T+M[:3,3],F=cad['F']);held={int(f['id'].split('_')[-1]) for f in idx['frames'] if f['role']=='HOLDOUT'};fitids={int(f['id'].split('_')[-1]) for f in idx['frames'] if f['role']=='FIT'}
  filtered=copy.deepcopy(idx);filtered['frames']=[f for f in idx['frames'] if f['role']=='FIT'];filtered['sources']=[s for s in idx['sources'] if int(s['raw_target']) in fitids and not ({int(x) for x in [s['raw_target'],*s['support']]}&held)];kept={s['source_id'] for s in filtered['sources']}
  for s in idx['sources']:
   if s['source_id'] not in kept:excluded.extend([s['observations']['path'],s['source']['native_depth'],s['source']['raw_mesh']])
  dest=work/'filtered'/idx['case']/'INDEX.json';save(dest,filtered);indices.append(str(dest));original[path]=sha(path)
  for f in idx['frames']:
   raw=int(f['id'].split('_')[-1]);row=dict(case=idx['case'],id=f['id'],index=f['index'],role=f['role'],C=M@cam['c2w'][f['index']],K=cam['K'],RGB=f['RGB']['path'],Mask=f['Mask']['path'],curves=f['curves']['path']);allframes.append(row)
   ledger.append(dict(video=idx['case'],raw_frame=raw,RGB_sha256=f['RGB']['sha256'],Mask_sha256=f['Mask']['sha256'],original_frame_ID=raw,dxy=f['DXY_status']=='OFFICIAL',R1_DXY_algorithm=True,curves_path=f['curves']['path'],curves_sha256=f['curves']['sha256']))
   if f['role']=='HOLDOUT':excluded.extend([f['observations_2D']['path'],f['curves']['path'],f['RGB']['path'],f['Mask']['path']])
 blocked={str(Path(p).resolve()) for p in excluded};oldload=np.load
 def guarded_load(p,*args,**kw):
  if isinstance(p,(str,Path)) and str(Path(p).resolve()) in blocked:raise ValueError('EXCLUDED_OBSERVATION_DECODE:'+str(p))
  return oldload(p,*args,**kw)
 np.load=guarded_load
 seen=[]
 def hook(event,args):
  if event=='open' and isinstance(args[0],(str,bytes,Path)):
   path=str(Path(args[0]).resolve())
   if path in blocked or 'gt_original' in path.lower() or '/GT/' in path or '/new-polyp-dxy/' in path:raise PermissionError('CAPTURE_FORBIDDEN:'+path)
   if path.endswith(('.npz','.png','.ply')):seen.append(path)
 sys.addaudithook(hook)
 def checkpoint():save(work/'CAPTURE_IO.json',dict(accessed=sorted(set(seen)),blocked_paths=sorted(blocked),P1_scope='018 stable filtering only',GT_read=False,HOLDOUT_decoded=False))
 adapted=dict(record,source_indices=indices,source_index_sha256=[sha(p) for p in indices]);fitframes,sources=context003.old_views(adapted);fit=dict(frames=fitframes,sources=sources);p1=data003['body'];ledgerroot=work/'ledger';sourcefolder=ledgerroot/'runs'/case['group']/case['configuration'];sourcefolder.mkdir(parents=True,exist_ok=True);np.savez_compressed(sourcefolder/'P1.npz',V=p1['V'],F=p1['F']);receipt=dict(P1_sha256=sha(sourcefolder/'P1.npz'),coordinate_frame=record['coordinate_frame'],source_folder=str(sourcefolder),SCREEN='INHERITED_QUALIFIED003_WITH_PROJECTION_CHECK',FIT_N=len(fitframes),HOLDOUT_N=sum(f['role']=='HOLDOUT' for f in allframes),upstream_result=record['upstream_result'],source003=item['result']);save(sourcefolder/'SOURCE.json',receipt);save(sourcefolder/'FRAMES.json',dict(rows=ledger));data=dict(record=record,frames=allframes,video_cads=cads);result=(dict(videos=record['videos']),data,fit,None,p1,receipt,None,None);strict=types.SimpleNamespace(c=types.SimpleNamespace(prepare=lambda *args,**kw:result));capture018.T15=ledgerroot;cfg=read(T018/'config.json');c=dict(case,index=case['index003']);run=work/'capture';run.mkdir(exist_ok=True)
 if not (run/case['id']/'STATUS.json').exists():capture018.capture(c,run,cfg,strict)
 status=read(run/case['id']/'STATUS.json')
 if not (run/case['id']/'SELECTION.json').exists():raise RuntimeError('NOT_EVALUABLE:'+str(status))
 if not (run/case['id']/'prediction/ESTIMATES.json').exists():predict018.process(c,run,cfg)
 src=run/case['id'];dest=TASK/'head_inputs'/case['id'];dest.mkdir(parents=True,exist_ok=True)
 for fn in ['FRAMES.json','CAD_INDEX.json','A_SOURCE.json','B_SOURCE.json','SELECTION.json']+list(read(src/'CAD_INDEX.json').values()):shutil.copy2(src/fn,dest/fn)
 est=read(src/'prediction/ESTIMATES.json')['routes']['STITCH_FIRST'];surface=dict(np.load(src/'prediction/STITCH_FIRST_surface.npz'));surface['V']=surface['V']-np.array(est['shared_translation_mm']);np.savez_compressed(dest/'AB_SURFACE.npz',**surface);selected=[];cams=[]
 for i,label in enumerate(['A','B']):
  meta=read(src/(label+'_SOURCE.json'));s=meta['meta'];m=dict(np.load(src/'prediction'/('STITCH_FIRST_'+label+'.npz')));m['V']-=np.array(est['shared_translation_mm']);originalm=dict(np.load(src/(label+'.npz')));m['stable']=originalm['stable'];obs=dict(np.load(s['observations']['path']));M=np.array(s['source']['T_local_to_common']);bg=obs['bg_X']@M[:3,:3].T+M[:3,3];m['background']=bg;path=dest/'pool'/(label+'.npz');path.parent.mkdir(exist_ok=True);np.savez_compressed(path,**m);np.savez_compressed(dest/(label+'_BACKGROUND.npz'),P=bg);cams.append(m['C']);selected.append(dict(label=label,file='pool/'+label+'.npz',sha256=sha(path),source_id=s['source_id'],video=s['case'],target_raw=s['raw_target'],parents=meta['parents'],old_bias_mm=meta['old_bias_mm'],increment_mm=est['increment_axial_mm'][i],meta=s))
 np.savez_compressed(dest/'AB_CAMERAS.npz',C=np.array(cams));save(dest/'registration/SELECTED.json',selected);checkpoint();save(dest/'INPUT_RECEIPT.json',dict(original_indices=original,source003=item['result'],FIT_N=len(fitframes),HOLDOUT_N=receipt['HOLDOUT_N'],excluded_decode_paths_N=len(blocked),GT_used=False,HOLDOUT_decoded=False,surface_route='018 STITCH_FIRST; remove shared body translation exactly as 021; retain A/B original IDs',higher_sources='Not enabled: same AB head/stalk route as six inherited heads'))
 return dest

def main(case):
 dest=TASK/'head_inputs'/case['id']
 if not (dest/'INPUT_RECEIPT.json').exists():dest=prepare(case)
 else:guard(read(dest/'FRAMES.json'),dest,'HEAD')
 if (dest/'heads/CELLS.json').exists():return
 from fit019 import surface_features,estimate_base,load_fit,fit_body
 from arcs021 import select,extra_objective
 from heads021 import write_head
 cfg=read(TASK22/'run/CONFIG.json');surface=dict(np.load(dest/'AB_SURFACE.npz'));cameras=np.load(dest/'AB_CAMERAS.npz')['C'];fit=load_fit(dest,cfg);head=dest/'heads';head.mkdir(exist_ok=True)
 if (head/'AB_BASE/HEAD.npz').exists():features=dict(np.load(head/'AB_FEATURES.npz'));base=read(head/'BASE.json');rec=read(head/'AB_BASE/FIT.json')
 else:
  print(case['id'],'SCIENTIFIC_STAGE_HEAD_FEATURES',flush=True);features=surface_features(surface,cameras,cfg);base=estimate_base(dest,features,cameras,cfg);np.savez_compressed(head/'AB_FEATURES.npz',**features);save(head/'BASE.json',base);print(case['id'],'SCIENTIFIC_STAGE_HEAD_BASE_FIT',flush=True);body,rec=fit_body(features,base,fit,cfg);write_head(head/'AB_BASE',body,rec)
 selection=read(dest/'arcs/SELECTION.json') if (dest/'arcs/SELECTION.json').exists() else select(dest,fit['views'],np.array(rec['p'])[:3]);updated=bool(selection['selected_indices'])
 if updated and not (head/'AB_2D/HEAD.npz').exists():
  extra=extra_objective(dest,fit['views'],surface,np.array(base['plane']),selection,'AB');print(case['id'],'SCIENTIFIC_STAGE_HEAD_REAL_ARC_UPDATE',flush=True);body,rec=fit_body(features,base,fit,cfg,extra_residual=extra,start_parameters=np.array(rec['p']));write_head(head/'AB_2D',body,rec)
 save(head/'CELLS.json',dict(AB_BASE='AB_BASE',AB_2D='AB_2D' if updated else 'AB_BASE'));save(head/'FREEZE.json',dict(files={str(p.relative_to(head)):sha(p) for p in head.rglob('*') if p.is_file()},GT_used=False,HOLDOUT_decoded=False,AB_surface_sha256=sha(dest/'AB_SURFACE.npz')));print(case['id'],'HEAD_FROZEN',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('case');a=p.parse_args();main(next(c for c in read(TASK/'CASES.json') if c['id']==a.case))
