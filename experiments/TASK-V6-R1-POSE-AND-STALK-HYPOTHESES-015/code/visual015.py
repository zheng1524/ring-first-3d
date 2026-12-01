"""Exactly two Chinese scientific figures on actual images and frozen geometry."""
from context015 import *
from hypotheses015 import visibility
from regions014 import windows
from visual014 import overlay,FONT
from ring_first_3d.synthetic.raster import ray_map
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import cv2
plt.rcParams.update({'font.family':'Noto Sans CJK JP','axes.unicode_minus':False})

def figures():
    item,data,fit,p0,p1,receipt,ev,anchors=prepare(2,native=True,write=False);out=folder(2);figdir=T/'figures';figdir.mkdir(exist_ok=True);views={v['id']:v for g in ev.gates for v in g.views};frames={f['case']+'/'+f['id']:f for f in fit['frames']}
    refs=read(T14/'evidence/FIGURE_RECEIPTS.json')[0];uids=[refs['support']['id'],refs['refute']['id']];pose=read(out/'POSE.json');receipts=[]
    fig=plt.figure(figsize=(15,5.2));ax=fig.add_subplot(131,projection='3d');mesh=Poly3DCollection(p1['V'][p1['F']],facecolor='#d8a16d',edgecolor='none',alpha=.35);ax.add_collection3d(mesh)
    extent=[p1['V']]
    colors=['#1f77b4','#c83a8d']
    for uid,color in zip(uids,colors):
        f=frames[uid];cad=fit['video_cads'][f['case']];ax.add_collection3d(Poly3DCollection(cad['V'][cad['F']],facecolor=color,edgecolor='none',alpha=.25));C=f['C'];center=C[:3,3];extent.append(center[None]);ax.scatter(*center,color=color,s=30);d=C[:3,2]*5;ax.quiver(*center,*d,color=color,arrow_length_ratio=.18);ax.text(*center,'视频'+f['case'][-3:],color=color,fontproperties=FONT)
    xyz=np.concatenate(extent);lo=xyz.min(0);hi=xyz.max(0);center=(lo+hi)/2;span=max(hi-lo)*.58
    ax.set_xlim(center[0]-span,center[0]+span);ax.set_ylim(center[1]-span,center[1]+span);ax.set_zlim(center[2]-span,center[2]+span);ax.set_box_aspect((1,1,1));ax.set_xlabel('X / mm');ax.set_ylabel('Y / mm');ax.set_zlabel('Z / mm');ax.view_init(22,-62);ax.set_title('冻结共同坐标｜P1、两套CAD、相机光轴\n变换恰好一次；毫米单位',fontproperties=FONT,fontsize=10)
    for j,uid in enumerate(uids):
        ax=fig.add_subplot(1,3,j+2);f=frames[uid];rgb=cv2.cvtColor(cv2.imread(f['RGB']),cv2.COLOR_BGR2RGB);ax.imshow(rgb);cad=fit['video_cads'][f['case']];r=ray_map(cad['V'],cad['F'],f['K'],f['C'],rgb.shape[:2]);pred=r['valid']&(r['z']>0);ax.contour(pred,levels=[.5],colors=['#19dbf2'],linewidths=.8)
        row=next(x for x in pose['frames'] if x['id']==uid);obs=np.load(row['observed_ring']['path'])['ring_heldout'];ax.scatter(obs[:,0],obs[:,1],s=6,c='#ffd54f');ax.set_title(f"视频 {f['case'][-3:]}｜原帧 {f['source014']['raw_frame']}\nRing弧段中位误差 {row['observed_ring']['median_px']:.2f} px（N={len(obs)}）",fontproperties=FONT,fontsize=10);ax.set_xlabel('原生像素');ax.set_xlim(0,rgb.shape[1]);ax.set_ylim(rgb.shape[0],0)
    fig.suptitle('Ip10.3 / R5 / JOINT｜数值链一致；实景证据仍有覆盖与绕环轴不确定性',fontproperties=FONT,fontsize=13);fig.legend(handles=[Line2D([0],[0],color='#19dbf2',label='固定CAD原生重投影'),Line2D([0],[0],marker='o',color='#ffd54f',lw=0,label='真实图像Ring保留弧段')],loc='lower center',ncol=2,prop=FONT);fig.tight_layout(rect=[0,.08,1,.92]);name='015_相对几何核查.png';fig.savefig(figdir/name,dpi=160);plt.close(fig);receipts.append(dict(path='figures/'+name,frames=uids,coordinate_chain=pose['status'],caption='相机链数值一致；真实Ring弧段支持局部投影，不能单独验证绕环轴旋转。无GT用于该图。'))
    first=read(out/'FIRST.json');local=list(csv.DictReader((out/'IP103_FIXED_WINDOWS.csv').open()));by={(r['candidate'],r['id']):r for r in local};new=[c for c in first['candidates'] if c['arm']=='EXPANDED' and c['status']=='GENERATED'];pool=[c for c in new if c['proposal']['root_hidden_from_support'] and int(by[c['id'],uids[0]]['filled_polyp_px'])>20] or new
    # Frozen-result diagnostic selection only, never used for predictions.
    c=min(pool,key=lambda c:(int(by[c['id'],uids[1]]['new_background_px']),-int(by[c['id'],uids[0]]['filled_polyp_px'])))
    oldpath=oldfolder(2)/'region_01/CONTOUR_01/CANDIDATE.npz';cols=[dict(id='014_VISIBLE_REFUTE',candidate_path=str(oldpath),label='014 可见根短柄',sweep_path=str(oldpath.parent/'SWEEP.npz'),mapping_path=str(oldpath.parent/'MAPPING.json')),dict(c,label='015 扩大根/轴向假设')]
    root=read(oldfolder(2)/'REGIONS.json')['regions'][1];roi=windows(ev,p1,[root]);fig,axes=plt.subplots(2,2,figsize=(11.6,8.4));figure_rows=[]
    for col,cand in enumerate(cols):
        body=dict(np.load(cand['candidate_path']));maps=ev._rebuild(body);tube=dict(np.load(cand['sweep_path']));vis=visibility(ev,p1,body,read(cand['mapping_path']),cand['sweep_path']);vb={r['id']:r for r in vis}
        for j,uid in enumerate(uids):
            r=by[cand['id'],uid];f=frames[uid];v=views[uid];yy,xx=np.where(roi[uid]);extent=(int(np.ptp(xx)+9),int(np.ptp(yy)+9));title=f"{cand['label']}｜视频 {f['case'][-3:]} 原帧 {f['source014']['raw_frame']}\n补回 {r['filled_polyp_px']}｜越界 {r['new_background_px']} px"
            ax=axes[j,col];overlay(ax,f,v,ev.base[uid],maps[uid],roi[uid],extent,root,title)
            tz=ray_map(tube['V'],tube['F'],v['K'],v['C'],v['labels'].shape)['z'];bz=ray_map(p1['V'],p1['F_solid'],v['K'],v['C'],v['labels'].shape)['z'];g=next(g for g in ev.gates if uid in g.ringz);hidden=np.isfinite(tz)&(tz>0)&((bz<tz-.05)|(g.ringz[uid]<tz-.05))&roi[uid];color=np.zeros((*hidden.shape,4));color[hidden]=[.3,.5,1,.25];ax.imshow(color);ax.set_xlim((xx.min()+xx.max())/2-extent[0]/2,(xx.min()+xx.max())/2+extent[0]/2);ax.set_ylim((yy.min()+yy.max())/2+extent[1]/2,(yy.min()+yy.max())/2-extent[1]/2)
            ax.text(.02,.03,f'窗口内被挡投影 {hidden.sum()} px',transform=ax.transAxes,color='white',bbox=dict(facecolor='black',alpha=.55),fontproperties=FONT,fontsize=8);figure_rows.append(dict(r,hidden_window_px=int(hidden.sum()),visibility_full_frame=vb[uid]))
    exp=c['exposure'].get('exposed_stalk_length_mm');result=read(out/'RESULT.json');native=next((r for r in result['shortlisted'] if r['id']==c['id']),None);admission=native['decisive_reason'] if native else '未入围原生验收，仅为冻结诊断候选'
    title=f"Ip10.3｜同一真实帧横向比较；新候选实际外露 {exp:.2f} mm\n遮挡可以解释轮廓相容，不能替代全FIT与物理验收"
    fig.suptitle(title,fontproperties=FONT,fontsize=13);fig.legend(handles=[Line2D([0],[0],color='#ffd54f',label='实测P'),Line2D([0],[0],color='#23d5ed',label='候选可见投影'),Patch(color='#19ef33',label='补回息肉'),Patch(color='#ff1926',label='新增背景'),Patch(color='#6688ff',alpha=.5,label='被主体/Ring遮住')],loc='lower center',ncol=5,prop=FONT);fig.tight_layout(rect=[0,.06,1,.91]);name='015_Ip103候选反证.png';fig.savefig(figdir/name,dpi=170);plt.close(fig)
    caption=f"图2选择冻结诊断候选 {c['id']}，根在其支持帧中被主体遮住={c['proposal']['root_hidden_from_support']}，控制线长 {c['proposal']['length_mm']:.3f} mm、实际外露 {exp:.3f} mm。所有数值来自014原生固定窗口。原生验收状态：{admission}。其实际轴向HERO覆盖状态：{c['direction_overlap']['status']}；该配置HERO为{first['HERO']['status']}，不添加可误导的可信深度曲线。蓝色是该扫掠被挡投影，不能当作可见外轮廓正证据；这不是正式恢复柄。"
    receipts.append(dict(path='figures/'+name,candidate=c['id'],candidate_path=c['candidate_path'],candidate_sha256=sha(c['candidate_path']),rows=figure_rows,caption=caption));save(T/'evidence/FIGURE_RECEIPTS.json',receipts)
