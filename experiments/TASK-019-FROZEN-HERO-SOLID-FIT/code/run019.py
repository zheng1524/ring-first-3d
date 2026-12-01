"""Ordered FIT-only stages and immutable prediction freeze."""
from solid019 import *
from capture019 import install_guard
from fit019 import *
import argparse,traceback,datetime


def verify_inputs(run):
 frozen=read(run/'INPUT_FREEZE.json')
 for p,h in frozen['files'].items():assert sha(run/p)==h,('INPUT_CHANGED',p)
 for p,h in frozen['original_files'].items():assert sha(p)==h,('UPSTREAM_CHANGED',p)
 return frozen

def main(run,stage):
 assert not (run/'PREDICTION_FREEZE.json').exists(),'PREDICTIONS_FROZEN'
 verify_inputs(run);cfg=read(run/'CONFIG.json');frames=sum([read(run/c['id']/'FRAMES.json') for c in cfg['cases']],[]);seen,blocked=install_guard(frames)
 rows=[]
 for case in cfg['cases']:
  folder=run/case['id'];dest=folder/'prediction'
  try:
   if stage=='body':
    dest.mkdir(exist_ok=False);surface=dict(np.load(folder/'FROZEN_SURFACE.npz'));cameras=np.load(folder/'SOURCE_CAMERAS.npz')['C'];features=surface_features(surface,cameras,cfg)
    np.savez_compressed(dest/'FEATURES.npz',**features);base=estimate_base(folder,features,cameras,cfg);save(dest/'BASE.json',base)
    print(case['id'],'BASE',base['status'],'offset_uncertainty',base['offset_uncertainty_mm'],'normal_uncertainty',base['normal_uncertainty_deg'],flush=True)
    fit=load_fit(folder,cfg);body,fitrec=fit_body(features,base,fit,cfg);check=mesh_checks(body)
    assert check['watertight'] and check['winding_consistent'] and check['volume_mm3']>0 and check['components_N']==1,check
    np.savez_compressed(dest/'BODY.npz',**body);save(dest/'BODY_FIT.json',fitrec);save(dest/'BODY_CHECK.json',check)
    metrics=projection_metrics(body,fit['views']);save(dest/'BODY_FIT_PROJECTION.json',metrics)
    export(folder/'delivery/body_only.ply',body,np.tile([100,173,151,255],(len(body['F_solid']),1)))
    print(case['id'],'BODY',check['volume_mm3'],'FIT',metrics['total'],flush=True)
    rows.append(dict(case=case['id'],status='BODY_FITTED',body_sha256=sha(dest/'BODY.npz')))
   elif stage=='connections':
    from connections019 import process
    rows.append(process(folder,cfg))
  except Exception as exc:
   save(folder/(stage.upper()+'_FAILED.json'),dict(error=repr(exc),trace=traceback.format_exc()));rows.append(dict(case=case['id'],status='FAILED',error=repr(exc)));print(case['id'],stage,'FAILED',repr(exc),flush=True)
 save(run/(stage.upper()+'_STATUS.json'),rows);save(run/(stage.upper()+'_IO.json'),dict(accessed=sorted(set(seen)),blocked_HOLDOUT_paths_N=len(blocked),P0_P1_read=False,GT_read=False))
 save(run/'KERNELS.json',KERNELS)
 return rows

def freeze(run):
 verify_inputs(run);cfg=read(run/'CONFIG.json');assert not (run/'PREDICTION_FREEZE.json').exists()
 for case in cfg['cases']:
  f=run/case['id'];assert (f/'prediction/RESULT.json').exists(),('MISSING_FINAL',case['id'])
 files={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file() and not any(x in p.parts for x in ['config','cache'])}
 save(run/'PREDICTION_FREEZE.json',dict(status='FROZEN_BEFORE_HOLDOUT_AND_GT',code_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),files=files,code={p.name:sha(p) for p in (TASK/'code').glob('*.py')},physical_entities_N=4,configurations_N=4,FIT_N=56,HOLDOUT_N=14,GT_accessed=False,P0_P1_accessed=False,selection='same FIT-only rule; body-only retained if connections rejected or unknown'))
 print('FOUR PREDICTIONS FROZEN',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,default=TASK/'run');p.add_argument('stage',choices=['body','connections','freeze']);a=p.parse_args()
 if a.stage=='freeze':freeze(a.run)
 else:main(a.run,a.stage)
