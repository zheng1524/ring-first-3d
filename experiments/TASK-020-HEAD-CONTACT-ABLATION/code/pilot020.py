"""TASK020 glue: one approved residual ablation, one fit per original case."""
from pathlib import Path
import sys,datetime,argparse,shutil
ROOT=Path(__file__).resolve().parents[3];TASK20=Path(__file__).resolve().parents[1]
CODE19=ROOT/'experiments/TASK-019-FROZEN-HERO-SOLID-FIT/code';sys.path.insert(0,str(CODE19))
from solid019 import *
from fit019 import fit_body,load_fit,projection_metrics
from capture019 import install_guard
OLDTASK=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-019/experiments/TASK-019-FROZEN-HERO-SOLID-FIT')
BASE='9faf5a7c12ab4e9780acc1de0e07b2fcbbe3975c'
CASES=['Ip20_R10_005','Ip103_R5','IIa45_R10','Is48_R5']
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def verify_baseline():
 f=read(OLDTASK/'run/PREDICTION_FREEZE.json')
 for p,h in f['files'].items():assert sha(OLDTASK/'run'/p)==h,('019_CHANGED',p)
 for p,h in f['code'].items():assert sha(OLDTASK/'code'/p)==h,('019_CODE_CHANGED',p)
 old=subprocess.check_output(['git','show',BASE+':experiments/TASK-019-FROZEN-HERO-SOLID-FIT/code/fit019.py'],cwd=ROOT).decode();assert (CODE19/'fit019.py').read_text()==old.replace('max(0,height-extent+.05)','0.0')
 return f

def verify_frozen(run):
 f=read(run/'PREDICTION_FREEZE.json');assert f['GT_read'] is False and f['HOLDOUT_decoded'] is False
 for p,h in f['files'].items():assert sha(run/p)==h,('020_CHANGED',p)
 for p,h in f['code'].items():assert sha(p)==h,('020_CODE_CHANGED',p)
 return f

def predict(run):
 verify_baseline();assert not run.exists(),'ONE_FIT_ONLY: output already exists'
 cfg=read(OLDTASK/'run/CONFIG.json');cfg['cases']=sorted(cfg['cases'],key=lambda c:CASES.index(c['id']))
 run.mkdir(parents=True);save(run/'CONFIG.json',cfg)
 frames=sum([read(OLDTASK/'run'/c/'FRAMES.json') for c in CASES],[]);seen,blocked=install_guard(frames);inputhash={};rows=[]
 for case in cfg['cases']:
  src=OLDTASK/'run'/case['id'];dst=run/case['id'];dst.mkdir();(dst/'prediction').mkdir();(dst/'delivery').mkdir()
  names=['FROZEN_SURFACE.npz','SOURCE_CAMERAS.npz','FRAMES.json','INPUT.json','A_SOURCE.json','B_SOURCE.json','CAD_INDEX.json','prediction/FEATURES.npz','prediction/BASE.json','prediction/BODY.npz','prediction/BODY_FIT.json']+list(read(src/'CAD_INDEX.json').values())
  for name in names:inputhash[str(src/name)]=sha(src/name)
  # Input references are immutable, not regenerated (including curvature/head sample and base).
  features=dict(np.load(src/'prediction/FEATURES.npz'));base=read(src/'prediction/BASE.json');oldfit=read(src/'prediction/BODY_FIT.json')
  fit=load_fit(src,cfg)
  save(dst/'FIT_STARTED.json',dict(UTC=now(),fit_invocations=1,starts=cfg['body_starts'],max_nfev_per_start=cfg['fit_max_nfev'],rule='only remove upward contact residual; no retries or parameter adaptation'))
  print(case['id'],'FIT_START',flush=True)
  body,record=fit_body(features,base,fit,cfg)
  np.testing.assert_allclose(record['initial_parameters'],oldfit['initial_parameters'],atol=0,rtol=0);np.testing.assert_allclose(record['Q0'],oldfit['Q0'],atol=0,rtol=0)
  check=mesh_checks(body);assert check['watertight'] and check['winding_consistent'] and check['volume_mm3']>0 and check['components_N']==1 and self_intersections(body)==0,check
  plane=np.asarray(base['plane']);gap=float((body['V']@plane[:3]+plane[3]).min());check['bottom_gap_mm']=max(0.,gap);check['raw_min_plane_height_mm']=gap
  c,Q,a=decode(np.asarray(record['p']),np.asarray(record['Q0']));check['analytic_unclipped_bottom_gap_mm']=float(c@plane[:3]+plane[3]-np.linalg.norm(a*(Q.T@plane[:3])))
  np.savez_compressed(dst/'prediction/HEAD.npz',**body);save(dst/'prediction/FIT.json',record);save(dst/'prediction/CHECK.json',check)
  export(dst/'delivery/new_head.ply',body,np.tile([63,154,127,255],(len(body['F_solid']),1)))
  for name,new in [('frozen_surface.ply','frozen_surface.ply'),('body_only.ply','old_head.ply')]:shutil.copy2(src/'delivery'/name,dst/'delivery'/new)
  old=dict(np.load(src/'prediction/BODY.npz'));oldproj=projection_metrics(old,fit['views']);newproj=projection_metrics(body,fit['views']);assert oldproj==read(src/'prediction/BODY_FIT_PROJECTION.json'),'OLD_PROJECTION_REPRODUCTION'
  save(dst/'FIT_PROJECTION.json',dict(OLD=oldproj,NEW=newproj));save(dst/'INPUT_REFERENCE.json',dict(original_folder=str(src),input_hashes={str(src/name):inputhash[str(src/name)] for name in names},initialization_bitwise_equal=True,old_body_sha256=sha(src/'prediction/BODY.npz')))
  rows.append(dict(case=case['id'],**check));print(case['id'],'FIT_DONE',check,flush=True)
 save(run/'INPUT_HASHES.json',inputhash);save(run/'FIT_IO.json',dict(accessed=sorted(set(seen)),blocked_HOLDOUT_paths_N=len(blocked),GT_read=False,HOLDOUT_decoded=False));save(run/'PREDICTION_SUMMARY.json',rows)
 for p,h in inputhash.items():assert sha(p)==h
 freeze=dict(UTC=now(),base_commit=BASE,code_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),files={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file()},code={str(p):sha(p) for p in [Path(__file__),CODE19/'fit019.py',CODE19/'solid019.py',CODE19/'capture019.py']},GT_read=False,HOLDOUT_decoded=False,physical_entities_N=4,configurations_N=4,source_N=8,FIT_N=56,HOLDOUT_N=14,new_fit_calls_N=4)
 save(run/'PREDICTION_FREEZE.json',freeze);print('FOUR_NEW_HEADS_FROZEN',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,default=TASK20/'run');a=p.parse_args();predict(a.run)
