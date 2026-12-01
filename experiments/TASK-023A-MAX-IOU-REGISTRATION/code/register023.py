"""Two frozen full solids: multistart maximum Boolean IoU, never shape fitting."""
from geometry023 import *
import json,hashlib,time,csv
from scipy.optimize import minimize
from scipy.spatial.transform import Rotation
TASK=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'experiments/TASK-022-FROZEN-HEAD-STALK-PILOT'
CASES=['Ip103_R5','Ip20_R10_005']
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,x):
 Path(p).parent.mkdir(parents=True,exist_ok=True)
 Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2,default=lambda x:x.tolist() if isinstance(x,np.ndarray) else x.item())+'\n')
def inputs(case):
 audit=read(SOURCE/'final_gt_audit'/f'{case}_AUDIT.json');p=SOURCE/'connected_prior/run'/case/'prediction/FINAL.npz';q=Path(audit['GT_identity']['mesh_path'])
 assert sha(p)==audit['final_npz_sha256'] and sha(q)==audit['GT_identity']['sha256'];assert audit['payload_commit']=='ac675532cdd10b2443074eeae6cbbe26a2695e04'
 n=np.load(p);g=np.load(q);pred=trimesh.Trimesh(n['V'],n['F_solid'],process=False);gt=trimesh.Trimesh(g['V'],g['F'],process=False)
 return pred,gt,audit
def angle(A,B):return float(np.degrees(Rotation.from_matrix(np.array(A)[:3,:3]@np.array(B)[:3,:3].T).magnitude()))
def seeds(case,pred,gt,audit):
 out=[]
 for name,v in audit['transforms'].items():out.append((name,np.array(v['T_prediction_to_GT'])))
 old=read(SOURCE/'connected_prior/run'/case/'evaluation/GT.json')
 for x in old['HEAD_PLUS_COLUMN_independent']['alignment']['candidates']:out.append(('HISTORICAL_START_'+str(x['start']),np.array(x['T'])))
 best=np.array(audit['transforms']['FINAL_RIGID_SHAPE']['T_prediction_to_GT']);cp=pred.center_mass;cg=gt.center_mass
 for k in range(3):
  r=Rotation.from_rotvec(np.eye(3)[k]*np.pi).as_matrix();T=best.copy();T[:3,:3]=r@best[:3,:3];T[:3,3]=cg-T[:3,:3]@cp;out.append(('EXPLICIT_FLIP_'+str(k),T))
 for i,r in enumerate(Rotation.random(24,random_state=2301).as_matrix()):
  T=np.eye(4);T[:3,:3]=r;T[:3,3]=cg-r@cp;out.append(('RANDOM_'+str(i),T))
 return out
def optimize(pair,T0,cp,scale,fine=False):
 T0=np.array(T0);center=T0[:3,:3]@cp+T0[:3,3];calls=0
 def decode(x):
  T=np.eye(4);T[:3,:3]=Rotation.from_rotvec(x[:3]).as_matrix()@T0[:3,:3];T[:3,3]=center+scale*x[3:]-T[:3,:3]@cp;return T
 best=[pair.iou(T0),T0.copy()]
 def fun(x):
  nonlocal calls
  T=decode(x);score=pair.iou(T);calls+=1
  if score>best[0]:best[:]=[score,T.copy()]
  return -score
 result=minimize(fun,np.zeros(6),method='Powell',options=dict(maxfev=1800 if fine else 850,xtol=1e-5 if fine else 1e-3,ftol=1e-8 if fine else 1e-5,direc=np.diag([.06]*3+[.015]*3)))
 return dict(T=best[1],IoU=best[0],evaluations=calls,optimizer_success=bool(result.success),message=str(result.message))
def main():
 rows=[]
 for case in CASES:
  out=TASK/'run'/case;out.mkdir(exist_ok=True,parents=True);pred,gt,audit=inputs(case);pair=SolidPair(pred,gt);start=time.time();allrows=[]
  for name,T in seeds(case,pred,gt,audit):allrows.append(dict(name=name,T=T,IoU=pair.iou(T),stage='INITIAL'))
  selected=[]
  for x in sorted(allrows,key=lambda x:-x['IoU']):
   if not selected or all(angle(x['T'],s['T'])>=25 for s in selected):selected.append(x)
   if len(selected)==12:break
  for x in allrows:
   if x['name'].startswith('EXPLICIT_FLIP') and x['name'] not in {s['name'] for s in selected}:selected.append(x)
  save(out/'INITIALS.json',allrows);save(out/'SEARCH_CONFIG.json',dict(selected=[s['name'] for s in selected],method='Powell multi-start exact Mesh64 Boolean IoU',coarse_maxfev=850,fine_maxfev=1800,scale=1,rotation_cluster_deg=25,seed=2301))
  candidates=[]
  for i,s in enumerate(selected):
   cache=out/f'COARSE_{i:02d}.json'
   if cache.exists():r=read(cache)
   else:r=dict(name=s['name'],stage='COARSE',**optimize(pair,s['T'],pred.center_mass,np.max(gt.extents)));save(cache,r)
   candidates.append(r);print(case,'COARSE',i,s['name'],r['IoU'],flush=True)
  ranked=sorted(candidates,key=lambda x:-x['IoU']);polish=[]
  for r in ranked:
   if not polish or all(angle(r['T'],s['T'])>=10 for s in polish):polish.append(r)
   if len(polish)==4:break
  for i,s in enumerate(polish):
   cache=out/f'FINE_{i:02d}.json'
   if cache.exists():r=read(cache)
   else:r=dict(name=s['name'],stage='FINE',**optimize(pair,s['T'],pred.center_mass,np.max(gt.extents),True));save(cache,r)
   candidates.append(r);print(case,'FINE',i,r['IoU'],flush=True)
  # Same double-precision Boolean operation re-evaluates EVERY initial and optimized candidate.
  allrows+=candidates
  for r in allrows:r['IoU']=pair.iou(np.array(r['T']))
  allrows.sort(key=lambda x:-x['IoU']);best=allrows[0];T=np.array(best['T']);vp=apply_transform(pred.vertices,T);pg=dimensions(gt.vertices,gt.faces);pp=dimensions(vp,pred.faces);iv=pair.intersection(T)
  alt=next((r for r in allrows if angle(r['T'],T)>=30),None)
  result=dict(case=case,status='WAITING_USER_ALIGNMENT_CONFIRMATION',T_prediction_to_original_GT=T,scale=1.,GT_fixed=True,GT_axes='original Blender evaluated world coordinates converted to mm; XY projection, Z height',prediction_source_commit=audit['payload_commit'],prediction_sha256=audit['final_npz_sha256'],GT_identity=audit['GT_identity'],GT=pg,prediction=pp,relative_error_percent={k:100*(pp[k]/pg[k]-1) for k in ['Dxy_mm','height_mm','volume_mm3']},IoU=best['IoU'],intersection_volume_mm3=iv,union_volume_mm3=pair.vp+pair.vg-iv,volume_ratio_IoU_upper_bound=min(pair.vp,pair.vg)/max(pair.vp,pair.vg),best_candidate=best['name'],best_stage=best['stage'],candidate_N=len(allrows),alternative=None if alt is None else dict(name=alt['name'],IoU=alt['IoU'],gap_IoU=best['IoU']-alt['IoU'],rotation_difference_deg=angle(alt['T'],T),T=alt['T'],near_score=best['IoU']-alt['IoU']<=.01),geometry=dict(prediction_faces=len(pred.faces),GT_faces=len(gt.faces),prediction_watertight=pred.is_watertight,GT_strict_topology_watertight=gt.is_watertight,GT_manifold_faces=pair.gt.num_tri(),GT_manifold_status=str(pair.gt.status()),original_signed_volume_mm3=gt.volume,manifold_volume_mm3=pair.vg),elapsed_seconds=time.time()-start,scope='best found complete-solid shape overlap, not scene pose or independent reconstruction validation')
  save(out/'CANDIDATES.json',allrows);save(out/'RESULT.json',result);np.savetxt(out/'T_PRED_TO_GT.txt',T,fmt='%.17g');inputs(case)
  rows.append(dict(case=case,**{f'{state}_{k}':result[state][k] for state in ['GT','prediction'] for k in ['Dxy_mm','height_mm','volume_mm3']},**{f'error_percent_{k}':v for k,v in result['relative_error_percent'].items()},IoU=result['IoU'],alternative_IoU=alt['IoU'] if alt else '',alternative_rotation_deg=angle(alt['T'],T) if alt else '',status=result['status']))
  print(case,'BEST',result['IoU'],'ALT',result['alternative'],flush=True)
 with (TASK/'METRICS.csv').open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");w.writeheader();w.writerows(rows)
if __name__=='__main__':main()
