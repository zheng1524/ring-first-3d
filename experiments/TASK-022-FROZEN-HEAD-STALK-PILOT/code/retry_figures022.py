"""Show unexplained original HERO first; the rejected tube is explicitly diagnostic."""
from common022 import *
from figures022 import draw_frame,diagram,actual_mesh,render,GREEN,BLUE
from fit019 import load_fit
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from PIL import Image
import cv2,argparse

def residual_frame(ax,v,surface,allmask,selected):
 f=v['frame'];K=np.array(f['K']);C=np.array(f['C']);rgb=cv2.imread(f['RGB'])[:,:,::-1]/255.;H,W=v['labels'].shape;yy,xx=np.mgrid[:H,:W];uv=np.c_[xx.ravel(),yy.ravel()];z,fi,_=geo.cast(scene(surface['V'],surface['F']),uv,K,C);valid=np.isfinite(z)&(z<v['ring']['z'].ravel()-.01);ind=np.flatnonzero(valid);res=np.zeros(H*W,bool);sel=res.copy();res[ind]=allmask[fi[ind]];sel[ind]=selected[fi[ind]];res=res.reshape(H,W);sel=sel.reshape(H,W);im=rgb.copy();im[res]=.35*im[res]+.65*np.array([.22,.73,.91]);im[sel]=.25*im[sel]+.75*np.array([.06,.36,.78]);ax.images[0].set_data(im);ax.set_title(ax.get_title().replace('原始 FIT','真实 FIT + 原HERO残差')+'\n浅蓝=全部未解释；深蓝=当前局部片',fontsize=10)
 return dict(raw_RGB_sha256=sha(f['RGB']),visible_unexplained_HERO_px=int(res.sum()),visible_selected_patch_px=int(sel.sum()),projection='original frozen AB first-hit ahead of Ring; not hallucinated stem labels')

def residual_diagram(ax,body,surface,allmask,selected,p):
 axis=np.array(p['axis']);right=np.array(p['initial_section_axis']);right-=axis*(right@axis);right/=np.linalg.norm(right);Q=np.c_[right,axis,np.cross(right,axis)];origin=np.array(p['control_mm'])[1];points=np.concatenate([body['V'],surface['V']]);P=(points-origin)@Q;center=(P.min(0)+P.max(0))/2;width=float(np.ptp(P,axis=0).max()*1.18);head=actual_mesh(body,GREEN);hero=trimesh.Trimesh(surface['V'],surface['F'],process=False);colors=np.tile([175,175,175,255],(len(surface['F']),1));colors[allmask]=[56,186,232,255];colors[selected]=[16,93,199,255];hero.visual.face_colors=colors;images=[]
 for m in [head,hero]:
  m.vertices=(m.vertices-origin)@Q-center;images.append(render(m,scene(m.vertices,m.faces),('residual',[0,0,1],[1,0,0],[0,1,0]),width,600)[0])
 a,b=images;visible=np.any(b<.995,axis=2);im=a*.25+.75;im[visible]=.85*b[visible]+.15*im[visible];ax.imshow(im,extent=(center[0]-width/2,center[0]+width/2,center[1]-width/2,center[1]+width/2));ax.set_xlabel('横向 / mm');ax.set_ylabel('沿局部轴 / mm');ax.set_title('先看头部无法解释的真实 HERO\n灰=已解释；蓝=残差；绿头部半透明示意',fontsize=11);ax.set_aspect('equal');return dict(origin_mm=origin,basis=Q,viewport_width_mm=width,transparent_head_diagram=True)

def main(run):
 verify_prediction(run);out=TASK22/'retry/figures';out.mkdir(exist_ok=True);cfg=read(run/'CONFIG.json');manifest=[]
 for case in CASES:
  f=run/case['id'];res=read(f/'prediction/RESULT.json');primary=res['candidates'][0];cd=f/'prediction'/primary['name'];body=dict(np.load(f/'HEAD.npz'));surface=dict(np.load(f/'AB_SURFACE.npz'));allmask=np.load(f/'prediction/ALL_RESIDUAL.npz')['mask'];selected=np.load(cd/'WALL_MAPPING.npz')['mask'];wall=dict(V=surface['V'],F=surface['F'][selected]);tube=dict(np.load(cd/'TUBE.npz'));kind=np.load(cd/'TUBE_CLASSES.npz')['kind'];gt=dict(np.load(f/'evaluation/GT_DISPLAY.npz'));views=load_fit(f,cfg)['views'];metrics=read(cd/'FIT_VISIBILITY.json');sources=read(f/'SOURCES.json');bestsource=max(primary['increment']['sources'],key=lambda r:r['new_explained_area_mm2'])['source'];s=next(s for s in sources if s['label']==bestsource);first=next(m for m in metrics if m['frame']==s['video']+'/raw_%06d'%s['target_raw']);head=np.array(primary['proposal']['head_center_mm']);a=np.array(first['camera_center_mm'])-head;a/=np.linalg.norm(a);rest=[m for m in metrics if m['frame']!=first['frame'] and not m['is_HERO_parent']];angle=lambda m:float(np.degrees(np.arccos(np.clip(a@((np.array(m['camera_center_mm'])-head)/np.linalg.norm(np.array(m['camera_center_mm'])-head)),-1,1))));second=max(rest,key=angle);chosen=[first,second];fig,axes=plt.subplots(2,3,figsize=(20,12));fig.suptitle(case['id']+'｜修正重试：只解释头部外的局部 HERO 残差',fontsize=22,y=.976,fontweight='bold');fig.text(.5,.938,'左：实测残差位置；中：一次粗估计带来的解释与反证；右：真实曲面与失败截面。正式结果仍为冻结头部。',ha='center',fontsize=12);records=[]
  for i,row in enumerate(chosen):
   v=next(v for v in views if v['frame']['case']+'/'+v['frame']['id']==row['frame']);rec=draw_frame(axes[i,0],axes[i,1],v,tube,body,kind,row);rec['residual']=residual_frame(axes[i,0],v,surface,allmask,selected);records.append(rec)
  dg=residual_diagram(axes[0,2],body,surface,allmask,selected,primary['proposal']);diagram(axes[1,2],body,tube,wall,surface,kind,primary['proposal'],primary['join'],gt,True);axes[1,2].set_title('未通过的截面估计｜仅诊断，不是柄实体\n无有效并集，外露长度 NOT_EVALUABLE',fontsize=11)
  fig.legend(handles=[Patch(color=GREEN,label='冻结头部'),Patch(color='#afafaf',label='头部已解释HERO'),Patch(color='#38bae8',label='全部未解释HERO'),Patch(color='#105dc7',label='优先局部片'),Patch(color='#c086cc',label='推断背侧'),Patch(color='#e7a336',label='推断根部'),Patch(color='#eb3445',label='已知背景反证')],loc='lower center',bbox_to_anchor=(.5,.054),ncol=7,frameon=False,fontsize=10)
  inc=primary['increment'];fig.text(.5,.033,f"当前片 {primary['wall_area_mm2']:.2f} mm²；原生新解释 {inc['new_explained_area_mm2']:.2f} mm²；整体未通过。复用旧留出作回归，不是新增独立盲测。",ha='center',fontsize=11);fig.text(.5,.013,f"互补帧与首帧夹角 {angle(second):.1f}°；本图按拟合前残差优先级展示 {primary['name']}。同毫米坐标；右两格各自范围已标轴；GT点线使用旧统一摆位，仅参照。",ha='center',fontsize=10);fig.subplots_adjust(left=.025,right=.99,top=.89,bottom=.12,wspace=.16,hspace=.27);path=out/(case['id']+'_CORRECTED.png');fig.savefig(path,dpi=150);plt.close(fig);save(out/(case['id']+'_VIEWS.json'),dict(primary=primary['name'],selection='largest residual excess region before fitting; source with greatest native gain; complementary non-parent FIT maximum angular separation from first',frames=records,residual_diagram=dg,prediction_selection_unchanged=True));manifest.append(dict(path=str(path.relative_to(TASK22)),sha256=sha(path)))
  # Every other estimated region remains reviewable, including the broad second Ip103 fit.
  for c in res['candidates'][1:]:
   d=f/'prediction'/c['name'];t=dict(np.load(d/'TUBE.npz'));k=np.load(d/'TUBE_CLASSES.npz')['kind'];mask=np.load(d/'WALL_MAPPING.npz')['mask'];w=dict(V=surface['V'],F=surface['F'][mask]);fig,ax=plt.subplots(1,2,figsize=(12,7));residual_diagram(ax[0],body,surface,allmask,mask,c['proposal']);diagram(ax[1],body,t,w,surface,k,c['proposal'],c['join'],gt,True);fig.suptitle(case['id']+' '+c['name']+'｜次要残差候选失败保留',fontsize=16);fig.subplots_adjust(bottom=.16,top=.85,wspace=.25);fig.text(.5,.035,'新增少量深度解释不能抵消背景越界、截面退化与根部不确定；未生成正式并集。',ha='center',fontsize=10);p=out/(case['id']+'_'+c['name']+'_REJECTED.png');fig.savefig(p,dpi=150);plt.close(fig);manifest.append(dict(path=str(p.relative_to(TASK22)),sha256=sha(p)))
 for m in manifest:
  with Image.open(TASK22/m['path']) as im:im.load()
 save(out/'MANIFEST.json',manifest);verify_prediction(run)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,default=TASK22/'retry/run');main(p.parse_args().run)
