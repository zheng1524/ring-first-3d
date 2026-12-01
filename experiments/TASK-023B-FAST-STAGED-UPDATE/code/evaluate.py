"""Post-freeze registration and English rendering through the approved 023A kernels."""
from pathlib import Path
import sys,argparse,shutil
TASK=Path(__file__).resolve().parents[1];ROOT=TASK.parents[1]
sys.path.insert(0,str(ROOT/'experiments/TASK-023A-MAX-IOU-REGISTRATION/code'))
import register023 as reg
from register023 import np,trimesh,read,save,sha,Rotation

def no_gt(case,p,reason):
 import figures023 as fig
 name=case['id'];out=TASK/'evaluation/run'/name;out.mkdir(parents=True,exist_ok=True);m=np.load(p);V=m['V'];F=m['F_solid'];dims=reg.dimensions(V,F);width=float(np.ptp(V,axis=0).max()*1.24);mid=(V.min(0)+V.max(0))/2
 figure,axes=fig.plt.subplots(1,3,figsize=(16,7));figure.suptitle(f"{case['morphology']} {case['diameter_mm']:g} mm | R{case['ring']} | {case['configuration']} | GT NOT EVALUABLE",fontsize=19)
 for ax,inds,title in zip(axes,[[0,1],[0,2],[1,2]],['Scene XY','Scene XZ','Scene YZ']):
  fig.draw(ax,fig.projection(V,F,inds),'#1674c4');ax.set_aspect('equal');ax.set_xlim(mid[inds[0]]-width/2,mid[inds[0]]+width/2);ax.set_ylim(mid[inds[1]]-width/2,mid[inds[1]]+width/2);ax.set_xlabel('XYZ'[inds[0]]+' (mm)');ax.set_ylabel('XYZ'[inds[1]]+' (mm)');ax.set_title(title)
 figure.text(.5,.08,'Blue: frozen reconstruction in its original scene coordinates. No GT alignment or GT score.',ha='center');figure.text(.5,.035,reason,ha='center');figure.subplots_adjust(bottom=.18,top=.85);path=TASK/'evaluation'/f'{name}_THREE_VIEWS.png';figure.savefig(path,dpi=170);fig.plt.close(figure)
 save(out/'RESULT.json',dict(case=name,status='NOT_EVALUABLE_GT',reason=reason,IoU=None,prediction=dims,GT={},prediction_sha256=sha(p)));save(out/'VERIFIED.json',dict(GT_not_substituted=True,prediction_sha256=sha(p),figure_sha256=sha(path)))

def main(case):
 name=case['id'];work=TASK/'work'/name;run=work/'run';p=run/name/'prediction/FINAL.npz';freeze=read(run/'PREDICTION_FREEZE.json');assert sha(p)==freeze['files'][name+'/prediction/FINAL.npz']
 mapping=next(x for x in read(TASK/'GT_IDENTITY_MAP.json') if x['group']==case['group']);gtinfo=mapping['cache']
 if gtinfo is None:
  from gt_export import ensure_gt
  try:gtinfo=ensure_gt(mapping)
  except ValueError as exc:
   if str(exc).startswith('NOT_EVALUABLE'):no_gt(case,p,str(exc));return
   raise
 q=Path(gtinfo['mesh_path']);assert sha(q)==gtinfo['sha256'];audit=dict(payload_commit='TASK023B_prediction_freeze:'+sha(run/'PREDICTION_FREEZE.json'),final_npz_sha256=sha(p),GT_identity=gtinfo)
 def inputs(_):
  assert sha(p)==audit['final_npz_sha256'] and sha(q)==gtinfo['sha256'];a=np.load(p);b=np.load(q);return trimesh.Trimesh(a['V'],a['F_solid'],process=False),trimesh.Trimesh(b['V'],b['F'],process=False),audit
 def seeds(_,pred,gt,audit):
  out=[]
  # Same 24 random starts and three explicit axis flips; identity adds an auditable axis-aligned start.
  for i,R in enumerate([np.eye(3),*[Rotation.from_rotvec(np.eye(3)[k]*np.pi).as_matrix() for k in range(3)],*Rotation.random(24,random_state=2301).as_matrix()]):
   T=np.eye(4);T[:3,:3]=R;T[:3,3]=gt.center_mass-R@pred.center_mass;out.append(('IDENTITY' if i==0 else 'EXPLICIT_FLIP_'+str(i) if i<=3 else 'RANDOM_'+str(i-4),T))
  return out
 evaluation=TASK/'evaluation';evaluation.mkdir(exist_ok=True);out=evaluation/'run'/name
 if not (out/'RESULT.json').exists():
  if name in ['Ip103_R5','Ip20_R10_005'] and case['phase']=='existing':
   src=ROOT/'experiments/TASK-023A-MAX-IOU-REGISTRATION/run'/name;old=read(src/'RESULT.json');assert old['prediction_sha256']==sha(p) and old['GT_identity']['sha256']==sha(q);out.mkdir(parents=True,exist_ok=True)
   for filename in ['RESULT.json','CANDIDATES.json','T_PRED_TO_GT.txt','SEARCH_CONFIG.json']:shutil.copy2(src/filename,out/filename)
  else:
   reg.TASK=evaluation;reg.CASES=[name];reg.inputs=inputs;reg.seeds=seeds;reg.main()
 r=read(out/'RESULT.json');r['status']='EVALUATED_APPROVED_ALIGNMENT_PROTOCOL';r['prediction_decision']=read(run/name/'prediction/RESULT.json');save(out/'RESULT.json',r)
 import figures023 as fig
 fig.TASK=evaluation;fig.CASES=[name];fig.inputs=inputs;fig.TITLES={name:f"{case['morphology']} {case['diameter_mm']:g} mm | R{case['ring']} | {case['configuration']}"};fig.SUBTITLE='Frozen final reconstruction | Scale = 1 | GT fixed; entire reconstruction moves as one rigid body';fig.FOOTER='One matrix for scores and views. Evaluation-only best found shape overlap; deployment pose is unknown.';fig.main()
 receipt=read(out/'FIGURE_RECEIPT.json');np.testing.assert_allclose(receipt['T_used'],r['T_prediction_to_original_GT'],atol=0,rtol=0)
 pred,gt,_=inputs(name);score=reg.SolidPair(pred,gt).iou(np.array(r['T_prediction_to_original_GT']));assert abs(score-r['IoU'])<1e-10
 save(out/'VERIFIED.json',dict(IoU_recomputed=score,figure_matrix_exact=True,source_hashes_match=True,GT_scale=1,GT_used_only_after_prediction_freeze=True));print(name,'FIGURE_READY',score,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('case');a=p.parse_args();main(next(c for c in read(TASK/'CASES.json') if c['id']==a.case))
