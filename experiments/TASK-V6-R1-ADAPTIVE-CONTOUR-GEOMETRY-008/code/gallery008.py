"""008 compact gallery, reusing007 RGB/section and005 HTML/mesh renderers.

No GT file is opened by default. --gt only consumes evaluator exports after
prediction freeze; no alignment, fitting, metric selection or mesh edits occur.
"""
from bootstrap008 import *
import gallery007 as previous
import argparse
vis=previous.vis
COL=previous.COL
VIEWS=[('X+',0,0),('X-',0,180),('Y+',0,90),('Y-',0,-90),('Z+',90,-90),('Z-',-90,-90)]


def states(folder):return {k:dict(np.load(folder/(k+'.npz')))for k in ['P0','P2']}


def active_bounds(meshes):
 pts=np.concatenate([np.asarray(V)[np.unique(F)]for V,F in meshes]);mid=(pts.min(0)+pts.max(0))/2;radius=max(.1,float(np.ptp(pts,axis=0).max())*.55)
 return mid,radius


def axes3(ax,mid,radius,elev,azim):
 ax.set_xlim(mid[0]-radius,mid[0]+radius);ax.set_ylim(mid[1]-radius,mid[1]+radius);ax.set_zlim(mid[2]-radius,mid[2]+radius);ax.set_box_aspect((1,1,1));ax.set_proj_type('ortho');ax.view_init(elev,azim);ax.set(xlabel='X/mm',ylabel='Y/mm',zlabel='Z/mm');ax.tick_params(labelsize=6)
 # Axis-aligned review: hide only the collapsed viewing-axis ticks/label.
 if abs(elev)==90:ax.set_zticks([]);ax.set_zlabel('')
 elif azim%180==0:ax.set_xticks([]);ax.set_xlabel('')
 else:ax.set_yticks([]);ax.set_ylabel('')


def load_frozen_gt(folder):
 """Only evaluator-exported mm GT; original Blender paths remain unopened."""
 freeze=T8/'PREDICTION_FREEZE.json';assert freeze.exists(),'GT gallery requires prediction freeze'
 receipt=read(freeze);h=sha(freeze);scores=read(folder/'GT_SHAPE.json');assert scores['prediction_freeze_sha256']==h,'GT score belongs to another prediction freeze'
 if not scores.get('states'):return scores,None
 protected={str(Path(x['path']).resolve()):x['sha256']for x in receipt.get('files',[])if isinstance(x,dict)and 'path'in x and 'sha256'in x}
 for name in ['P0.npz','P2.npz']:
  p=(folder/name).resolve();assert str(p)in protected,'Prediction absent from global freeze: '+str(p);asset(p,protected[str(p)])
 path=folder/'GT_ALIGNED.npz';export=scores['gt_export'];assert Path(export['path']).resolve()==path.resolve(),'GT export path mismatch';asset(path,export['sha256']);a=dict(np.load(path));V=np.asarray(a['GT_V_mm']);F=np.asarray(a['GT_F_material'],int)
 assert V.ndim==2 and V.shape[1]==3 and np.isfinite(V).all()and F.ndim==2 and F.shape[1]==3
 assert F.min()>=0 and F.max()<len(V)
 return scores,dict(V=V,F=F,source=asset(path))


def render_gt(folder):
 scores,gt=load_frozen_gt(folder)
 if gt is None:return []
 ss=states(folder);p0,p=ss['P0'],ss['P2'];score=scores['states'];T0=np.asarray(score['P0']['T']);T2=np.asarray(score['P2']['T']);TF=np.asarray(score['P2']['fixed_P0']['T']);assert np.allclose(T0,TF),'Fixed-P0 transform must equal P0 transform'
 V0=previous.rigid_vertices(p0['V'],T0);V=previous.rigid_vertices(p['V'],T2);VF=previous.rigid_vertices(p['V'],TF);G,GF=gt['V'],gt['F'];mid,radius=active_bounds([(G,GF),(V,p['F'])])
 fig=vis.plt.figure(figsize=(11,7.2))
 for k,(label,elev,azim)in enumerate(VIEWS):
  ax=fig.add_subplot(2,3,k+1,projection='3d');vis.show_mesh(ax,G,GF,COL['GT'],.22,len(GF));vis.show_mesh(ax,V,p['F'],COL['P2'],.62,len(p['F']));axes3(ax,mid,radius,elev,azim);ax.set_title(label+' / GT grey, Body green',fontsize=8)
 metric=score['P2']['independent'];fixed=score['P2']['fixed_P0']['metrics'];title=folder.parent.name+' / '+folder.name+'\nFrozen final vs GT · scale=1; independent SE(3); shape only, deployment pose unknown'
 if metric.get('symmetric_mean_mm')is not None:title+=f"\nmean/P95={metric['symmetric_mean_mm']:.4f}/{metric['symmetric_p95_mm']:.4f} mm"
 fig.suptitle(title,fontsize=9);fig.tight_layout(rect=(0,0,1,.91));six=folder/'GT_FINAL_SIX.png';fig.savefig(six,dpi=115,bbox_inches='tight');vis.plt.close(fig)
 origin=(G.min(0)+G.max(0))/2;fig,axes=vis.plt.subplots(1,2,figsize=(10,4))
 for ax,normal,B,label in [(axes[0],np.array([0.,1,0]),np.array([[1.,0],[0,0],[0,1]]),'XZ'),(axes[1],np.array([1.,0,0]),np.array([[0.,0],[1,0],[0,1]]),'YZ')]:
  seg=[]
  for verts,faces,col,name,style in [(G,GF,COL['GT'],'GT','solid'),(V0,p0['F'],COL['P0'],'P0 independent','solid'),(V,p['F'],COL['P2'],'Final independent','solid'),(VF,p['F'],COL['fixed'],'Final fixed P0','dashed')]:seg.append(previous._section(ax,verts,faces,normal,origin,B,col,name,style))
  caps=p['F_solid'][np.asarray(p['inferred_base_faces'],bool)];seg.append(previous._section(ax,V,caps,normal,origin,B,COL['P2'],'inferred cap','dotted',.7));previous._limits2(ax,seg);ax.set(xlabel=label[0]+' / mm',ylabel='Z / mm',title='Actual triangle sections · '+label);ax.legend(fontsize=6)
 fig.suptitle(folder.parent.name+' / '+folder.name+'\nCommon GT-native central section planes; inferred closure dotted; no volume IoU',fontsize=9);fig.tight_layout(rect=(0,0,1,.88));section=folder/'GT_FINAL_SECTION.png';fig.savefig(section,dpi=115,bbox_inches='tight');vis.plt.close(fig)
 paths=[six,section];save(folder/'GT_REVIEW008.json',dict(prediction_freeze_sha256=sha(T8/'PREDICTION_FREEZE.json'),GT_export=gt['source'],scores=asset(folder/'GT_SHAPE.json'),prediction=asset(folder/'P2.npz'),files=[asset(p)for p in paths],renderer='existing005 show_mesh/007 rigid transform + actual triangle intersections',scaling=1,view_angles=VIEWS,view_center_mm=mid,view_radius_mm=radius,section_origin_GT_native_mm=origin,GT_read=True,original_Blender_read=False,alignment_performed=False));return paths


def render_configuration(folder):
 result=read(folder/'RESULT.json');data=load(result['input']);ss=states(folder)
 files,frames=previous.render_rgb(folder,data,ss);files.insert(0,previous.render_body(folder,data,ss));save(folder/'REVIEW008.json',dict(files=[asset(p)for p in files],selected_frames=frames,GT_read=False,renderer='Unmodified007 P0/final RGB projection and true triangle-section;005 HTML'))
 return files


def build_gallery():
 root=T8/'gallery';root.mkdir(parents=True,exist_ok=True);links=[]
 for case in read(T8/'CASES.json')['cases']:
  group=case['group'];parts=['<p><a href="index.html">全部物理组</a></p>']
  # Only main configurations appear as pictures. Ablations remain linked tables.
  for item in case['configurations']:
   folder=T8/'runs/results'/group/item['configuration'];r=read(folder/'RESULT.json')if(folder/'RESULT.json').exists()else None
   parts.append('<h2>'+vis.esc(item['configuration'])+'</h2>')
   if r is None:parts.append('<p>NOT_COMPLETED / 保留在固定分母中</p>');continue
   parts.append('<p>'+vis.esc(r['status'])+f"；最大位移 {r['displacement']['max_mm']:.4f} mm；新增面 {r.get('added_material_face_N',0)}；单位 mm。</p>")
   for name,label in [('RESULT.json','状态'),('STAGES.json','阶段/回滚'),('GROWTH.json','新增几何候选/拒绝'),('GEOMETRY_P2.json','Ring/基底/拓扑'),('BODY_SECTION.png','Ring与基底截面图'),('EVALUATION.json','全部FIT/HOLDOUT'),('GT_SHAPE.json','冻结后GT评分'),('COMPARE007_NATIVE.json','同P0 007对照')]:
    if(folder/name).exists():parts.append('<a href="'+vis.relative(folder/name,root)+'">'+label+'</a> · ')
   gtpath=folder/'GT_REVIEW008.json';has_gt=gtpath.exists()and(T8/'PREDICTION_FREEZE.json').exists()
   if has_gt:
    for image in read(gtpath)['files']:parts.append('<img loading="lazy" src="'+vis.relative(image['path'],root)+'">')
   else:parts.append('<p>GT：尚无可用冻结后导出；不推断缺失实体，不补造评分。</p>')
   if(folder/'REVIEW008.json').exists():
    for image in read(folder/'REVIEW008.json')['files']:
     if has_gt and Path(image['path']).name=='BODY_SECTION.png':continue
     parts.append('<img loading="lazy" src="'+vis.relative(image['path'],root)+'">')
  name=group+'.html';(root/name).write_text(vis.page(group+' / 008',''.join(parts)),encoding='utf-8');links.append('<li><a href="'+name+'">'+vis.esc(group)+'</a></li>')
 intro='<p>8个固定物理组；同名R5/R10属于同一实体的不同Ring条件。所有病例采用相同观测规则，从核验003/P0开始；GT仅在预测冻结后独立刚体评价。</p><p>每配置仅最终Body/GT同尺度六视角、真实三角面截线，以及每视频3张既有RGB；失败保留。不把收敛或图形美观当成科学成功。</p><p><a href="../TECHNICAL_REPORT.md">技术报告</a> · <a href="../evidence/MAIN_RESULTS.csv">全部结果</a> · <a href="../evidence/ABLATIONS.csv">同P0消融</a> · <a href="../evidence/COMPARE007_NATIVE.csv">007同定义评价</a></p><ul>'+''.join(links)+'</ul>'
 path=root/'index.html';path.write_text(vis.page('008 多视角轮廓与稀疏原始深度',intro),encoding='utf-8');return path

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--gt',action='store_true');p.add_argument('--gallery-only',action='store_true');p.add_argument('--index',type=int);p.add_argument('--self-test',action='store_true');a=p.parse_args()
 if a.self_test:previous.self_test()
 else:
  if not a.gallery_only:
   for i,item in enumerate(items()):
    if a.index is not None and i!=a.index:continue
    folder=T8/'runs/results'/item['group']/item['configuration']
    if not(folder/'RESULT.json').exists():continue
    if a.gt:
     if(folder/'GT_SHAPE.json').exists():render_gt(folder)
    else:render_configuration(folder)
  print(build_gallery())
