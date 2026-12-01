"""At most two real 014 explanation figures, no gallery or web output."""
from context014 import *
from regions014 import windows
import cv2
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from matplotlib.font_manager import FontProperties
FONT=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','axes.unicode_minus':False})

def load_native(i):
    result,_=source(i);item,data,fit,p0,p1,_,_=result
    ledger=read(folder(i)/'FRAMES.json');by={(r['video'],r['frame_id']):r for r in ledger['rows']}
    ff=[]
    for f in fit['frames']:
        f=dict(f);r=by[(f['case'],f['id'])];f['P_full']=np.asarray(np.load(r['curves_path'])['P']);f['source014']=r;ff.append(f)
    fit=dict(fit,frames=ff,body=p1);ev=growth.evidence_for(fit,p1,True)
    return item,fit,p1,ev

def overlay(ax,frame,v,base,current,roi,extent,root,title):
    rgb=cv2.cvtColor(cv2.imread(frame['RGB']),cv2.COLOR_BGR2RGB);ax.imshow(rgb)
    P=frame['P_full']
    if len(P):ax.scatter(P[:,0],P[:,1],s=.7,c='#ffd54f',alpha=.8)
    ax.contour(current['predicted'],levels=[.5],colors=['#23d5ed'],linewidths=.9)
    add=current['predicted']&~base['predicted']&~base['unknown']&roi
    fill=add&base['target'];spill=add&~base['target'];color=np.zeros((*fill.shape,4));color[fill]=[.1,.95,.2,.72];color[spill]=[1,.1,.15,.72];ax.imshow(color)
    yy,xx=np.where(roi)
    cx=(xx.min()+xx.max())/2 if len(xx) else rgb.shape[1]/2;cy=(yy.min()+yy.max())/2 if len(yy) else rgb.shape[0]/2
    width,height=extent;ax.set_xlim(cx-width/2,cx+width/2);ax.set_ylim(cy+height/2,cy-height/2);ax.set_aspect('equal');ax.set_title(title,fontproperties=FONT,fontsize=11)
    q=(np.asarray(root['root_mm'])-v['C'][:3,3])@v['C'][:3,:3]
    bar=float(v['K'][0,0]/q[2]);x=cx-width*.44;y=cy+height*.40
    if q[2]>0 and bar<width*.5:
        ax.plot([x,x+bar],[y,y],color='white',lw=3);ax.text(x,y-height*.025,'1 mm（根部深度）',color='white',fontproperties=FONT,fontsize=8)
    ax.set_xlabel('原生像素',fontproperties=FONT);ax.tick_params(labelsize=8)

def figures():
    target=T/'figures';target.mkdir(exist_ok=True);outputs=[]
    # Pick the largest actual cross-view spill among rejected stalks with a supporting fill view.
    options=[]
    for i in range(11):
        r=read(folder(i)/'RESULT.json')
        for c in r['shortlisted']:
            if c['arm']=='BODY' or c['status']!='REJECTED':continue
            rr=c['local']['rows'];support=max(rr,key=lambda x:x['filled_polyp_px']-x['new_background_px'])
            refute=max(rr,key=lambda x:x['new_background_px']-x['filled_polyp_px'])
            if support['id']!=refute['id'] and support['filled_polyp_px']>0 and refute['new_background_px']>refute['filled_polyp_px']:
                options.append((refute['new_background_px']-refute['filled_polyp_px'],i,c,support,refute))
    if options:
        _,i,c,support,refute=max(options,key=lambda x:x[0]);item,fit,p1,ev=load_native(i);root=read(folder(i)/'REGIONS.json')['regions'][c['region']]
        body=dict(np.load(c['candidate_path']));maps=ev._rebuild(body);roi=windows(ev,p1,[root]);views={v['id']:v for g in ev.gates for v in g.views};frames={f['case']+'/'+f['id']:f for f in fit['frames']}
        shapes=[]
        for row in (support,refute):
            yy,xx=np.where(roi[row['id']]);shapes.append((int(np.ptp(xx)+5),int(np.ptp(yy)+5)))
        extent=(max(x[0] for x in shapes),max(x[1] for x in shapes));fig,axes=plt.subplots(1,2,figsize=(11,5.4))
        for ax,row,label in zip(axes,(support,refute),('支持帧','反证帧')):
            uid=row['id'];f=frames[uid];metric=f"补回 {row['filled_polyp_px']} 像素" if label=='支持帧' else f"新增背景 {row['new_background_px']} 像素"
            title=f"{label}｜视频 {f['case'][-3:]}｜原帧 {f['source014']['raw_frame']}\n{metric}"
            overlay(ax,f,views[uid],ev.base[uid],maps[uid],roi[uid],extent,root,title)
        legend=[Line2D([0],[0],color='#ffd54f',label='实测可见边界 P'),Line2D([0],[0],color='#23d5ed',label='同一014候选投影'),Patch(color='#19ef33',label='补回息肉'),Patch(color='#ff1926',label='新增背景')]
        fig.legend(handles=legend,loc='lower center',ncol=4,prop=FONT,fontsize=9)
        case=item['group'].removeprefix('GP_').replace('_closed_',' / ').replace('_single_refY','')
        fig.suptitle(f"{case}｜区域 {c['region']}｜第1轮 {c['arm']}-{c['variant']}\n局部补回不能抵消另一真实视角的越界",fontproperties=FONT,fontsize=13)
        fig.tight_layout(rect=[0,.06,1,.88]);name='014_反证.png';fig.savefig(target/name,dpi=170);plt.close(fig)
        caption=f"图1：{case}，同一014候选在支持帧补回 {support['filled_polyp_px']} px，但在视频 {frames[refute['id']]['case'][-3:]} 原帧 {frames[refute['id']]['source014']['raw_frame']} 新占背景 {refute['new_background_px']} px（补回 {refute['filled_polyp_px']} px）。两图同裁剪尺寸、同原生像素缩放；计数来自共同固定窗口。该候选被拒；首个验收原因：{c['decisive_reason']}。二维图只说明投影反证，不代替三维Ring穿透证据。"
        outputs.append(dict(path='figures/'+name,caption=caption,index=i,candidate=c['candidate_path'],support=support,refute=refute))
    # Different mechanism: an actual HERO direction change checked in another visible original FIT.
    options=[]
    for i in range(11):
        a=read(folder(i)/'DIRECTION_AUDIT.json')
        for p in a['HERO_matched_pairs']:
            for row in p['FIT_rows']:
                if row['other_than_HERO_reference'] and row['local_visible'] and np.isfinite(row['delta_px']):options.append((abs(row['delta_px']),i,p,row))
    if options:
        _,i,p,comparison=max(options,key=lambda x:x[0]);item,fit,p1,ev=load_native(i);root=read(folder(i)/'REGIONS.json')['regions'][p['region']];first=read(folder(i)/'FIRST.json')
        cc=[next(c for c in first['candidates'] if c['arm']==arm and c['region']==p['region'] and c['variant']==p['variant']) for arm in ('CONTOUR','HERO')]
        uid=comparison['id'];frame=next(f for f in fit['frames'] if f['case']+'/'+f['id']==uid);v=next(v for g in ev.gates for v in g.views if v['id']==uid);roi=windows(ev,p1,[root])
        yy,xx=np.where(roi[uid]);extent=(int(np.ptp(xx)+5),int(np.ptp(yy)+5));fig,axes=plt.subplots(1,2,figsize=(11,5.4));native_metrics=[]
        from regions014 import score
        for ax,c,label in zip(axes,cc,('轮廓方向','HERO软修正方向')):
            body=dict(np.load(c['candidate_path']));maps=ev._rebuild(body);local=score(ev,body,roi);row=next(x for x in local['rows'] if x['id']==uid);native_metrics.append(row)
            overlay(ax,frame,v,ev.base[uid],maps[uid],roi[uid],extent,root,f"{label}\n局部边界误差 {row['after_px']:.2f} px")
        h=next(h for h in first['HERO'] if h['region']==p['region']);case=item['group'].removeprefix('GP_').replace('_closed_',' / ').replace('_single_refY','')
        fig.suptitle(f"{case}｜视频 {frame['case'][-3:]}｜原帧 {frame['source014']['raw_frame']}\n相同根/宽长/变体，HERO实际转向 {p['actual_axis_angle_deg']:.2f}°；在其他FIT复核",fontproperties=FONT,fontsize=12)
        legend=[Line2D([0],[0],color='#ffd54f',label='实测边界 P'),Line2D([0],[0],color='#23d5ed',label='候选投影'),Patch(color='#19ef33',label='补回息肉'),Patch(color='#ff1926',label='新增背景')]
        fig.legend(handles=legend,loc='lower center',ncol=4,prop=FONT);fig.tight_layout(rect=[0,.06,1,.88]);name='014_HERO转向核查.png';fig.savefig(target/name,dpi=170);plt.close(fig)
        delta=native_metrics[1]['after_px']-native_metrics[0]['after_px'];verdict='变差' if delta>0 else '改善' if delta<0 else '未改变'
        caption=f"图2：另一机制——{case} 区域 {p['region']} 变体 {p['variant']}，HERO由 {h['overlap']['local_gradient_anchor_N']} 个通过局部梯度检查的可见原生像素提供软证据，实际转向 {p['actual_axis_angle_deg']:.2f}°，端点移动 {p['endpoint_change_mm']:.3f} mm。不同于HERO参考原帧的本张FIT上，原生局部误差{verdict} {abs(delta):.3f} px；深度转向本身不等于被其他视角验证。此图为配对诊断候选，是否进入原生验收及正式输出见RESULT，不能把它称为已恢复柄。"
        outputs.append(dict(path='figures/'+name,caption=caption,index=i,region=p['region'],variant=p['variant'],native_rows=native_metrics,id=uid))
    save(T/'evidence/FIGURE_RECEIPTS.json',outputs)
    return outputs
