"""Actual exported meshes, shared six-view viewport, exact section and heldout RGB."""
from evaluate019 import require_freeze,held_views
from solid019 import *
from scipy.spatial import cKDTree
import cv2,argparse
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.collections import LineCollection
from matplotlib.patches import Patch
from PIL import Image
OLD=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-018/experiments/TASK-018-REAL-HERO-STITCH-PILOT/code/six_views018.py')
# Reuse just the existing scientific renderer, without importing its data adapters.
raw=OLD.read_bytes();tree=ast.parse(raw);node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='render');namespace=dict(np=np,o3d=o3d);exec(compile(ast.Module(body=[node],type_ignores=[]),str(OLD),'exec'),namespace);render=namespace['render']
views_node=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='VIEWS' for t in n.targets));VIEWS=ast.literal_eval(views_node.value)
plt.rcParams['font.family']=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc').get_name();plt.rcParams['axes.unicode_minus']=False
LABELS={'Is48_R5':'Is 4.8 mm · R5','IIa45_R10':'IIa 4.5 mm · R10','Ip103_R5':'Ip 10.3 mm · R5','Ip20_R10_005':'Ip 20.0 mm · R10 / 005'}
GREEN=np.array([91,155,136,255]);PURPLE=np.array([151,112,187,255]);ORANGE=np.array([219,147,57,255])

def load_mesh(path,color=None):
 m=trimesh.load(path,process=False)
 if color is not None:m.visual.face_colors=np.tile(color,(len(m.faces),1))
 return m

def blend(a,b,wa=.5,wb=.5):
 ma=np.any(a<.995,axis=2);mb=np.any(b<.995,axis=2);out=np.ones_like(a)
 out[ma&~mb]=a[ma&~mb];out[mb&~ma]=b[mb&~ma];both=ma&mb;out[both]=wa*a[both]+wb*b[both]
 return out

def comparison(folder,case):
 d=folder/'delivery';out=folder/'figures';out.mkdir(exist_ok=True);result=read(folder/'prediction/RESULT.json');selection=read(folder/'evaluation/REVIEW_SELECTION.json')
 meshes=dict(surface=load_mesh(d/'frozen_surface.ply'),body=load_mesh(d/'body_only.ply',GREEN),final=load_mesh(d/'final_solid.ply',GREEN),gt=load_mesh(d/'gt_aligned.ply',PURPLE));candidate_label=None;candidate_path=None
 if selection['candidate']:
  candidate_path=d/(selection['candidate'].lower()+'.ply');meshes['candidate']=load_mesh(candidate_path,ORANGE);candidate_label='未采用并集候选\n存在三角形相交'
 else:
  candidates=sorted(d.glob('candidate_*_tube.ply'))
  if candidates:
   candidate_path=candidates[0];tube=load_mesh(candidate_path,ORANGE)
   # Explicit diagnostic overlay of the exported tube and head, not a claimed union.
   meshes['candidate']=trimesh.util.concatenate([meshes['body'],tube]);candidate_label='未采用管体叠加\n自交；不是实体并集'
 rotation=np.load(folder/'SOURCE_CAMERAS.npz')['C'][0,:3,:3];allV=np.concatenate([np.asarray(m.vertices)@rotation for m in meshes.values()]);center=(allV.min(0)+allV.max(0))/2;width=float(np.ptp(allV,axis=0).max()*1.25)
 transformed={};scenes={}
 for key,m in meshes.items():
  z=m.copy();z.vertices=np.asarray(z.vertices)@rotation-center;transformed[key]=z;scenes[key]=scene(z.vertices,z.faces)
 rendered={key:[render(m,scenes[key],v,width,600)[0] for v in VIEWS] for key,m in transformed.items()}
 rowdefs=[('冻结开放曲面\n已去共享平移','surface'),('仅主体 = 最终\n平面封底','body'),('曲面 + 主体\n主体透明示意','overlay')]
 if 'candidate' in meshes:rowdefs.append((candidate_label,'candidate'))
 rowdefs.append(('GT / 最终对照\n紫：GT多出\n绿：预测多出','gt_compare'))
 n=len(rowdefs);fig,axes=plt.subplots(n,6,figsize=(23,3.25*n+1.8));fig.subplots_adjust(left=.095,right=.992,bottom=.065,top=.89,wspace=.025,hspace=.15)
 fig.suptitle(LABELS[case['id']]+'｜冻结曲面 → 实体 → 原始 GT · 六视角对照',fontsize=23,fontweight='bold',y=.975)
 fig.text(.52,.936,'相对主参考 A 相机的六个正交方向；所有对象共用中心、毫米/像素与裁剪范围',ha='center',fontsize=13)
 scale=max(s for s in [.1,.2,.5,1,2,5,10,20] if s<width*.2)
 for r,(label,key) in enumerate(rowdefs):
  for c in range(6):
   ax=axes[r,c]
   if key=='overlay':
    a=rendered['surface'][c];b=rendered['body'][c];mask=np.any(b<.995,axis=2);im=a.copy();im[mask]=.70*a[mask]+.30*b[mask]
   elif key=='gt_compare':im=blend(rendered['gt'][c],rendered['final'][c])
   else:im=rendered[key][c]
   ax.imshow(im,extent=(-width/2,width/2,-width/2,width/2));ax.axis('off')
   if r==0:ax.set_title(VIEWS[c][0],fontsize=15,pad=10)
   if c==0:ax.text(-.075,.5,label,ha='right',va='center',transform=ax.transAxes,fontsize=12,fontweight='bold',color='#334155')
   x=-.44*width;y=-.44*width;ax.plot([x,x+scale],[y,y],c='#334155',lw=2);ax.text(x+scale/2,y+.02*width,f'{scale:g} mm',fontsize=9,ha='center')
 fig.text(.52,.036,f'真实来源曲面：A蓝 / B橙；实体：绿；GT：紫。每格视野 {width:.2f} mm。GT仅固定尺度刚体形状对照，实际内镜位姿未知。',ha='center',fontsize=12)
 fig.text(.52,.015,'空隙、分离片、层差与失败候选均保留。候选未进入最终实体；GT没有用于拟合、截底、选源或模型选择。',ha='center',fontsize=11,color='#64748b')
 path=out/'SIX_VIEW_COMPARISON.png';fig.savefig(path,dpi=160);plt.close(fig)
 save(out/'CAMERAS.json',dict(rotation_common_to_A=rotation,center_in_A_axes_mm=center,field_width_mm=width,render_pixels_per_panel=600,views=VIEWS,shared_viewport=True,renderer_source=str(OLD),renderer_sha256=sha(OLD),meshes={k:dict(vertices_N=len(m.vertices),faces_N=len(m.faces)) for k,m in meshes.items()},candidate_path=str(candidate_path) if candidate_path else None,candidate_semantics=candidate_label,source_frame=read(folder/'A_SOURCE.json')['meta']['source_id']))
 return path

def section(folder,case):
 out=folder/'figures';surface=load_mesh(folder/'delivery/frozen_surface.ply');body=load_mesh(folder/'delivery/final_solid.ply');gt=load_mesh(folder/'delivery/gt_aligned.ply');features=dict(np.load(folder/'prediction/FEATURES.npz'));base=np.array(read(folder/'prediction/BASE.json')['plane']);n=base[:3]
 groups=read(folder/'prediction/WALL_REGIONS.json')['groups'];critical=features['P'][np.asarray(groups[0]['ids'],int)].mean(0) if groups else features['P'].mean(0)
 center=np.asarray(body.vertices).mean(0);origin=center-(center@n+base[3])*n;lat=critical-center;lat-=n*(lat@n)
 if np.linalg.norm(lat)<1e-5:lat=plane_basis(n)[:,0]
 lat/=np.linalg.norm(lat);Q=np.c_[lat,np.cross(n,lat),n];verts={k:(np.asarray(m.vertices)-origin)@Q for k,m in [('surface',surface),('body',body),('gt',gt)]}
 allP=np.concatenate(list(verts.values()));lo=allP[:,[0,2]].min(0);hi=allP[:,[0,2]].max(0);pad=np.maximum(.1*(hi-lo),.3);lo-=pad;hi+=pad;lo[1]=min(lo[1],-.3)
 x=np.linspace(lo[0],hi[0],700);z=np.linspace(lo[1],hi[1],600);xx,zz=np.meshgrid(x,z);points=np.c_[xx.ravel(),np.zeros(xx.size),zz.ravel()]@Q.T+origin
 occupancy_map=occupancy(dict(V=np.asarray(body.vertices),F=np.asarray(body.faces)),points).reshape(xx.shape)
 fig,ax=plt.subplots(figsize=(11,8.4));ax.imshow(np.where(occupancy_map,1.,np.nan),extent=(lo[0],hi[0],lo[1],hi[1]),origin='lower',cmap=matplotlib.colors.ListedColormap(['#b2d6c8']),alpha=.85,aspect='equal')
 lines={}
 for key,mesh,color,lw in [('body',body,'#348366',1.4),('gt',gt,'#9867b7',1.1),('surface',surface,'#2ea4d6',1.5)]:
  segments,faces=trimesh.intersections.mesh_plane(trimesh.Trimesh(verts[key],mesh.faces,process=False),[0,1,0],[0,0,0],return_faces=True);lines[key]=segments
  if key=='surface' and len(segments):
   mapping=np.load(folder/'delivery/SOURCE_MAPPING.npz');colors=np.array(['#2ea4d6','#ef8b2e'])[mapping['face_source'][faces]]
   midpoint=segments.mean(1)@Q.T+origin;outside=signed_distance(dict(V=np.asarray(body.vertices),F=np.asarray(body.faces)),midpoint)>.15;colors[outside]='#d73036'
  else:colors=color
  if len(segments):ax.add_collection(LineCollection(segments[:,:,[0,2]],colors=colors,linewidths=lw,label=key))
 reliable=features['reliable_inward'];local=(features['P']-origin)@Q;ids=np.flatnonzero(reliable&(abs(local[:,1])<max(.15,.03*(hi[0]-lo[0]))))
 if len(ids):
  ids=ids[np.linspace(0,len(ids)-1,min(6,len(ids))).astype(int)]
  for j in ids:
   direction=-features['normal'][j]@Q;direction=direction[[0,2]]*.25;ax.annotate('',xy=local[j,[0,2]]+direction,xytext=local[j,[0,2]],arrowprops=dict(arrowstyle='->',lw=1.4,color='#172554'))
 ax.axhline(0,color='#475569',ls='--',lw=1.2,label='截底平面');ax.set_xlim(lo[0],hi[0]);ax.set_ylim(lo[1],hi[1]);ax.set_aspect('equal');ax.set_xlabel('剖面横向 / mm');ax.set_ylabel('距截底平面的高度 / mm');ax.grid(alpha=.16)
 ax.set_title(LABELS[case['id']]+'｜真实三角网格剖面\n浅绿填充=最终实体内部；箭头=可靠内向探入 0.25 mm',fontsize=15)
 ax.legend(handles=[Patch(color='#b2d6c8',label='最终实体内部'),Patch(color='#2ea4d6',label='来源A切线'),Patch(color='#ef8b2e',label='来源B切线'),Patch(color='#d73036',label='仍在体外 >0.15 mm'),Patch(color='#9867b7',label='对齐GT切线')],loc='best',fontsize=9)
 fig.text(.5,.02,'剖切面穿过头部中心及FIT中最大体外区域；GT仅形状参照。弱基底状态见报告。',ha='center',fontsize=10);fig.tight_layout(rect=(0,.04,1,1));path=out/'SECTION.png';fig.savefig(path,dpi=170);plt.close(fig)
 save(out/'SECTION.json',dict(origin_common_mm=origin,basis_columns=Q,selection='head center + largest FIT outside region, no GT-selected section',actual_mesh_intersections={k:len(v) for k,v in lines.items()},interior='exact exported final mesh ray parity occupancy',probe_distance_mm=.25));np.savez_compressed(out/'SECTION_SEGMENTS.npz',**lines)
 return path

def held_rgb(folder,case):
 views=held_views(folder);metrics=read(folder/'evaluation/HELDOUT.json')['FINAL']['frames'];selected=max(metrics,key=lambda r:r['background_outside_N']/max(1,r['foreground_N']));v=next(v for v in views if v['frame']['case']+'/'+v['frame']['id']==selected['frame']);f=v['frame'];rgb=cv2.imread(f['RGB'])[:,:,::-1];labels=v['labels'];K=np.array(f['K']);C=np.array(f['C'])
 final=load_mesh(folder/'delivery/final_solid.ply');maps=ray_map(final.vertices,final.faces,K,C,labels.shape);visible=maps['valid']&(maps['z']<v['ring']['z']-.01);outside=visible&(labels==0)&~v['unknown'];image=rgb.astype(float)/255;image[visible]=.55*image[visible]+.45*GREEN[:3]/255;image[outside]=.25*image[outside]+.75*np.array([.95,.12,.14])
 domain=(labels>0)|visible;y,x=np.nonzero(domain);pad=18;box=(max(0,x.min()-pad),min(labels.shape[1],x.max()+pad),max(0,y.min()-pad),min(labels.shape[0],y.max()+pad))
 fig,axes=plt.subplots(1,2,figsize=(13,6));fig.suptitle(LABELS[case['id']]+'｜真实留出 '+f['case'][-3:]+'/'+f['id'],fontsize=18,fontweight='bold')
 for ax,im,title in zip(axes,[rgb,image],['原始内镜 RGB','冻结最终实体投影；红=已知背景越界']):
  ax.imshow(im);ax.set_xlim(box[:2]);ax.set_ylim(box[3],box[2]);ax.axis('off');ax.set_title(title,fontsize=12)
  if ax is axes[1]:
   ax.contour(labels==1,levels=[.5],colors=['#5ee6da'],linewidths=.9);ax.contour(v['ring']['valid'],levels=[.5],colors=['#f7ca62'],linewidths=.7)
 fig.text(.5,.06,f"本帧前景覆盖 {selected['covered_foreground_N']}/{selected['foreground_N']} px；已知背景越界 {selected['background_outside_N']} px；Ring遮挡 {selected['ring_occluded_N']} px。",ha='center',fontsize=11)
 fig.text(.5,.025,'青线=真实前景边界，黄线=真实Ring CAD投影；不在真实相机画面中投影摆位未知的GT。',ha='center',fontsize=10,color='#64748b');fig.subplots_adjust(bottom=.15,top=.83,wspace=.04);path=folder/'figures/HELDOUT_RGB.png';fig.savefig(path,dpi=170);plt.close(fig)
 save(folder/'figures/HELDOUT_FRAME.json',dict(frame=f,RGB_sha256=sha(f['RGB']),selection='largest final known-background/foreground ratio after freeze; visualization only',crop=box,metrics=selected,GT_projected=False));return path

def main(run):
 require_freeze(run);rows=[]
 for case in read(run/'CONFIG.json')['cases']:
  folder=run/case['id'];paths=[comparison(folder,case),section(folder,case),held_rgb(folder,case)]
  for p in paths:
   with Image.open(p) as im:im.load();assert min(im.size)>500
  rows.append(dict(case=case['id'],files={str(p.relative_to(run)):sha(p) for p in paths}));print(case['id'],'FIGURES_READY',flush=True)
 save(run/'FIGURE_MANIFEST.json',rows);require_freeze(run)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,default=TASK/'run');main(p.parse_args().run)
