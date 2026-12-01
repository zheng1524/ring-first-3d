"""One-page paired mesh views and one decisive real Ip20 holdout image."""
from pilot020 import *
from evaluate019 import held_views
from figures019 import render,VIEWS,blend,load_mesh,OLD as RENDERER
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import cv2
GREEN=np.array([63,154,127,255]);OLD_COLOR=np.array([100,128,168,255]);PURPLE=np.array([151,112,187,255])

def page(run):
 out=run.parent/'figures';out.mkdir(exist_ok=True);fig,axes=plt.subplots(4,8,figsize=(32,18));fig.subplots_adjust(left=.075,right=.995,bottom=.09,top=.88,wspace=.025,hspace=.20);manifest=[]
 views=[VIEWS[0],VIEWS[3]];titles=['冻结 HERO / 释放原面','019 头部 / 同色释放面','取消触底头部 / 同色释放面','同侧 GT / 新头部淡色参照']
 for r,case in enumerate(CASES):
  folder=run/case;d=folder/'delivery';meshes=dict(hero=load_mesh(d/'hero_released_faces.ply'),old=load_mesh(d/'old_head.ply',OLD_COLOR),new=load_mesh(d/'new_head.ply',GREEN));gtpath=d/'gt_same_side.ply'
  if gtpath.exists():meshes['gt']=load_mesh(gtpath,PURPLE)
  R=np.load(OLDTASK/'run'/case/'SOURCE_CAMERAS.npz')['C'][0,:3,:3];allV=np.concatenate([m.vertices@R for m in meshes.values()]);center=(allV.min(0)+allV.max(0))/2;width=float(np.ptp(allV,axis=0).max()*1.2)
  rendered={};checks={}
  for key,m in meshes.items():
   obj=m.copy();obj.vertices=obj.vertices@R-center;sc=scene(obj.vertices,obj.faces);results=[render(obj,sc,v,width,550) for v in views];rendered[key]=[q[0] for q in results];checks[key]=[q[1] for q in results]
  rel=read(folder/'evaluation/RELEASE.json');check=read(folder/'prediction/CHECK.json');scale=max(s for s in [.1,.2,.5,1,2,5,10,20] if s<width*.2)
  # Plane indicator is a finite circle lying exactly on the retained original plane.
  plane=np.asarray(read(OLDTASK/'run'/case/'prediction/BASE.json')['plane']);anchor=meshes['old'].centroid.copy();anchor-=plane[:3]*(anchor@plane[:3]+plane[3]);B=plane_basis(plane[:3]);theta=np.linspace(0,2*np.pi,101);circle=(anchor+.18*width*(np.cos(theta)[:,None]*B[:,0]+np.sin(theta)[:,None]*B[:,1]))@R-center
  for group,key in enumerate(['hero','old','new','gt']):
   for v,view in enumerate(views):
    ax=axes[r,group*2+v]
    if key=='gt' and 'gt' not in rendered:
     ax.text(.5,.5,'GT 朝向未定\n无可靠几何底面\n不强行摆位',ha='center',va='center',transform=ax.transAxes,fontsize=15,color='#64748b');ax.axis('off');continue
    im=rendered[key][v].copy()
    if key in ['old','new']:
     hero=rendered['hero'][v];magenta=(hero[:,:,0]>2*hero[:,:,1])&(hero[:,:,2]>1.5*hero[:,:,1]);im[magenta]=.1*im[magenta]+.9*hero[magenta]
    elif key=='gt':im=blend(im,rendered['new'][v],.75,.25)
    ax.imshow(im,extent=(-width/2,width/2,-width/2,width/2));ax.plot(circle@np.asarray(view[2]),circle@np.asarray(view[3]),color='#89939e',linestyle='--',lw=.7,alpha=.8);ax.set_xlim(-width/2,width/2);ax.set_ylim(-width/2,width/2);ax.axis('off')
    if r==0:ax.set_title(titles[group]+'\n'+view[0],fontsize=13,pad=12)
    else:ax.set_title(view[0],fontsize=10,color='#64748b')
    x=-.44*width;y=-.43*width;ax.plot([x,x+scale],[y,y],c='#334155',lw=2);ax.text(x+scale/2,y+.025*width,f'{scale:g} mm',fontsize=9,ha='center')
  axes[r,0].text(-.08,.5,case+'\n释放 '+f'{rel["released_area_mm2"]:.3f} mm²'+'\n新头部离底 '+f'{check["bottom_gap_mm"]:.2f} mm',ha='right',va='center',transform=axes[r,0].transAxes,fontsize=13,fontweight='bold')
  manifest.append(dict(case=case,rotation_common_to_A=R,center_A_mm=center,width_mm=width,mm_per_pixel=width/550,views=views,shared_viewport=True,meshes={key:dict(vertices_N=len(m.vertices),faces_N=len(m.faces)) for key,m in meshes.items()},render_checks=checks,plane_indicator='finite dashed circle exactly in frozen 019 base plane; does not shift data',GT_pose='supplied fixed same-side transform; not moved to new head bottom' if gtpath.exists() else 'ORIENTATION_UNDETERMINED'))
 fig.suptitle('TASK-020｜只取消头部强制触底：四例原位、同尺度前后对照',fontsize=27,fontweight='bold',y=.97)
 fig.text(.53,.93,'每例沿 A 相机前视 / 右视；该例全部对象共用中心与毫米/像素，GT 保持审计包给定场景位置',ha='center',fontsize=16)
 fig.text(.53,.055,'蓝/橙：A/B 曲面；洋红：旧包住、新释放的原始 HERO 面（同一颜色叠加在两臂）；蓝灰：019头部；绿：新头部；紫：GT。',ha='center',fontsize=14)
 fig.text(.53,.029,'洋红整面用于定位，面积按面内积分计算。灰虚线位于原冻结基底。不同病例独立定视野；GT 是辅助形状摆位，非已知内镜绝对位姿。',ha='center',fontsize=13,color='#64748b')
 path=out/'FOUR_CASE_COMPARISON.png';fig.savefig(path,dpi=150);plt.close(fig);save(out/'CAMERAS.json',dict(renderer=str(RENDERER),renderer_sha256=sha(RENDERER),cases=manifest));return path

def real_frame(run):
 case='Ip20_R10_005';folder=run/case;views=held_views(OLDTASK/'run'/case);h=read(folder/'evaluation/HOLDOUT.json');pairs=list(zip(h['OLD']['frames'],h['NEW']['frames']))
 a,b=max(pairs,key=lambda ab:(abs(ab[0]['background_outside_N']-ab[1]['background_outside_N'])+abs(ab[0]['covered_foreground_N']-ab[1]['covered_foreground_N']))/ab[0]['foreground_N'])
 v=next(v for v in views if v['frame']['case']+'/'+v['frame']['id']==a['frame']);f=v['frame'];rgb=cv2.imread(f['RGB'])[:,:,::-1];labels=v['labels'];K=np.array(f['K']);C=np.array(f['C']);known=~v['unknown'];fg=(labels==1)&known;bg=(labels==0)&known
 visible={};images=[rgb/255.]
 for key,name in [('OLD','old_head'),('NEW','new_head')]:
  m=load_mesh(folder/'delivery'/(name+'.ply'));r=ray_map(m.vertices,m.faces,K,C,labels.shape);vis=r['valid']&(r['z']<v['ring']['z']-.01);visible[key]=vis;im=rgb.astype(float)/255;im[vis]=.65*im[vis]+.35*GREEN[:3]/255;im[vis&bg]=.2*im[vis&bg]+.8*np.array([1.,.1,.1]);images.append(im)
 lost=visible['OLD']&~visible['NEW']&fg;gained=~visible['OLD']&visible['NEW']&fg;removedbg=visible['OLD']&~visible['NEW']&bg;addedbg=~visible['OLD']&visible['NEW']&bg
 im=rgb.astype(float)/255;im[removedbg]=.2*im[removedbg]+.8*np.array([.3,.9,.2]);im[lost]=.15*im[lost]+.85*np.array([.9,.1,.6]);im[gained]=.2*im[gained]+.8*np.array([.15,.5,1.]);im[addedbg]=[1.,.1,.1];images.append(im)
 domain=(labels>0)|visible['OLD']|visible['NEW'];y,x=np.nonzero(domain);box=[max(0,x.min()-18),min(labels.shape[1],x.max()+18),max(0,y.min()-18),min(labels.shape[0],y.max()+18)]
 fig,axes=plt.subplots(1,4,figsize=(22,7));fig.subplots_adjust(left=.015,right=.99,bottom=.18,top=.81,wspace=.04)
 titles=['原始实拍 RGB',f'019：前景 {a["covered_foreground_N"]}/{a["foreground_N"]}\n背景越界 {a["background_outside_N"]} px',f'新头部：前景 {b["covered_foreground_N"]}/{b["foreground_N"]}\n背景越界 {b["background_outside_N"]} px','逐像素变化：绿=消除背景越界\n洋红=损失前景；蓝=新增前景']
 for i,(ax,im,title) in enumerate(zip(axes,images,titles)):
  ax.imshow(im);ax.set_xlim(box[:2]);ax.set_ylim(box[3],box[2]);ax.axis('off');ax.set_title(title,fontsize=13)
  if i:
   ax.contour(fg,levels=[.5],colors=['#53e4e0'],linewidths=.7);ax.contour(v['ring']['valid'],levels=[.5],colors=['#f7ca62'],linewidths=.7)
 fig.suptitle('Ip20 / 005｜真实留出 '+f['id']+'：背景改善与前景代价',fontsize=22,fontweight='bold')
 fig.text(.5,.105,f'本帧消除背景越界 {removedbg.sum()} px；新增背景越界 {addedbg.sum()} px；损失已知前景 {lost.sum()} px；新增已知前景 {gained.sum()} px。',ha='center',fontsize=14)
 fig.text(.5,.052,'同一真实相机、Ring 遮挡与未知带。青线=已知前景边界，黄线=Ring投影；无 GT 相机投影。冻结后只按变化量选择展示帧。',ha='center',fontsize=12,color='#64748b')
 path=run.parent/'figures/IP20_REAL_FRAME.png';fig.savefig(path,dpi=160);plt.close(fig)
 save(run.parent/'figures/IP20_REAL_FRAME.json',dict(frame=f,RGB_sha256=sha(f['RGB']),crop=box,OLD=a,NEW=b,lost_foreground_N=int(lost.sum()),gained_foreground_N=int(gained.sum()),removed_background_N=int(removedbg.sum()),added_background_N=int(addedbg.sum()),selection='among two true heldout frames, maximum (absolute background change + absolute foreground count change)/known_foreground; after freeze, display only',GT_projected=False));return path

def main(run):
 verify_frozen(run);paths=[page(run),real_frame(run)];save(run.parent/'figures/MANIFEST.json',{p.name:sha(p) for p in paths});verify_frozen(run);print('ONE_PAGE_AND_REAL_FRAME_READY',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,default=TASK20/'run');main(p.parse_args().run)
