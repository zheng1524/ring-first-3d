"""One real five-case overview plus the single most contradicted local detail."""
from geometry018 import *
import argparse,cv2
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle
FONT='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
plt.rcParams['font.family']=FontProperties(fname=FONT).get_name();plt.rcParams['axes.unicode_minus']=False
TASK=Path(__file__).resolve().parents[1]
LABELS={'Ip88_R10':'Ip 8.8 mm · R10','Ip20_R10_005':'Ip 20.0 mm · R10 / 005','Is48_R5':'Is 4.8 mm · R5','IIa45_R10':'IIa 4.5 mm · R10','Ip103_R5':'Ip 10.3 mm · R5'}

def bounds(mask,pad=12):
    y,x=np.nonzero(mask)
    if not len(x):return (0,mask.shape[1],0,mask.shape[0])
    return max(0,x.min()-pad),min(mask.shape[1],x.max()+pad),max(0,y.min()-pad),min(mask.shape[0],y.max()+pad)

def contour(ax,mask,color,lw=.7,ls='solid'):
    if mask.any() and not mask.all():ax.contour(mask,levels=[.5],colors=[color],linewidths=lw,linestyles=ls)

def project_colors(mesh,frame,cad,shape):
    K,C=np.asarray(frame['K']),np.asarray(frame['C']);r=ray_map(mesh['V'],mesh['F'],K,C,shape);ring=ray_map(cad['V'],cad['F'],K,C,shape)
    visible=r['valid']&(r['z']<ring['z']-.01);face=np.maximum(r['face'],0)
    normals=trimesh.Trimesh(mesh['V'],mesh['F'],process=False).face_normals
    shade=.48+.52*np.abs(normals@C[:3,2]);color=COLORS[mesh['face_source'][:]%2,:3]/255.
    img=np.ones((*shape,3))*.96;img[ring['valid']]=.22
    img[visible]=color[face[visible]]*shade[face[visible],None]
    return img,visible,ring,r

def main(run):
    cfg=read(run/'CONFIG.json');summary=read(run/'SUMMARY.json');lookup={r['case']:r for r in summary}
    critical=max(summary,key=lambda r:r.get('STITCH_FIRST_holdout_contradicted_area_mm2',-1))['case']
    fig=plt.figure(figsize=(18,24),facecolor='white');gs=fig.add_gridspec(6,4,height_ratios=[1,1,1,1,1,1.18],hspace=.32,wspace=.055)
    fig.subplots_adjust(top=.935,bottom=.08,left=.045,right=.985)
    fig.suptitle('TASK-018｜五枚真实息肉的 HERO 可见曲面：新增区域可检查，错层与越界仍需保留',fontsize=19,fontweight='bold',y=.995)
    fig.text(.075,.973,'蓝 = 主参考 A；橙 = 来源 B；灰 = Ring；紫 = 冻结 P1；绿 = 真实观测轮廓；红 = 已知背景越界。各实体独立公制坐标。',fontsize=11)
    provenance=[];zoom_info=None
    for row,case in enumerate(cfg['cases']):
        folder=run/case['id'];sel=read(folder/'SELECTION.json');srcB=read(folder/'B_SOURCE.json')['meta'];frames=read(folder/'FRAMES.json')
        frame=next(f for f in frames if f['case']==srcB['case'] and int(f['id'].split('_')[-1])==srcB['raw_target'])
        rgb=cv2.imread(frame['RGB'])[:,:,::-1];labels=cv2.imread(frame['Mask'],0);shape=labels.shape
        mesh=dict(np.load(folder/'prediction/STITCH_FIRST_surface.npz'));p1=dict(np.load(folder/'P1.npz'));cad=dict(np.load(folder/read(folder/'CAD_INDEX.json')[frame['case']]))
        image,vis,ring,r=project_colors(mesh,frame,cad,shape);p1r=ray_map(p1['V'],p1['F'],np.array(frame['K']),np.array(frame['C']),shape);p1vis=p1r['valid']&(p1r['z']<ring['z']-.01)
        box=bounds((labels>0)|vis|p1vis)
        overlay=image.copy();overlay[p1vis]=.72*overlay[p1vis]+.28*np.array([.75,.60,.80])
        axes=[fig.add_subplot(gs[row,c]) for c in range(4)]
        for ax,img in zip(axes[:3],[rgb,image,overlay]):ax.imshow(img);ax.set_xlim(box[:2]);ax.set_ylim(box[3],box[2]);ax.axis('off')
        contour(axes[2],p1vis,'#a348b4',.8)
        axes[0].set_title(LABELS[case['id']]+'\n真实 FIT '+frame['case'][-3:]+'/'+frame['id'],fontsize=10.5)
        axes[1].set_title('先拼接开放曲面 · 来源着色\n同一 FIT 相机 / 同尺度',fontsize=10.5)
        axes[2].set_title('同坐标叠加 28% 透明 P1\n形态参照，不是 GT',fontsize=10.5)
        # A metric bar at the P1 center depth; camera remains frozen.
        center=p1['V'].mean(0);_,z=project(center[None],np.array(frame['K']),np.array(frame['C']));length=float(frame['K'][0][0]/z[0]);x0=box[0]+9;y0=box[3]-9
        axes[1].plot([x0,x0+length],[y0,y0],color='black',lw=2);axes[1].text(x0,y0-3,'1 mm @主体中心',fontsize=8,color='black')
        views=read(folder/'evaluation/VIEWS.json');framerows=[]
        for v in views:
            d=np.load(folder/'evaluation'/(v['framekey']+'_MAPS.npz'));ex=d['STITCH_FIRST_visible']&(d['labels']==0)&~d['unknown'];unique=ex&(d['STITCH_FIRST_region']==1)
            framerows.append((int(unique.sum()) if case['id']==critical else int(ex.sum()),v))
        held=max(framerows,key=lambda x:(x[0],x[1]['framekey']))[1];d=dict(np.load(folder/'evaluation'/(held['framekey']+'_MAPS.npz')))
        hrgb=cv2.imread(held['RGB'])[:,:,::-1];himg=hrgb.astype(float)/255;hv=d['STITCH_FIRST_visible'];owner=d['STITCH_FIRST_owner'];ex=hv&(d['labels']==0)&~d['unknown'];color=COLORS[np.maximum(owner,0)%2,:3]/255
        himg[hv]=.55*himg[hv]+.45*color[hv];himg[ex]=.2*himg[ex]+.8*np.array([1.,.1,.1])
        ax=axes[3];ax.imshow(himg);hbox=bounds((d['labels']>0)|hv|d['P1_visible']);ax.set_xlim(hbox[:2]);ax.set_ylim(hbox[3],hbox[2]);ax.axis('off');contour(ax,d['labels']==1,'#59e86d',.8);contour(ax,d['P1_visible'],'#d163d5',.7,'dashed')
        ax.set_title('真实留出 '+held['frame'].split('_single_refY_')[-1]+f"\n已知背景越界 {int(ex.sum())} px（本帧）",fontsize=10.5)
        rr=lookup[case['id']];axes[1].text(.02,-.08,f"未拟合错层：{rr['RAW_seam_MAE_mm']:.3f} → {rr['STITCH_FIRST_seam_MAE_mm']:.3f} mm",transform=axes[1].transAxes,fontsize=9)
        axes[2].text(.02,-.08,f"新增前景相容面积 {rr['STITCH_FIRST_holdout_supported_no_negative_area_mm2']:.2f} mm²",transform=axes[2].transAxes,fontsize=9)
        if case['id']==critical:
            target=ex&(d['STITCH_FIRST_region']==1)
            # Largest contradictory connected image component; no geometry is changed.
            count,cc,stats,cent=cv2.connectedComponentsWithStats(target.astype(np.uint8))
            if count>1:target=cc==(1+np.argmax(stats[1:,cv2.CC_STAT_AREA]))
            zbox=bounds(target,pad=14);ax.add_patch(Rectangle((zbox[0],zbox[2]),zbox[1]-zbox[0],zbox[3]-zbox[2],fill=False,ec='yellow',lw=1.3))
            zoom_info=(case,held,hrgb,d,zbox)
        provenance.append(dict(case=case['id'],fit_frame=frame['case']+'/'+frame['id'],fit_RGB=frame['RGB'],fit_RGB_sha256=sha(frame['RGB']),held_frame=held['frame'],held_RGB=held['RGB'],held_RGB_sha256=sha(held['RGB']),fit_crop=box,held_crop=hbox,render='frozen camera ray_map first hit + per-video Ring',metric_scale='mm at P1 center depth; no per-route rescale'))
    if zoom_info:
        case,held,rgb,d,box=zoom_info
        for c,name in enumerate(['RGB','RAW','BODY_FIRST','STITCH_FIRST']):
            ax=fig.add_subplot(gs[5,c]);img=rgb.astype(float)/255
            if name!='RGB':
                v=d[name+'_visible'];owner=d[name+'_owner'];ex=v&(d['labels']==0)&~d['unknown'];col=COLORS[np.maximum(owner,0)%2,:3]/255
                img[v]=.5*img[v]+.5*col[v];img[ex]=.15*img[ex]+.85*np.array([1.,.05,.05]);cont=f"越界 {int(ex.sum())} px（全帧）"
            else:cont='真实轮廓不能支持红色区域'
            ax.imshow(img);ax.set_xlim(box[:2]);ax.set_ylim(box[3],box[2]);ax.axis('off');contour(ax,d['labels']==1,'#59e86d',1.1);contour(ax,d['P1_visible'],'#d163d5',.8,'dashed')
            title={'RGB':'原 RGB','RAW':'原始叠加','BODY_FIRST':'分别对准 P1','STITCH_FIRST':'先拼接后对准'}[name]
            ax.set_title('最不可信局部 · '+LABELS[critical]+'\n'+title+'｜'+cont,fontsize=10)
    fig.text(.075,.025,'判读边界：没有可信真实 GT 部署位姿；未评分真实局部深度。新增面积仅表示首交投影与留出轮廓相容，不证明解剖精度。\n全部病例共用校正与选源规则；每源增量 ≤0.15 mm、累计003偏移 ≤0.4 mm、共享平移 ≤0.15 mm。保留开放片、缺失与冲突，不补隐藏表面。',fontsize=11)
    dest=run/'OVERVIEW.png';fig.savefig(dest,dpi=170,bbox_inches='tight');plt.close(fig)
    save(run/'FIGURE_PROVENANCE.json',dict(figure=str(dest),cases=provenance,critical_case=critical,critical_rule='largest heldout-contradicted unique area after frozen prediction; its frame with most unique background pixels, largest component for single zoom',one_overview_one_embedded_zoom=True,no_generated_RGB=True))
    print(dest,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);main(p.parse_args().run)
