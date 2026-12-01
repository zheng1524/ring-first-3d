"""Actual RGB, common-camera ray overlays and metric mesh sections; no generated image."""
from common022 import *
from fit019 import load_fit
from evidence022 import visibility_partition
from figures019 import render
import matplotlib
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import Patch
from PIL import Image
import cv2,argparse
GREEN='#5b9b88';BLUE='#2d9ac6';BACK='#c086cc';ROOTCOLOR='#e7a336';RED='#eb3445';GT='#8660a6'
PALETTE=np.array([[91,155,136],[45,154,198],[192,134,204],[231,163,54]])/255.

def actual_mesh(m,color):
 mesh=trimesh.Trimesh(m['V'],m.get('F_solid',m['F']),process=False);mesh.visual.face_colors=np.tile(matplotlib.colors.to_rgba(color),(len(mesh.faces),1));return mesh

def draw_frame(ax0,ax1,v,tube,body,kind,row):
 f=v['frame'];assert sha(f['RGB'])==f['RGB_sha256'];rgb=cv2.imread(f['RGB'])[:,:,::-1];K=np.array(f['K']);C=np.array(f['C']);shape=v['labels'].shape;t=ray_map(tube['V'],tube['F_solid'],K,C,shape);b=ray_map(body['V'],body['F_solid'],K,C,shape);parts=visibility_partition(t['z'],b['z'],v['ring']['z'],v['labels'],v['unknown']);uv=np.c_[np.nonzero(t['valid'])[1],np.nonzero(t['valid'])[0]];_,fi,_=geo.cast(scene(tube['V'],tube['F_solid']),uv,K,C);km=np.zeros(shape,int);km[uv[:,1],uv[:,0]]=kind[fi];visible=parts['new_foreground']|parts['existing_head_occluded']|parts['background'];im=rgb.astype(float)/255;im[visible]=.40*im[visible]+.60*PALETTE[km[visible]];im[parts['background']]=.25*im[parts['background']]+.75*np.array([.92,.18,.24]);hidden=parts['hidden_head']|parts['hidden_ring']
 for ax,data in [(ax0,rgb),(ax1,im)]:
  ax.imshow(data);ax.set_xlim(0,shape[1]);ax.set_ylim(shape[0],0);ax.axis('off')
 short=f['case'].split('/')[-1]+'/'+f['id'];parent='HERO父帧' if row['is_HERO_parent'] else '非HERO父帧'
 ax0.set_title(f"原始 FIT：{short}\n{parent} · 距最近HERO视角 {row['min_HERO_angle_deg']:.1f}°",fontsize=11)
 ax1.set_title(f"同相机头部＋候选（未采纳）\n新增前景 {row['new_foreground_N']} px；背景 {row['background_N']} px",fontsize=11)
 ax1.contour((b['valid']&(b['z']<v['ring']['z']-.01)),levels=[.5],colors=[GREEN],linewidths=.95)
 ax1.contour(v['labels']==1,levels=[.5],colors=['#8ff2e0'],linewidths=.65)
 if hidden.any():ax1.contour(hidden,levels=[.5],colors=['#dddddd'],linewidths=.7,linestyles='dashed')
 ax1.contour(v['ring']['valid'],levels=[.5],colors=['#ffe490'],linewidths=.5)
 return dict(frame=short,RGB_path=f['RGB'],RGB_sha256=sha(f['RGB']),K=K,C=C,FIT_metrics=row,GT_projected=False,display='full original 640x360 image, no resizing of geometry; gray dashed contours are invisible candidate footprint only')

def diagram(ax,body,tube,wall,allhero,kind,proposal,join,gt,section=False):
 axis=np.array(proposal['axis']);right=np.array(proposal['initial_section_axis']);right-=axis*(right@axis);right/=np.linalg.norm(right);toward=np.cross(right,axis);Q=np.c_[right,axis,toward];origin=np.array(proposal['control_mm'])[1];objects=dict(head=body,tube=tube,wall=wall,hero=allhero);objects.update({'GT':gt} if gt is not None else {});positions={k:(m['V']-origin)@Q for k,m in objects.items()};P=np.concatenate(list(positions.values()));center=(P.min(0)+P.max(0))/2;width=float(np.ptp(P,axis=0).max()*1.18)
 if not section:
  meshes=[actual_mesh(body,GREEN),actual_mesh(tube,BACK)];meshes[1].visual.face_colors=np.c_[PALETTE[kind],np.ones(len(kind))];m=trimesh.util.concatenate(meshes);m.vertices=(m.vertices-origin)@Q-center;im,_=render(m,scene(m.vertices,m.faces),('side',[0,0,1],[1,0,0],[0,1,0]),width,600);extent=(center[0]-width/2,center[0]+width/2,center[1]-width/2,center[1]+width/2);ax.imshow(im,extent=extent)
  # Real measured wall shown as an explicitly disclosed X-ray outline, never a fake visible surface.
  w=trimesh.Trimesh(positions['wall'],wall['F'],process=False);edges=w.edges_unique;ax.add_collection(LineCollection(w.vertices[edges][:,:,:2],colors=BLUE,alpha=.22,linewidths=.22));ax.set_title('公制侧视｜蓝色原始侧壁透视线\n实测线可能被候选包住；不是可见性证明',fontsize=11)
 else:
  colors=dict(head=GREEN,tube=BACK,wall=BLUE,hero='#aaaaaa',GT=GT)
  for key in [k for k in ['hero','GT','head','tube','wall'] if k in objects]:
   m=objects[key];mesh=trimesh.Trimesh(positions[key],m.get('F_solid',m['F']),process=False);segments,faces=trimesh.intersections.mesh_plane(mesh,[0,0,1],[0,0,0],return_faces=True)
   if len(segments):ax.add_collection(LineCollection(segments[:,:,:2],colors=PALETTE[kind[faces]] if key=='tube' else colors[key],linewidths=1.6 if key in ['tube','head'] else .9,linestyles='dotted' if key=='GT' else 'solid'))
  C=(np.array(proposal['control_mm'])-origin)@Q;ax.plot(C[:,0],C[:,1],'-o',color='#555555',lw=.7,ms=2);ax.set_title('过实测首截面的真实网格剖面\n紫点线 GT＝021统一摆位，朝向未定',fontsize=11);ax.grid(alpha=.15)
 if join is not None:
  seg=(np.array(join['intersection_segments_mm'])-origin)@Q;ax.add_collection(LineCollection(seg[:,:,:2],colors='#171717',linewidths=1.2,linestyles='dashed' if section else 'solid'))
 ax.set_xlim(center[0]-width/2,center[0]+width/2);ax.set_ylim(center[1]-width/2,center[1]+width/2);ax.set_aspect('equal');ax.set_xlabel('横向 / mm');ax.set_ylabel('沿候选中心轴 / mm');ax.tick_params(labelsize=8)
 return dict(origin_mm=origin,basis=Q,width_mm=width,common_coordinates=True,join='actual Boolean mixed-operand intersection edges; projected in both panels (dashed in section)',GT_pose='unchanged 021 baseline display pose, never translated to stalk or lowest point')

def main(run):
 verify_prediction(run);cfg=read(run/'CONFIG.json');out=TASK22/'figures';out.mkdir(exist_ok=True);manifest=[]
 for case in CASES:
  f=run/case['id'];r=read(f/'prediction/RESULT.json');best=next(c for c in r['candidates'] if c['name']==r['best_candidate']);cd=f/'prediction'/best['name'];body=dict(np.load(f/'HEAD.npz'));tube=dict(np.load(cd/'TUBE.npz'));hero=dict(np.load(f/'AB_SURFACE.npz'));mask=np.load(cd/'WALL_MAPPING.npz')['mask'];wall=dict(V=hero['V'],F=hero['F'][mask]);kind=np.load(cd/'TUBE_CLASSES.npz')['kind'];gt=dict(np.load(f/'evaluation/GT_DISPLAY.npz'));views=load_fit(f,cfg)['views'];metrics=read(cd/'FIT_VISIBILITY.json');first=max(metrics,key=lambda a:a['visible_foreground_N']);rest=[m for m in metrics if m['frame']!=first['frame']];nonparent=[m for m in rest if not m['is_HERO_parent']];second=max(nonparent or rest,key=lambda a:(a['min_HERO_angle_deg'],a['background_N']));chosen=[first,second];fig,ax=plt.subplots(2,3,figsize=(20,12));fig.suptitle(case['id']+'｜冻结头部 + HERO 侧壁：一次粗估计',fontsize=22,fontweight='bold',y=.976);fig.text(.5,.938,'正式结果保留原头部；彩色管体仅为被检验的未采纳候选。两张实拍来自 FIT，未用 GT 摆放实拍投影。',ha='center',fontsize=12);records=[]
  for i,row in enumerate(chosen):
   v=next(v for v in views if v['frame']['case']+'/'+v['frame']['id']==row['frame']);records.append(draw_frame(ax[i,0],ax[i,1],v,tube,body,kind,row))
  diag=diagram(ax[0,2],body,tube,wall,hero,kind,best['proposal'],best['join'],gt);diagram(ax[1,2],body,tube,wall,hero,kind,best['proposal'],best['join'],gt,True)
  handles=[Patch(color=GREEN,label='冻结头部 / 正式结果'),Patch(color=BLUE,label='实测侧壁/近壁面'),Patch(color=BACK,label='推断背侧'),Patch(color=ROOTCOLOR,label='推断连接'),Patch(color=RED,label='已知背景越界'),Patch(color='#171717',label='实际头管交线')];fig.legend(handles=handles,loc='lower center',bbox_to_anchor=(.5,.052),ncol=6,fontsize=10,frameon=False);fig.text(.5,.032,f"原生侧壁支持 {best['native']['supported_fraction']:.1%}；深度 |残差| 中位数/P95 {best['native']['depth_abs_median_mm']:.2f}/{best['native']['depth_abs_P95_mm']:.2f} mm；几何有效但观测反证，未确认柄宽与根部前后。",ha='center',fontsize=11);fig.text(.5,.012,'侧视/剖面共用毫米坐标与范围；基底证据弱，本轮不强制触底。灰虚线=被头部或Ring遮住的候选投影；青线=原前景代理。',ha='center',fontsize=10,color='#555555');fig.subplots_adjust(left=.025,right=.99,bottom=.12,top=.89,wspace=.16,hspace=.27);p=out/(case['id']+'_EVIDENCE.png');fig.savefig(p,dpi=150);plt.close(fig);save(out/(case['id']+'_VIEWS.json'),dict(case=case['id'],selection='first maximum visible candidate foreground; second maximum HERO angular separation among other non-parent FIT frames; FIT-only display selection, not candidate selection',frames=records,diagram=diag));manifest.append(dict(path=str(p.relative_to(TASK22)),sha256=sha(p)))
  for s in read(f/'SOURCES.json'):
   native=dict(np.load(f/(s['label']+'_NATIVE.npz')));export(f/'delivery'/('original_HERO_'+s['label']+'.ply'),native,np.tile(COLORS[0 if s['label']=='A' else 1],(len(native['F']),1)))
  for c in r['candidates']:
   if c['geometry']['valid']:continue
   d=f/'prediction'/c['name'];t=dict(np.load(d/'TUBE.npz'));k=np.load(d/'TUBE_CLASSES.npz')['kind'];wm=np.load(d/'WALL_MAPPING.npz')['mask'];w=dict(V=hero['V'],F=hero['F'][wm]);fig,axes=plt.subplots(1,2,figsize=(12,7));diagram(axes[0],body,t,w,hero,k,c['proposal'],None,gt);diagram(axes[1],body,t,w,hero,k,c['proposal'],None,gt,True);fig.suptitle(case['id']+' '+c['name']+'｜几何筛选失败，单独保留',fontsize=17);fig.text(.5,.025,f"最大曲率×半径={c['proposal']['max_curvature_times_radius']:.2f} ≥0.8；管体真实自交={c['geometry']['tube_intersection']['intersections']}。未执行并集；不是已验证实体柄。",ha='center',fontsize=10);fig.tight_layout(rect=(0,.05,1,.94));p=out/(case['id']+'_GEOMETRY_FAILURE.png');fig.savefig(p,dpi=150);plt.close(fig);manifest.append(dict(path=str(p.relative_to(TASK22)),sha256=sha(p)))
 for r in manifest:
  with Image.open(TASK22/r['path']) as im:im.load();assert min(im.size)>500
 save(out/'MANIFEST.json',manifest);verify_prediction(run)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,default=TASK22/'run');main(p.parse_args().run)
