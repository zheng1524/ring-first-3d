from common022 import *
import argparse

def main(run):
 run.mkdir(parents=True,exist_ok=True);assert not (run/'INPUT_FREEZE.json').exists();receipt=read(T21/'run/PREDICTION_FREEZE.json');baseline=subprocess.check_output(['git','show',BASE+':experiments/TASK-021-MULTI-HERO-HEAD-REFINEMENT/run/PREDICTION_FREEZE.json'],cwd=ROOT);assert hashlib.sha256(baseline).hexdigest()==sha(T21/'run/PREDICTION_FREEZE.json')
 frames=sum([read(T21/'run'/c['id']/'FRAMES.json') for c in CASES],[]);checkpoint=guard(frames,run,'INPUT');rows=[];original={}
 try:
  cfgpath=T21/'run/CONFIG021.json';assert sha(cfgpath)==receipt['files']['CONFIG021.json'];cfg=read(cfgpath);cfg.update(cases=CASES,tube_max_candidates=2);save(run/'CONFIG.json',cfg)
  for case in CASES:
   name=case['id'];src=T21/'run'/name;dst=run/name;dst.mkdir();(dst/'delivery').mkdir();record={}
   files={'HEAD.npz':'heads/AB_2D/HEAD.npz','HEAD_FIT.json':'heads/AB_2D/FIT.json','FEATURES.npz':'heads/AB_FEATURES.npz','BASE.json':'heads/BASE.json','AB_SURFACE.npz':'AB_SURFACE.npz','AB_CAMERAS.npz':'AB_CAMERAS.npz','CELLS.json':'heads/CELLS.json','FRAMES.json':'FRAMES.json','CAD_INDEX.json':'CAD_INDEX.json','SOURCES.json':'registration/SELECTED.json'}
   for label,name21 in files.items():
    p=src/name21;expected=receipt['files'][case['id']+'/'+name21];assert sha(p)==expected;shutil.copy2(p,dst/label);record[str(p)]=expected
   assert read(dst/'CELLS.json')['AB_2D']=='AB_2D';localframes=read(dst/'FRAMES.json');held={(f['case'],int(f['id'].split('_')[-1])) for f in localframes if f['role']=='HOLDOUT'};sources=read(dst/'SOURCES.json');source_receipts=[]
   for i,s in enumerate(sources):
    assert len(sources)==2 and not (held&set(map(tuple,s['parents'])));p=src/s['file'];assert sha(p)==s['sha256'];shutil.copy2(p,dst/(s['label']+'_NATIVE.npz'));record[str(p)]=sha(p);obs=s['meta']['observations'];assert sha(obs['path'])==obs['sha256'];shutil.copy2(obs['path'],dst/(s['label']+'_OBS.npz'));record[obs['path']]=obs['sha256'];source_receipts.append(dict(label=s['label'],source_id=s['source_id'],video=s['video'],target_raw=s['target_raw'],parents=s['parents'],old003_mm=s['old_bias_mm'],relative018_mm=s['increment_mm'],native_mesh_sha256=s['sha256'],observations=obs))
   shared=set(map(tuple,sources[0]['parents']))&set(map(tuple,sources[1]['parents']));assert len(shared)==(0 if case['id']=='Ip103_R5' else 3)
   for ring in read(dst/'CAD_INDEX.json').values():
    p=src/ring;assert sha(p)==receipt['files'][case['id']+'/'+ring];shutil.copy2(p,dst/ring);record[str(p)]=sha(p)
   body=dict(np.load(dst/'HEAD.npz'));surf=dict(np.load(dst/'AB_SURFACE.npz'));export(dst/'delivery/head_only.ply',body,np.tile([91,155,136,255],(len(body['F_solid']),1)));export(dst/'delivery/frozen_HERO.ply',surf,COLORS[surf['face_source']]);save(dst/'INPUT.json',dict(case=case,head='021 AB_2D',shared_parent_N=len(shared),source_independence='two videos, no shared parents; same physical lesion' if not shared else 'same video, three shared parents; correlated observations',sources=source_receipts,files=record));original.update(record);rows.append(dict(case=case['id'],FIT_N=sum(f['role']=='FIT' for f in localframes),HOLDOUT_N=sum(f['role']=='HOLDOUT' for f in localframes),shared_parent_N=len(shared),head_sha256=sha(dst/'HEAD.npz')));checkpoint();print(rows[-1],flush=True)
  save(run/'INPUT_STATUS.json',rows);checkpoint();freeze(run,'INPUT_FREEZE.json',dict(base_commit=BASE,upstream_prediction_freeze_sha256=sha(T21/'run/PREDICTION_FREEZE.json'),original_files=original,GT_read=False,HOLDOUT_decoded=False))
 finally:
  if not (run/'INPUT_FREEZE.json').exists():checkpoint()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,default=TASK22/'run');main(p.parse_args().run)
