"""007 compact scientific gallery; GT paths only read behind explicit freeze gate."""
from bootstrap007 import *
import gallery005 as old
import argparse
from collections import Counter
vis=old.vis

def rigid_vertices(V,T):
 T=np.asarray(T,float)
 if T.shape!=(4,4)or not np.allclose(T[3],[0,0,0,1])or not np.allclose(T[:3,:3].T@T[:3,:3],np.eye(3),atol=1e-6)or abs(np.linalg.det(T[:3,:3])-1)>1e-6:raise ValueError('NON_RIGID_GT_TRANSFORM')
 return np.asarray(V)@T[:3,:3].T+T[:3,3]

def bottom_transform(V,T,G):
 """Evaluation-only native-Z lower-envelope alignment, no scale/rotation change."""
 Q=rigid_vertices(V,T);delta=float(np.asarray(G)[:,2].min()-Q[:,2].min());B=np.array(T,copy=True);B[2,3]+=delta
 return B,delta

def self_test():
 V=np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,1.]])
 T=np.eye(4);T[:3,3]=[1,2,3]
 assert np.allclose(rigid_vertices(V,T),V+[1,2,3])
 B,delta=bottom_transform(V,T,V+np.array([0,0,2.]))
 assert np.isclose(delta,-1.) and np.isclose(rigid_vertices(V,B)[:,2].min(),2.)
 assert np.array_equal(B[:3,:3],T[:3,:3])
 try:rigid_vertices(V,np.diag([2.,1.,1.,1.]))
 except ValueError:pass
 else:raise AssertionError('scale allowed')
 box=trimesh.creation.box(extents=[2.,2.,2.]);segments=vis.section(np.asarray(box.vertices),np.asarray(box.faces),np.array([0.,1.,0.]),np.zeros(3));assert len(segments)>0 and np.allclose(segments[:,:,1],0.) and np.isclose(abs(segments).max(),1.);old.self_test();print('007 gallery rigid/bottom-proxy/actual triangle-section checks passed')


COL={'GT':'#444444','P0':'#737d8d','P2':'#208e68','fixed':'#be6a28','added':'#ba3b82'}

def _states(folder):
 return {name:dict(np.load(folder/(name+'.npz')))for name in ['P0','P2']if(folder/(name+'.npz')).exists()}

def _equal3(ax,points):
 x=np.concatenate([p for p in points if len(p)]);mid=(x.min(0)+x.max(0))/2;r=max(float(np.ptp(x,axis=0).max())*.55,.1)
 ax.set_xlim(mid[0]-r,mid[0]+r);ax.set_ylim(mid[1]-r,mid[1]+r);ax.set_zlim(mid[2]-r,mid[2]+r);ax.set_box_aspect((1,1,1));ax.view_init(18,-65);ax.set(xlabel='X / mm',ylabel='Y / mm',zlabel='Z / mm')

def _section(ax,V,F,normal,origin,B,color,label,style='solid',lw=1.2):
 segments=(vis.section(V,F,normal,origin)-origin)@B
 ax.add_collection(vis.LineCollection(segments,colors=color,linewidths=lw,linestyles=style,label=label))
 return segments

def _limits2(ax,segments):
 points=[p.reshape(-1,2)for p in segments if len(p)]
 if not points:return
 p=np.concatenate(points);lo=p.min(0);hi=p.max(0);pad=max(float(np.ptp(p,axis=0).max())*.06,.05)
 ax.set_xlim(lo[0]-pad,hi[0]+pad);ax.set_ylim(lo[1]-pad,hi[1]+pad);ax.set_aspect('equal');ax.grid(alpha=.15)

def render_rgb(folder,data,states):
 """Exactly the old deterministic three real frames; only P0/final projections."""
 images=[];selection=[];meshes={k:scene(v['V'],v['F_solid'])for k,v in states.items()}
 for video in sorted({f['case']for f in data['frames']}):
  ff=old.select_frames([f for f in data['frames']if f['case']==video]);cad=data['video_cads'][video];cs=scene(cad['V'],cad['F']);fig,axes=vis.plt.subplots(len(ff),2,figsize=(8,2.5*len(ff)),squeeze=False)
  for row,f in zip(axes,ff):
   for ax,k in zip(row,['P0','P2']):
    vis.render_rgb_axis(ax,f,meshes[k],cs);ax.set_title(('P0'if k=='P0'else'Frozen final Body')+' / '+f['id']+' / '+f['role'],fontsize=9)
   selection.append(dict(video=video,frame=f['id'],role=f['role'],RGB=asset(f['RGB'])))
  fig.suptitle(folder.parent.name+' / '+folder.name+' / '+video.rsplit('_',1)[-1]+'\n同一冻结相机；绿=可见主体，紫=DXY；GT未用于预测/本图',fontsize=9);fig.tight_layout(rect=(0,0,1,.94));path=folder/('RGB_'+video.rsplit('_',1)[-1]+'.png');fig.savefig(path,dpi=110,bbox_inches='tight');vis.plt.close(fig);images.append(path)
 return images,selection

def render_body(folder,data,states):
 """Two simple panels retained even when no verified GT exists."""
 anchors=read(folder/'ANCHORS.json');r=read(folder/'RESULT.json');p=states['P2'];p0=states['P0'];origin=p0['V'][np.unique(p0['F'])].mean(0);normal=np.array([0.,1.,0.]);B=np.array([[1.,0.],[0.,0.],[0.,1.]])
 fig=vis.plt.figure(figsize=(10,4.2));ax=fig.add_subplot(121,projection='3d');sec=fig.add_subplot(122)
 for cad in data['video_cads'].values():vis.show_mesh(ax,cad['V'],cad['F'],'#333333',.13,1500)
 vis.show_mesh(ax,p['V'],p['F'],COL['P2'],.55,len(p['F']))
 if len(p['V'])>len(p0['V']):
  add=(p['F']>=len(p0['V'])).any(1);vis.show_mesh(ax,p['V'],p['F'][add],COL['added'],.75,len(p['F']))
 X=np.asarray([a['world']for a in anchors['selected']]).reshape(-1,3)
 if len(X):ax.scatter(*X.T,s=9,c='#da8e2c',label='raw depth anchors')
 _equal3(ax,[p['V'],*[v['V']for v in data['video_cads'].values()]]);ax.set_title('Final Body + Ring + raw anchors',fontsize=9)
 ss=[]
 for name,m in states.items():
  ss.append(_section(sec,m['V'],m['F'],normal,origin,B,COL[name],name))
  cap=m['F_solid'][np.asarray(m['inferred_base_faces'],bool)];ss.append(_section(sec,m['V'],cap,normal,origin,B,COL[name],'inferred cap'if name=='P2'else None,'dotted',.8))
 _limits2(sec,ss);sec.set(xlabel='native X / mm',ylabel='native Z / mm',title='真实三角面截线；P0中心固定XZ截面');sec.legend(fontsize=7)
 title=f"{folder.parent.name} / {folder.name} · {r['status']}\n原顶点最大位移 {r['displacement']['max_mm']:.4f} mm；新增顶点 {r.get('added_vertex_N',0)}；锚 {len(X)}；区域为几何代理，不等于柄根"
 fig.suptitle(title,fontsize=9);fig.tight_layout(rect=(0,0,1,.87));out=folder/'BODY_SECTION.png';fig.savefig(out,dpi=115,bbox_inches='tight');vis.plt.close(fig);return out

def render_rejected_sweep(folder,states):
 """One prespecified failed connected Boolean example; never a final prediction."""
 diagnostic=folder/'BOOLEAN_DIAGNOSTIC/SWEEP_SEED_0';path=diagnostic/'BODY.npz'
 if folder.name!='JOINT'or 'Ip_10.3'not in folder.parent.name or not path.exists():return None
 result=read(diagnostic/'RESULT.json');assert not result['adopted_as_main_prediction'];candidate=dict(np.load(path));tube=dict(np.load(diagnostic/'EMBEDDED_SWEEP.npz'));body=states['P2'];root=np.asarray(result['length']['exit_point']);direction=tube['centerline'][-1]-root;direction/=np.linalg.norm(direction);u=np.eye(3)[np.argmin(abs(direction))];u-=direction*(u@direction);u/=np.linalg.norm(u);normal=np.cross(u,direction);B=np.c_[u,direction]
 fig=vis.plt.figure(figsize=(10,4.5));ax=fig.add_subplot(121,projection='3d');sec=fig.add_subplot(122)
 vis.show_mesh(ax,body['V'],body['F'],COL['P2'],.25,len(body['F']));added=candidate['face_operand']==1;vis.show_mesh(ax,candidate['V'],candidate['F'][added],COL['added'],.85,len(candidate['F']));ax.plot(*tube['centerline'].T,color='#7b2361',lw=1.1);_equal3(ax,[body['V'],candidate['V']]);ax.set_title('Final Body + REJECTED Boolean Sweep',fontsize=9)
 ss=[_section(sec,body['V'],body['F'],normal,root,B,COL['P2'],'P2 final Body',lw=1.5),_section(sec,candidate['V'],candidate['F'],normal,root,B,COL['added'],'REJECTED candidate','dashed',1.2)];_limits2(sec,ss);sec.set(xlabel='root section U / mm',ylabel='sweep axis / mm',title='真实连接三角面截线；候选未采纳');sec.legend(fontsize=7,loc='lower left')
 why=Counter(x.rsplit(':',1)[-1]for x in result['reasons']);geo=result['geometry'];length=result['length']['exposed_stalk_length_mm'];fig.suptitle(folder.parent.name+f" / JOINT · REJECTED / STALK NOT RESTORED\n真实新增连接拓扑；外露中心线 {length:.3f} mm；{dict(why)}\nwatertight={geo['watertight']}, components={geo['components_N']}, self-intersections={geo['self_intersection_pairs_N']}；Ring通过，逐视角轮廓失败",fontsize=9);fig.tight_layout(rect=(0,0,1,.84));out=folder/'REJECTED_SWEEP.png';fig.savefig(out,dpi=120,bbox_inches='tight');vis.plt.close(fig);save(folder/'REJECTED_SWEEP_REVIEW.json',dict(candidate=asset(path),candidate_result=asset(diagnostic/'RESULT.json'),final=asset(folder/'P2.npz'),image=asset(out),selection='prespecified Ip10.3 main seed0 exact Boolean diagnostic; not selected for visual quality',adopted=False,GT_read=False,section_origin=root,section_normal=normal));return out

def render_configuration(folder):
 # A pre-freeze presentation receipt may be part of the immutable ledger.
 # Never replace it (or its linked PNGs) with an improved postfreeze rendering.
 frozen=T7/'PREDICTION_FREEZE.json';receipt=folder/'REVIEW007.json'
 if frozen.exists():
  protected=next((a for a in read(frozen)['files']if Path(a['path']).resolve()==receipt.resolve()),None)
  if protected is not None:
   asset(receipt,protected['sha256']);record=read(receipt)
   for image in record['files']:asset(image['path'],image['sha256'])
   print('PRESERVE_FROZEN_PRESENTATION',folder,flush=True)
   return [Path(a['path'])for a in record['files']]
 r=read(folder/'RESULT.json');data=load(r['input']);states=_states(folder);files,frames=render_rgb(folder,data,states);files.insert(0,render_body(folder,data,states));failed=render_rejected_sweep(folder,states);files.insert(1,failed)if failed is not None else None;save(folder/'REVIEW007.json',dict(files=[asset(p)for p in files],selected_frames=frames,GT_read=False,renderer='existing005 select_frames /002 RGB/001 true triangle section and mesh renderer'));return files

_VERIFIED_FREEZE_SHA=None

def _verify_gt(folder):
 from gt005 import load_gt
 from freeze007 import verify
 global _VERIFIED_FREEZE_SHA
 h=sha(T7/'PREDICTION_FREEZE.json')
 if _VERIFIED_FREEZE_SHA is None:verify();_VERIFIED_FREEZE_SHA=h
 assert _VERIFIED_FREEZE_SHA==h,'PREDICTION_FREEZE_CHANGED_DURING_GALLERY'
 manifest=read(T7/'evidence/GT_MANIFEST.json');assert manifest['prediction_freeze_sha256']==h
 entry=next(e for e in manifest['entries']if e['group']==folder.parent.name);scores=read(folder/'GT_SHAPE.json');assert scores['prediction_freeze_sha256']==h
 if not entry['status'].startswith('VERIFIED'):return entry,scores,None
 return entry,scores,load_gt(entry)

def render_gt(folder):
 """One compact figure: scale-one overlay, actual sections and local detail."""
 entry,scores,gt=_verify_gt(folder)
 if gt is None:return []
 states=_states(folder);p=states['P2'];p0=states['P0'];T=np.asarray(scores['states']['P2']['T']);T0=np.asarray(scores['states']['P0']['T']);TF=np.asarray(scores['states']['P2']['fixed_P0']['T']);assert np.allclose(T0,TF)
 V=rigid_vertices(p['V'],T);VF=rigid_vertices(p['V'],TF);V0=rigid_vertices(p0['V'],T0);G=gt['V'];GF=gt.get('F_material',gt['F']);origin=(G.min(0)+G.max(0))/2;normal=np.array([0.,1.,0.]);B=np.array([[1.,0.],[0.,0.],[0.,1.]])
 fig=vis.plt.figure(figsize=(13,4.4));ax=fig.add_subplot(131,projection='3d');sec=fig.add_subplot(132);zoom=fig.add_subplot(133)
 vis.show_mesh(ax,G,GF,COL['GT'],.2,len(GF));vis.show_mesh(ax,V,p['F'],COL['P2'],.6,len(p['F']));_equal3(ax,[G,V]);ax.set_title('GT / final Body · independent SE(3)',fontsize=9)
 segments=[]
 for a in [sec,zoom]:
  ss=[_section(a,G,GF,normal,origin,B,COL['GT'],'GT',lw=1.8),_section(a,V0,p0['F'],normal,origin,B,COL['P0'],'P0',lw=1.0),_section(a,V,p['F'],normal,origin,B,COL['P2'],'Final independent',lw=1.5),_section(a,VF,p['F'],normal,origin,B,COL['fixed'],'Final fixed P0','dashed',.9)]
  cap=p['F_solid'][np.asarray(p['inferred_base_faces'],bool)];ss.append(_section(a,V,cap,normal,origin,B,COL['P2'],'inferred cap','dotted',.7));_limits2(a,ss);segments=ss
 sec.set(xlabel='GT native X − center / mm',ylabel='GT native Z − center / mm',title='真实三角面截线 / 固定GT原生XZ');sec.legend(fontsize=6)
 # Deterministic detail center: attachment of accepted new faces, else section
 # center. It is never selected by closest-looking alignment or GT improvement.
 new=(p['F']>=len(p0['V'])).any(1)if len(V)>len(V0)else np.zeros(len(p['F']),bool)
 if new.any():
  mixed=p['F'][new];roots=np.unique(mixed[mixed<len(V0)]);point=V[roots].mean(0)if len(roots)else V[len(V0):].mean(0);center=(point-origin)@B;detail='新增连接根部附近；非核验解剖柄根'
 else:center=np.zeros(2);detail='中心厚度局部；无新增接受柄根'
 extent=np.ptp(np.concatenate([x.reshape(-1,2)for x in segments if len(x)]),axis=0)if any(len(x)for x in segments)else np.ones(2);radius=max(.35,float(extent.max())*.22)
 zoom.set_xlim(center[0]-radius,center[0]+radius);zoom.set_ylim(center[1]-radius,center[1]+radius);zoom.set_aspect('equal');zoom.set(xlabel='section U / mm',ylabel='section Z / mm',title=detail,);zoom.title.set_fontsize(8)
 a=scores['states']['P2']['independent'];fix=scores['states']['P2']['fixed_P0']['metrics'];fig.suptitle(f"{folder.parent.name} / {folder.name}\nscale=1，冻结后形态评价，非视频/Ring绝对位姿 · mean/P95 {a['symmetric_mean_mm']:.4f}/{a['symmetric_p95_mm']:.4f} mm；fixed P0 {fix['symmetric_mean_mm']:.4f}/{fix['symmetric_p95_mm']:.4f} mm",fontsize=9);fig.tight_layout(rect=(0,0,1,.86));out=folder/'GT_FINAL_SECTION.png';fig.savefig(out,dpi=120,bbox_inches='tight');vis.plt.close(fig)
 files=[out];review=dict(prediction_freeze_sha256=sha(T7/'PREDICTION_FREEZE.json'),GT=asset(entry['mesh_path']),GT_unit_factor_to_mm=entry['unit_factor_to_mm'],final=asset(folder/'P2.npz'),score=asset(folder/'GT_SHAPE.json'),section_origin_GT_native_mm=origin,section_normal_GT_native=normal,detail_center_section_mm=center,detail_rule=detail,scope='scale-one aligned shape, not deployment pose',files=[asset(out)])
 if 'IIa_4.5' in folder.parent.name:
  bottom=render_bottom(folder,p,gt,T,origin,normal,B);files.append(bottom);review['files'].append(asset(bottom))
 save(folder/'GT_REVIEW007.json',review);return files

def render_bottom(folder,p,gt,T,origin,normal,B):
 from gt_shape005 import shape_metrics
 TB,delta=bottom_transform(p['V'][np.unique(p['F'])],T,gt['V'][np.unique(gt.get('F_material',gt['F']))]);fig,axes=vis.plt.subplots(1,2,figsize=(9.5,4.3));records=[];allsegments=[]
 for ax,M,name in zip(axes,[T,TB],['Independent SE(3)','Same rotation + lower-envelope Z shift']):
  V=rigid_vertices(p['V'],M);ss=[_section(ax,gt['V'],gt.get('F_material',gt['F']),normal,origin,B,COL['GT'],'GT',lw=1.7),_section(ax,V,p['F'],normal,origin,B,COL['P2'],'final Body',lw=1.3)];cap=p['F_solid'][np.asarray(p['inferred_base_faces'],bool)];ss.append(_section(ax,V,cap,normal,origin,B,COL['P2'],'inferred cap','dotted',.8));allsegments+=ss;metrics=shape_metrics(p,gt,M,samples=6000,seed=5005,volume_comparable=False);records.append(dict(name=name,T=M,metrics=metrics));ax.set(xlabel='section U / mm',ylabel='section Z / mm',title=name+f"\nmean/P95 {metrics['symmetric_mean_mm']:.4f}/{metrics['symmetric_p95_mm']:.4f} mm");ax.title.set_fontsize(9);ax.legend(fontsize=7)
 for ax in axes:_limits2(ax,allsegments)
 fig.suptitle(folder.parent.name+' / '+folder.name+f'\n底部敏感性诊断：GT原生Z下包络平移 {delta:+.4f} mm；不缩放/不再旋转\n未核验GT底盖语义，不代表真实基底配准；不反馈预测或选优',fontsize=9);fig.tight_layout(rect=(0,0,1,.83));out=folder/'GT_BOTTOM_SENSITIVITY.png';fig.savefig(out,dpi=120,bbox_inches='tight');vis.plt.close(fig);save(folder/'BOTTOM_SENSITIVITY.json',dict(prediction_freeze_sha256=sha(T7/'PREDICTION_FREEZE.json'),rule='after independent SE3, translate only native GT Z to equal material-vertex minimum; no further fitting; evaluation sensitivity only',delta_Z_mm=delta,bottom_semantics='UNVERIFIED_NATIVE_Z_LOWER_ENVELOPE_PROXY',states=records,image=asset(out)));return out

def build_gallery():
 root=T7/'gallery';root.mkdir(exist_ok=True);links=[];cases=read(T7/'CASES.json')['cases']
 for case in cases:
  group=case['group'];parts=['<p><a href="index.html">返回全部实体目录</a></p>']
  for result in sorted((T7/'runs/results'/group).glob('*/RESULT.json')):
   folder=result.parent;r=read(result);parts.append('<h2>'+vis.esc(folder.name)+'</h2><p>'+vis.esc(r['status'])+f" · Body最大位移 {r['displacement']['max_mm']:.4f} mm；锚 {r['anchor_N']}；新增顶点 {r.get('added_vertex_N',0)}。</p>")
   for name,label in [('RESULT.json','状态'),('STAGES.json','主体接受/拒绝'),('GROWTH.json','Sweep全部候选'),('ANCHORS.json','原始锚及淘汰清单'),('RAW_HERO_EVALUATION.json','原始完整HERO残差'),('HERO_ALIGNMENT.json','Body冻结后HERO贴合'),('GT_SHAPE.json','GT评分'),('BOTTOM_SENSITIVITY.json','底部敏感性')]:
    if(folder/name).exists():parts.append('<a href="'+vis.relative(folder/name,root)+'">'+label+'</a> · ')
   gt=folder/'GT_SHAPE.json'
   if gt.exists():
    score=read(gt);parts.append('<p>GT状态：'+vis.esc(score.get('status','评分见链接'))+'；独立形态对齐不代表视频/Ring绝对位姿。推断底盖不参与形态距离。</p>')
   else:parts.append('<p>GT：尚未评价；不补造评分。</p>')
   # Scientific final comparison first; minimal RGB evidence below.
   for receipt in ['GT_REVIEW007.json','REVIEW007.json']:
    if(folder/receipt).exists():
     for image in read(folder/receipt)['files']:parts.append('<img loading="lazy" src="'+vis.relative(image['path'],root)+'">')
  if len(parts)==1:parts.append('<p>尚无完成输出；该实体仍在固定分母中。</p>')
  name=group+'.html';(root/name).write_text(vis.page(group+' / 007',''.join(parts)),encoding='utf-8');links.append('<li><a href="'+name+'">'+vis.esc(group)+'</a> — '+vis.esc(case.get('reason','固定案例'))+'</li>')
 body='<p>'+str(len(cases))+' 个固定物理实体；全部从核验003/P0开始。轮廓主导 + 预选原始稀疏深度锚 + 可学习椭圆B-spline Sweep；Body冻结后才贴合HERO。保留失败及无核验GT组。单位mm。</p><p>主图：冻结后GT刚体形态叠加、真实三角面截面及局部。每视频至多3张固定输入帧，不展示更多中间状态。</p><p><a href="../TECHNICAL_REPORT.md">技术报告</a> · <a href="../CASES.json">固定实体/输入身份</a></p><ul>'+''.join(links)+'</ul>'
 p=root/'index.html';p.write_text(vis.page('007 轮廓、稀疏原始HERO锚与柄部生长',body),encoding='utf-8');return p

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--group');p.add_argument('--configuration');p.add_argument('--self-test',action='store_true');p.add_argument('--gt',action='store_true');p.add_argument('--gallery-only',action='store_true');a=p.parse_args()
 if a.self_test:self_test()
 else:
  if not a.gallery_only:
   for r in sorted((T7/'runs/results').glob('*/*/RESULT.json')):
    if a.group and a.group not in r.parent.parent.name:continue
    if a.configuration and a.configuration!=r.parent.name:continue
    if a.gt:render_gt(r.parent)
    else:render_configuration(r.parent)
    print('GALLERY007',r.parent.parent.name,r.parent.name,flush=True)
  print(build_gallery())
