"""Exactly two scientific explanatory figures; real arrays, millimeter axes, explicit GT roles."""
from context016 import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from mpl_toolkits.mplot3d.art3d import Poly3DCollection,Line3DCollection
from matplotlib.lines import Line2D
from ring_first_3d.synthetic.raster import ray_map
import cv2

FONT='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
font_manager.fontManager.addfont(FONT)
plt.rcParams.update({'font.family':font_manager.FontProperties(fname=FONT).get_name(),'axes.unicode_minus':False,'font.size':10,'savefig.facecolor':'white'})
BLUE='#2371b5';ORANGE='#e47a18';GRAY='#88939d';RED='#bc3542'

def surface(ax,m,color,alpha=.4,wire=False,faces=None):
    f=m['F'] if faces is None else m['F'][faces]
    if wire:
        edges=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]);edges=np.unique(np.sort(edges,axis=1),axis=0)
        art=Line3DCollection(m['V'][edges],colors=color,linewidths=.35,alpha=alpha,zorder=4)
    else:art=Poly3DCollection(m['V'][f],facecolors=color,edgecolors='none',linewidths=0,alpha=alpha,zorder=1)
    ax.add_collection3d(art)

def axes_mm(ax,meshes,span=None):
    v=np.concatenate([m['V'] for m in meshes]);lo=v.min(0);hi=v.max(0);c=(lo+hi)/2
    span=span or max(hi-lo)*1.12
    for d,fn in enumerate([ax.set_xlim,ax.set_ylim,ax.set_zlim]):fn(c[d]-span/2,c[d]+span/2)
    ax.computed_zorder=False;ax.set_box_aspect([1,1,1]);ax.set_proj_type('ortho');ax.view_init(18,-57)
    ax.set_xlabel('X / mm',labelpad=2);ax.set_ylabel('Y / mm',labelpad=2);ax.set_zlabel('Z / mm',labelpad=2);ax.tick_params(labelsize=8,pad=0)

def figures():
    assert (T/'evidence/PREDICTION_FREEZE.json').exists()
    out=T/'figures';out.mkdir(exist_ok=True);receipt=[]
    fig=plt.figure(figsize=(17,11));fig.suptitle('TASK-016｜实际网格：主体变化、可见短柄与完全遮挡\n蓝：盲搜结果；橙：已知条件目标；灰：初始主体。各叠加比较使用同一毫米坐标，不作 GT 对齐。',fontsize=16,y=.98)
    cases=['BODY_IP88_PLUS','BODY_IP88_MINUS','STALK_IP88_A','STALK_IP88_B','VIRTUAL_IP12']
    titles=['主体外鼓 +0.30 mm：盲搜位移为 0','主体内缩 −0.30 mm：盲搜位移为 0','短柄可见摆位 A：0.251 / 目标 0.477 mm','同一网格旋转 180° 的摆位 B：返回 P1','作者 Ip12 既有摆位：条件初始主体，非端到端']
    for j,(name,title) in enumerate(zip(cases,titles)):
        ax=fig.add_subplot(2,3,j+1,projection='3d');root=T/'controls'/name;p1=dict(np.load(root/'public/P1.npz'));target=dict(np.load(root/'private/TARGET.npz'));p2=dict(np.load(root/'blind/015/P2.npz'));design=read(root/'private/DESIGN.json')
        surface(ax,p1,GRAY,.13);surface(ax,p2,BLUE,.36)
        if name.startswith('BODY_'):
            surface(ax,target,ORANGE,.95,wire=True,faces=np.asarray(design['target_face_mask'],bool));center=design['center_vertex'];ax.scatter(*target['V'][center],color=ORANGE,s=30);ax.scatter(*p1['V'][center],color=BLUE,s=20)
            ax.text2D(.02,.91,'33 个目标顶点；目标区最大误差 0.30 mm\n橙色仅标注设计变化区域，未放大位移',transform=ax.transAxes,fontsize=9)
        else:
            surface(ax,target,ORANGE,.48,wire=True)
            if name.startswith('STALK_'):
                emb=read(Path(design['historical_candidate_dir'])/'EMBEDDING.json');control=np.asarray(emb['generator']['control_mm'])@np.asarray(design['placement']['R']).T
                ax.plot(*control.T,color=ORANGE,lw=3);ax.scatter(*control[0],color=RED,s=28)
                ax.text2D(.02,.91,'橙线：已知生成轴；红点：生成根部\nGT 为历史网格条件目标，解剖身份未证实',transform=ax.transAxes,fontsize=9)
            else:ax.text2D(.02,.91,'整形状 GT 已知；无主体/柄材料分区\n该模型与 Ip8.8 不共享部署坐标',transform=ax.transAxes,fontsize=9)
        axes_mm(ax,[p1,target,p2],span=13 if name!='VIRTUAL_IP12' else None);ax.set_title(title,fontsize=11,pad=8)
        receipt.append(dict(panel=j+1,case=name,P1=str(root/'public/P1.npz'),P2=str(root/'blind/015/P2.npz'),target=str(root/'private/TARGET.npz')))
    ax=fig.add_subplot(2,3,6,projection='3d');r=read(T/'real/replay/6/native_diagnosis/RESULT.json');initial=dict(np.load(Path(read(old(6)/'SOURCE.json')['source_folder'])/'P1.npz'));body=dict(np.load(r['selected']['candidate_path']));hist=next(c for c in r['shortlisted'] if c['id']=='HISTORICAL013_ACCEPTED');hm=dict(np.load(hist['candidate_path']))
    surface(ax,initial,GRAY,.13);surface(ax,body,BLUE,.36);surface(ax,hm,ORANGE,.6,wire=True);axes_mm(ax,[initial,body,hm],13);ax.set_title('真实 Ip8.8：历史候选通过验收，却输在最终选择',fontsize=11,pad=8);ax.text2D(.02,.91,'蓝：015 主体结果；橙：013 历史短宽外伸\n真实部署 GT 位姿未知；橙色不是解剖 GT',transform=ax.transAxes,fontsize=9)
    fig.subplots_adjust(left=.01,right=.99,top=.89,bottom=.04,wspace=.1,hspace=.22);fig.savefig(out/'01_主体与柄_同坐标网格.png',dpi=160);plt.close(fig)
    # Native FIT contours are rebuilt from actual meshes and frozen camera observations.
    fig,axs=plt.subplots(2,2,figsize=(15,10));fig.suptitle('TASK-016｜决定性像素：哪里补回，哪里越界，哪里只有深度能区分',fontsize=16)
    item,data,fit,p0,p1,src,ev,anchors=real(5,native=True);r=read(T/'real/replay/5/native_diagnosis/RESULT.json');rod=dict(np.load(r['selected']['candidate_path']));maps=ev._rebuild(rod)
    for ax,raw in zip(axs[0],['raw_000187','raw_000703']):
        f=next(f for f in fit['frames'] if f['id']==raw);uid=f['case']+'/'+raw;a=maps[uid];rgb=cv2.cvtColor(cv2.imread(f['RGB']),cv2.COLOR_BGR2RGB);rgb=cv2.resize(rgb,(a['target'].shape[1],a['target'].shape[0]));ax.imshow(rgb)
        ax.contour(a['target'],levels=[.5],colors=['#63df75'],linewidths=1.5);ax.contour(ev.base[uid]['predicted'],levels=[.5],colors=[GRAY],linewidths=1.2);ax.contour(a['predicted'],levels=[.5],colors=[ORANGE],linewidths=1.4)
        lr=next(x for x in r['selected']['local']['rows'] if x['id']==uid);ax.set_title('真实 Ip20 / 005 / '+raw+'\n补回 %d px，新增背景 %d px；原生 FIT'%(lr['filled_polyp_px'],lr['new_background_px']),fontsize=11);ax.set_xlabel('像素 x');ax.set_ylabel('像素 y');receipt.append(dict(panel='real20_'+raw,RGB=f['RGB'],RGB_sha256=sha(f['RGB']),candidate=r['selected']['candidate_path'],camera=f['C'],K=f['K'],GT=False))
    item,data,fit,p0,p1,src,ev,anchors=real(6,native=True);r=read(T/'real/replay/6/native_diagnosis/RESULT.json');hist=next(c for c in r['shortlisted'] if c['id']=='HISTORICAL013_ACCEPTED');br={x['id']:x for x in r['selected']['local']['rows']};hr={x['id']:x for x in hist['local']['rows']};uid=max(hr,key=lambda u:br[u]['after_px']-hr[u]['after_px']);f=next(f for f in fit['frames'] if f['case']+'/'+f['id']==uid);bm=ev._rebuild(dict(np.load(r['selected']['candidate_path'])))[uid];hm=ev._rebuild(dict(np.load(hist['candidate_path'])))[uid];ax=axs[1,0];rgb=cv2.cvtColor(cv2.imread(f['RGB']),cv2.COLOR_BGR2RGB);ax.imshow(cv2.resize(rgb,(hm['target'].shape[1],hm['target'].shape[0])));ax.contour(hm['target'],levels=[.5],colors=['#63df75'],linewidths=1.5);ax.contour(bm['predicted'],levels=[.5],colors=[BLUE],linewidths=1.4);ax.contour(hm['predicted'],levels=[.5],colors=[ORANGE],linewidths=1.4);ax.set_title('真实 Ip8.8 / '+f['case'].split('_')[-1]+' / '+f['id']+'\n全 FIT 原生残差：主体 1.733 px；历史候选 1.680 px',fontsize=11);ax.set_xlabel('像素 x');ax.set_ylabel('像素 y');receipt.append(dict(panel='real88_history',RGB=f['RGB'],RGB_sha256=sha(f['RGB']),historical_mesh=hist['candidate_path'],body_mesh=r['selected']['candidate_path'],GT=False))
    root=T/'controls/BODY_IP88_PLUS';m=read(root/'public/SCENE.json');f=next(x for x in m['frames'] if x['role']=='FIT' and x['id']=='raw_000116');p1=dict(np.load(root/'public/P1.npz'));labels=cv2.imread(f['Mask'],0);d=np.load(f['native_depth'])['depth_mm'];rm=ray_map(p1['V'],p1['F'],np.asarray(f['K']),np.asarray(f['C']),labels.shape);delta=np.full(labels.shape,np.nan);ok=(labels==1)&rm['valid'];delta[ok]=d[ok]-rm['z'][ok];ax=axs[1,1];im=ax.imshow(delta,cmap='coolwarm',vmin=-.5,vmax=.5);fig.colorbar(im,ax=ax,fraction=.035,pad=.02,label='观测轴向深度 − P1 首交深度 / mm');ax.contour(labels==1,levels=[.5],colors=['#353535'],linewidths=1);ax.set_title('受控主体 +0.30 mm / 005 / raw_000116\n16 帧 ± 标签完全相同；理想深度可区分，盲搜却均不更新',fontsize=11);ax.set_xlabel('像素 x');ax.set_ylabel('像素 y');receipt.append(dict(panel='synthetic_body_depth',depth=f['native_depth'],depth_sha256=sha(f['native_depth']),GT='known conditional target used for synthesis; not real HERO'))
    fig.legend(handles=[Line2D([0],[0],color='#63df75',label='观测可见标签'),Line2D([0],[0],color=GRAY,label='P1'),Line2D([0],[0],color=BLUE,label='015 主体'),Line2D([0],[0],color=ORANGE,label='柄候选')],loc='lower center',ncol=4,frameon=False);fig.subplots_adjust(top=.88,bottom=.08,hspace=.36,wspace=.2);fig.savefig(out/'02_决定性帧与深度.png',dpi=160);plt.close(fig)
    save(T/'evidence/FIGURE_RECEIPTS.json',dict(new_figures_N=2,real_frames_GT_status='unknown deployment pose; observational fit only',panels=receipt,files={p.name:sha(p) for p in out.glob('*.png')}))
    print('016_FIGURES_DONE',flush=True)

if __name__=='__main__':figures()
