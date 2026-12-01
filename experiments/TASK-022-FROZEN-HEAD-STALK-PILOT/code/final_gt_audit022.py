"""Read frozen final models; replay saved SE(3) metrics and show the pose mismatch."""
from common022 import *
from evaluate019 import T8
from figures019 import render,VIEWS,blend
import inspect,matplotlib.pyplot as plt
from matplotlib.patches import Patch
from PIL import Image
OUT=TASK22/'final_gt_audit';RUN=TASK22/'connected_prior/run';PAYLOAD='ac675532cdd10b2443074eeae6cbbe26a2695e04'

def transformed_gt(gt,T):
 inv=np.linalg.inv(T);return dict(V=gt['V']@inv[:3,:3].T+inv[:3,3],F=gt.get('F_material',gt['F']))
def metric_row(case,pose,state,m):
 return dict(case=case,pose=pose,state=state,**{d+'_'+v:m[d][v] for d in ['pred_to_GT','GT_to_pred'] for v in ['mean_mm','p95_mm']},symmetric_mean_mm=m['symmetric_mean_mm'],symmetric_P95_mm=m['symmetric_p95_mm'])
def compare_metrics(a,b):
 for d in ['pred_to_GT','GT_to_pred']:
  for key in ['mean_mm','p95_mm']:np.testing.assert_allclose(a[d][key],b[d][key],atol=1e-8,rtol=0)
 for key in ['symmetric_mean_mm','symmetric_p95_mm']:np.testing.assert_allclose(a[key],b[key],atol=1e-8,rtol=0)
def main():
 verify_prediction(RUN);OUT.mkdir(exist_ok=True);sys.path.insert(0,str(T8/'code'));import gt008
 _,shape_metrics,load_gt=gt008._runtime();summary=[];table_rows=[]
 for case in CASES:
  f=RUN/case['id'];head=dict(np.load(f/'HEAD.npz'));final=dict(np.load(f/'prediction/FINAL.npz'));record=read(f/'evaluation/GT.json');identity=read(TASK22/'run'/case['id']/'evaluation/GT.json')['GT_identity'];assert sha(identity['mesh_path'])==identity['sha256'];gt=load_gt(identity);oldT=np.array(record['shared_display_pose']);finalT=np.array(record['HEAD_PLUS_COLUMN_independent']['T']);headT=np.array(record['HEAD']['independent_best']['T']);poses=dict(HISTORICAL_DISPLAY=oldT,FINAL_RIGID_SHAPE=finalT,HEAD_INDEPENDENT=headT);given=None
  if case['id']=='Ip20_R10_005':
   path=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-020/experiments/TASK-020-HEAD-CONTACT-ABLATION/run/Ip20_R10_005/evaluation/GT.json');given=read(path);assert given['GT_identity']['sha256']==identity['sha256'];poses['SUPPLIED_020_SAME_SIDE']=np.array(given['transform_scene_to_original_GT'])
  checks={};metrics={};models={'HEAD':head,'FINAL':final}
  for name,T in poses.items():
   np.testing.assert_allclose(T[3],[0,0,0,1],atol=1e-10);np.testing.assert_allclose(T[:3,:3].T@T[:3,:3],np.eye(3),atol=1e-8);assert abs(np.linalg.det(T[:3,:3])-1)<1e-8;checks[name]=dict(det=float(np.linalg.det(T[:3,:3])),singular_values=np.linalg.svd(T[:3,:3],compute_uv=False),T_prediction_to_GT=T,scale=1.,mirror=False)
   metrics[name]={}
   for state,m in models.items():
    score=shape_metrics(m,gt,T,samples=6000,seed=5005,volume_comparable=False);metrics[name][state]=score;table_rows.append(metric_row(case['id'],name,state,score))
  compare_metrics(metrics['HISTORICAL_DISPLAY']['FINAL'],record['HEAD_PLUS_COLUMN_common_pose']);compare_metrics(metrics['FINAL_RIGID_SHAPE']['FINAL'],record['HEAD_PLUS_COLUMN_independent']['independent']);compare_metrics(metrics['HISTORICAL_DISPLAY']['HEAD'],record['HEAD']['common_display_pose']);compare_metrics(metrics['HEAD_INDEPENDENT']['HEAD'],record['HEAD']['independent_best']['independent'])
  # Audit material surface semantics rather than assuming the serializer got them right.
  domains={}
  for state,m in models.items():
   cap=np.asarray(m.get('inferred_base_faces',np.zeros(len(m['F_solid']),bool)));np.testing.assert_array_equal(m['F'],m['F_solid'][~cap]);domains[state]=dict(material_faces_N=len(m['F']),solid_faces_N=len(m['F_solid']),excluded_old_inferred_cap_faces_N=int(cap.sum()),whole_inferred_stalk_backside_included=True,semantic_stalk_GT_labels=False)
  independent=record['HEAD_PLUS_COLUMN_independent'];cand=independent['alignment']['candidates'];assert len(cand)==24;best=min(cand,key=lambda x:x['symmetric_MSE_mm2']);np.testing.assert_allclose(finalT,best['T'],atol=1e-10)
  angle=float(np.degrees(Rotation.from_matrix(finalT[:3,:3]@oldT[:3,:3].T).magnitude()));posed={key:transformed_gt(gt,T) for key,T in poses.items()};np.savez_compressed(OUT/(case['id']+'_GT_FINAL_SHAPE_POSE.npz'),**posed['FINAL_RIGID_SHAPE']);export(OUT/(case['id']+'_GT_FINAL_SHAPE_POSE.ply'),posed['FINAL_RIGID_SHAPE'],np.tile([174,89,172,255],(len(gt['F']),1)))
  # Keep model coordinates fixed; only GT changes pose. Three common orthographic views.
  colored=trimesh.load(f/'delivery/connected_prior_colored.ply',process=False);np.testing.assert_allclose(colored.vertices,final['V'],rtol=0,atol=1e-5);np.testing.assert_array_equal(colored.faces,final['F_solid'])
  objects={'FINAL_COLOR':colored,'FINAL':trimesh.Trimesh(final['V'],final['F_solid'],process=False),'HEAD':trimesh.Trimesh(head['V'],head['F_solid'],process=False)}
  for key in ['FINAL','HEAD']:objects[key].visual.face_colors=np.tile([65,150,126,255],(len(objects[key].faces),1))
  for key in ['HISTORICAL_DISPLAY','FINAL_RIGID_SHAPE']:
   mesh=trimesh.Trimesh(posed[key]['V'],posed[key]['F'],process=False);mesh.visual.face_colors=np.tile([174,89,172,255],(len(mesh.faces),1));objects[key]=mesh
  R=np.load(f/'A_NATIVE.npz')['C'][:3,:3];allP=np.concatenate([m.vertices@R for m in objects.values()]);center=(allP.min(0)+allP.max(0))/2;width=float(np.ptp(allP,axis=0).max()*1.22);renders={};selected=[VIEWS[0],VIEWS[2],VIEWS[4]]
  for key,m in objects.items():
   m=m.copy();m.vertices=m.vertices@R-center;sc=scene(m.vertices,m.faces);renders[key]=[render(m,sc,v,width,540)[0] for v in selected]
  defs=[('最终实际模型\n彩色面归属','FINAL_COLOR',None,None),('旧GT展示摆位\n最终体＋GT','FINAL','HISTORICAL_DISPLAY',metrics['HISTORICAL_DISPLAY']['FINAL']),('同一末版GT摆位\n仅头部＋GT','HEAD','FINAL_RIGID_SHAPE',metrics['FINAL_RIGID_SHAPE']['HEAD']),('同一末版GT摆位\n最终体＋GT','FINAL','FINAL_RIGID_SHAPE',metrics['FINAL_RIGID_SHAPE']['FINAL'])]
  fig,axes=plt.subplots(4,3,figsize=(15,17));fig.subplots_adjust(left=.14,right=.99,top=.88,bottom=.065,hspace=.13,wspace=.025);fig.suptitle(case['id']+'｜最终连通模型与 GT 对齐核对',fontsize=22,fontweight='bold',y=.975);fig.text(.56,.946,f"末版来源 {PAYLOAD[:9]} · FINAL SHA256 {sha(f/'prediction/FINAL.npz')[:12]} · 模型未重拟合",ha='center',fontsize=11);fig.text(.56,.922,f"旧/末版GT刚体旋转相差 {angle:.1f}°。下面两行严格共用同一GT变换；尺度固定1，单位mm。",ha='center',fontsize=11)
  for i,(label,modelkey,gtkey,score) in enumerate(defs):
   for j,view in enumerate(selected):
    ax=axes[i,j];im=renders[modelkey][j] if gtkey is None else blend(renders[modelkey][j],renders[gtkey][j],.5,.5);ax.imshow(im,extent=(-width/2,width/2,-width/2,width/2));ax.axis('off')
    if i==0:ax.set_title(view[0],fontsize=13)
    if j==0:ax.text(-.04,.55,label,transform=ax.transAxes,ha='right',va='center',fontsize=11)
    scale=2 if width<20 else 5;x=-width*.43;y=-width*.43;ax.plot([x,x+scale],[y,y],color='#333333',lw=2);ax.text(x+scale/2,y+width*.02,f'{scale} mm',ha='center',fontsize=8)
    if score is not None and j==1:ax.text(.5,-.015,f"对称均值 {score['symmetric_mean_mm']:.3f} mm · P95 {score['symmetric_p95_mm']:.3f} mm",ha='center',transform=ax.transAxes,fontsize=10)
  fig.legend(handles=[Patch(color='#41967e',label='预测'),Patch(color='#ae59ac',label='GT'),Patch(color='#e7a336',label='推断连接（首行）')],loc='lower center',bbox_to_anchor=(.55,.034),ncol=3,frameon=False,fontsize=11);fig.text(.55,.017,'GT最佳刚体对齐仅评价形状；不证明真实内镜姿态、柄方向或连接。主指标排除预测旧底盖，GT保留完整表面。',ha='center',fontsize=10);path=OUT/(case['id']+'_FINAL_ac675532_GT_AUDIT.png');fig.savefig(path,dpi=150);plt.close(fig)
  receipt=dict(case=case['id'],payload_commit=PAYLOAD,final_npz_sha256=sha(f/'prediction/FINAL.npz'),colored_final_ply_sha256=sha(f/'delivery/connected_prior_colored.ply'),GT_identity=identity,GT_to_scene_rule='inverse of prediction_to_GT; model vertices unchanged',transforms=checks,pose_rotation_difference_deg=angle,metric_replay_max_difference_bound=1e-8,original_metrics_reproduced=True,domains=domains,GT_domain_faces_N=len(gt.get('F_material',gt['F'])),GT_has_semantic_material_mask='F_material' in gt,selected_start=best['start'],selected_by='lowest symmetric MSE among 24 recorded starts; not global-optimum guarantee',metrics=metrics,render=dict(common_rotation=R,common_center=center,common_width_mm=width,views=selected),plot_sha256=sha(path));save(OUT/(case['id']+'_AUDIT.json'),receipt);summary.append(dict(case=case['id'],figure=str(path.relative_to(TASK22)),sha256=sha(path),pose_rotation_difference_deg=angle,old_symmetric_mean_mm=metrics['HISTORICAL_DISPLAY']['FINAL']['symmetric_mean_mm'],final_symmetric_mean_mm=metrics['FINAL_RIGID_SHAPE']['FINAL']['symmetric_mean_mm'],head_same_final_pose_mean_mm=metrics['FINAL_RIGID_SHAPE']['HEAD']['symmetric_mean_mm']));print(case['id'],'AUDIT_MATCHED',angle,flush=True)
 save(OUT/'SUMMARY.json',summary);table(OUT/'METRICS.csv',table_rows);save(OUT/'VERIFICATION.json',dict(UTC=now(),status='PASS',model_refits_N=0,new_GT_optimizations_N=0,recorded_metric_replays_N=8,all_old_metrics_reproduced=True,scale_one_rigid_validated=True,material_domain_checked=True,kernel_path=inspect.getfile(shape_metrics),kernel_sha256=sha(inspect.getfile(shape_metrics)),source_prediction_freeze_sha256=sha(RUN/'PREDICTION_FREEZE.json')));verify_prediction(RUN)
if __name__=='__main__':main()
