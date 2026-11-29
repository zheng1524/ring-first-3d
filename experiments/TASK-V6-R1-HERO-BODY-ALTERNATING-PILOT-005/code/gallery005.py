"""005 small gallery: reuse frozen 002/003 renderer and HTML.

Three deterministic real frames per video, four columns; one compact geometry
figure per configuration. Ordinary rendering never reads GT. Explicit
--gt-sections verifies prediction freeze before evaluation-only GT access.
This module never selects or changes predictions.
"""
from context005 import T5, items, load, read, save, asset, np, scene, o3d
import visualize_revision as vis
from geometry import basis
from alignment003 import apply_axial
import argparse
import cv2
from matplotlib import cm
from matplotlib.colors import Normalize

STATES=('P0','P1','P2')
COLORS={'P0':'#626b78','P1':'#d88c24','P2':'#20996c'}

def select_frames(frames):
    """Fixed temporal first/middle/last; include an existing held frame."""
    fs=sorted(frames,key=lambda x:(x['index'],x['id']))
    if len(fs)<=3:return fs
    ids=[0,len(fs)//2,len(fs)-1]
    held=[j for j,f in enumerate(fs)if f['role']=='HOLDOUT']
    if held and not any(j in held for j in ids):
        ids[1]=min(held,key=lambda j:(abs(j-len(fs)//2),j))
    return [fs[j]for j in sorted(set(ids))]

def _lookup(folder):
    r=read(folder/'RESULT.json');up=r.get('upstream003',{});up=up.get('path')if isinstance(up,dict)else up
    candidates=[i for i in items()if i['group']==folder.parent.name]
    direct=next((i for i in candidates if i['configuration']==folder.name),None)
    if direct is not None:return direct
    return next(i for i in candidates if i['result']['path']==up)

def _load_states(folder,data):
    # Never fabricate missing states by copying P0. Missing outputs remain missing.
    result={}
    for state in STATES:
        p=folder/(state+'.npz')
        if p.exists():result[state]=dict(np.load(p))
    return result

def _dxy(ax,f,rgb):
    ax.imshow(rgb)
    curve=np.asarray(f.get('DXY_curve',[])).reshape(-1,2)
    if len(curve):ax.plot(curve[:,0],curve[:,1],color=vis.PURPLE,lw=1.15)
    for key,col in [('P','#35b8cc'),('Q','#e7b62e')]:
        p=np.asarray(f.get('boundary_'+key,[])).reshape(-1,2)
        if len(p):ax.scatter(p[:,0],p[:,1],s=2,c=col,alpha=.8)
    ax.set_xlim(0,rgb.shape[1]);ax.set_ylim(rgb.shape[0],0);ax.axis('off')

def render_rgb(folder,data,states):
    meshes={k:scene(m['V'],m['F_solid'])for k,m in states.items()}
    outputs=[];selection=[]
    for case in sorted({f['case']for f in data['frames']}):
        frames=select_frames([f for f in data['frames']if f['case']==case])
        native_cad=data['video_cads'][case];cad=scene(native_cad['V'],native_cad['F'])
        fig,axes=vis.plt.subplots(len(frames),4,figsize=(15,2.65*len(frames)),squeeze=False)
        for row,f in zip(axes,frames):
            rgb=cv2.imread(f['RGB'])[:,:,::-1]
            _dxy(row[0],f,rgb)
            row[0].set_title(f"DXY 工作轮廓 + P/Q\n{f['id']} / {f['role']}",fontsize=9)
            for ax,state in zip(row[1:],STATES):
                if state in meshes:
                    # Native fixed camera, CAD-aware visible body projection.
                    vis.render_rgb_axis(ax,f,meshes[state],cad)
                    ax.set_title(state+' / 同一冻结相机',fontsize=9)
                else:
                    ax.imshow(rgb);ax.axis('off');ax.set_title(state+' / MISSING_OUTPUT',fontsize=9)
            selection.append(dict(case=case,frame=f['id'],role=f['role'],RGB=asset(f['RGB'])))
        r=read(folder/'RESULT.json')
        fig.suptitle(('METHOD_SMOKE_RENDER_CHECK / 'if 'method_smoke'in folder.parts else'')+f"{folder.parent.name} / {folder.name} / 视频{case.rsplit('_',1)[-1]}\n"
                     f"{r.get('status','')}；紫：DXY工作轮廓，绿：主体可见投影；P/Q见首列；GT不参与本图",fontsize=10,y=.995)
        fig.tight_layout(rect=(0,0,1,.94))
        p=folder/('RGB_'+case.rsplit('_',1)[-1]+'.png');fig.savefig(p,dpi=110);vis.plt.close(fig);outputs.append(p)
    return outputs,selection

def _selected_sources(sources):
    selected=[]
    for case in sorted({s['meta']['case']for s in sources}):
        ids=[i for i,s in enumerate(sources)if s['meta']['case']==case]
        selected.extend(ids[k]for k in np.unique(np.linspace(0,len(ids)-1,min(2,len(ids))).astype(int)))
    return selected

def render_geometry(folder,data,states):
    if 'P0'not in states:return None,[]
    P0=states['P0'];P2=states.get('P2');cads=data['video_cads'];sources=data['sources']
    cad_scenes={case:scene(cad['V'],cad['F'])for case,cad in cads.items()}
    # Existing helper samples at most two fixed sources per video, unchanged.
    heroes003=vis.hero_meshes(sources,data['bias']);shown=_selected_sources(sources)
    final_b=np.asarray(P2['b'])if P2 is not None else np.asarray(data['bias'])
    heroes=[]
    for (RV,RF,CV),i in zip(heroes003,shown):
        FV=RV.copy();ids=np.unique(RF);FV[ids]=apply_axial(RV[ids],sources[i]['C'],final_b[i]);heroes.append((RV,RF,CV,FV))
    normal=np.array(data['base'].get('plane')or [0,0,1,0],float)[:3]
    normal/=max(np.linalg.norm(normal),1e-12);u=basis(normal)[:,0];v=np.cross(normal,u);B=np.c_[u,normal]
    origin=P0['V'][np.unique(P0['F'])].mean(0)
    points=[cad['V']for cad in cads.values()]+[s['V']for s in states.values()]
    for RV,RF,CV,FV in heroes:points.extend([RV[np.unique(RF)],FV[np.unique(RF)]])
    xyz=np.concatenate(points);mid=(xyz.min(0)+xyz.max(0))/2;radius=max(np.ptp(xyz,axis=0).max()/2,1)*1.08
    fig=vis.plt.figure(figsize=(15,5.0));ax0=fig.add_subplot(131,projection='3d');ax2=fig.add_subplot(132,projection='3d');axs=fig.add_subplot(133)
    disp=np.linalg.norm(P2['V']-P0['V'],axis=1)if P2 is not None and P2['V'].shape==P0['V'].shape else None
    norm=Normalize(0,max(float(disp.max())if disp is not None else 0,.001));conflict=[]
    for ax,state in [(ax0,'P0'),(ax2,'P2')]:
        for j,cad in enumerate(cads.values()):vis.show_mesh(ax,cad['V'],cad['F'],'#242424'if j==0 else'#80584f',.22,1500)
        for RV,RF,CV,FV in heroes:
            vis.show_mesh(ax,RV,RF,'#999999',.035,250)
            vis.show_mesh(ax,CV if state=='P0'else FV,RF,'#1aafbd',.075,250)
        if state in states:
            m=states[state];V=m['V'];F=m['F']
            if state=='P2'and disp is not None:
                poly=vis.Poly3DCollection(V[F],facecolor=cm.viridis(norm(disp[F].mean(1))),edgecolor='none',alpha=.67);ax.add_collection3d(poly)
            else:vis.show_mesh(ax,V,F,COLORS[state],.42)
            cap=np.asarray(m['inferred_base_faces'],bool)
            vis.show_mesh(ax,V,m['F_solid'][cap],'#b97ecb',.35)
            center=V[F].mean(1);inside=np.zeros(len(center),bool);by_video={}
            gp=folder/('GEOMETRY_'+state+'.json');recorded=read(gp).get('per_video',{})if gp.exists()else{}
            for case,cs in cad_scenes.items():
                metrics=recorded.get(case,{}).get('material_ring',{});depth=np.asarray(metrics.get('face_penetration_mm',[]))
                if len(depth)==len(F):local=depth>.05;scope='frozen face sampling'
                else:
                    signed=cs.compute_signed_distance(o3d.core.Tensor(center.astype(np.float32)),nthreads=1).numpy();local=signed<-.05;scope='display centroid only'
                inside|=local;by_video[case]=dict(marked_faces_N=int(local.sum()),scope=scope,area_mm2=metrics.get('area_mm2'),max_depth_mm=metrics.get('max_depth_mm'))
            if inside.any():ax.scatter(*center[inside].T,s=7,c='#c6273b',marker='x',alpha=.7)
            conflict.append(dict(state=state,material_triangle_centers_N=len(center),center_inside_over_005mm_N=int(inside.sum()),per_video=by_video,scope='display markers only; full face sampling/guards in GEOMETRY_'+state+'.json and SCREEN logs'))
        else:ax.text2D(.1,.5,'P2 MISSING_OUTPUT',transform=ax.transAxes)
        ax.set_xlim(mid[0]-radius,mid[0]+radius);ax.set_ylim(mid[1]-radius,mid[1]+radius);ax.set_zlim(mid[2]-radius,mid[2]+radius);ax.set_box_aspect((1,1,1));ax.view_init(18,-65)
        ax.set(xlabel='X / mm',ylabel='Y / mm',zlabel='Z / mm',title=state+(' / 位移色标 mm'if state=='P2'else' / 工作初始化'))
    if disp is not None:
        bar=fig.colorbar(cm.ScalarMappable(norm=norm,cmap='viridis'),ax=ax2,shrink=.45,pad=.02);bar.set_label('|P2 − P0| / mm',fontsize=8)
    for state,m in states.items():
        seg=vis.section(m['V'],m['F'],v,origin);axs.add_collection(vis.LineCollection((seg-origin)@B,colors=COLORS[state],linewidths=1.8,label=state))
        cap=m['F_solid'][np.asarray(m['inferred_base_faces'],bool)];seg=vis.section(m['V'],cap,v,origin);axs.add_collection(vis.LineCollection((seg-origin)@B,colors=COLORS[state],linewidths=.8,linestyles='dotted'))
    for j,(case,cad)in enumerate(cads.items()):
        seg=vis.section(cad['V'],cad['F'],v,origin);axs.add_collection(vis.LineCollection((seg-origin)@B,colors='#242424'if j==0 else'#80584f',linewidths=.8,label='CAD '+case.rsplit('_',1)[-1]))
    for j,(RV,RF,CV,FV)in enumerate(heroes):
        for VV,col,style,name in [(RV,'#999999','dashed','Raw HERO'),(CV,'#80b7e4','dotted','003 HERO'),(FV,'#1aafbd','solid','005 final HERO')]:
            seg=vis.section(VV,RF,v,origin);axs.add_collection(vis.LineCollection((seg-origin)@B,colors=col,linestyles=style,linewidths=.7,alpha=.8,label=name if j==0 else None))
    axs.autoscale();axs.set_aspect('equal');axs.grid(alpha=.15);axs.set(xlabel='section U / mm',ylabel='section N / mm',title='同一平面的真实三角面交线')
    handles,labels=axs.get_legend_handles_labels();fig.legend(handles,labels,fontsize=7,loc='lower center',bbox_to_anchor=(.81,.015),ncol=3)
    r=read(folder/'RESULT.json');maxdisp=round(float(disp.max()),6)if disp is not None else None
    fig.suptitle(('METHOD_SMOKE_RENDER_CHECK / 'if 'method_smoke'in folder.parts else'')+f"{folder.parent.name} / {folder.name} / {r.get('coordinate_frame',data['record']['coordinate_frame'])}\n"
                 f"同尺度；黑/棕 各视频冻结CAD；红 × 穿入位置；紫 推断底盖；HERO每视频≤2来源；最大位移 {maxdisp if maxdisp is not None else 'N/A'} mm\n"
                 "相机坐标下的观测比较，不含GT；底盖不是HERO监督",fontsize=9,y=.995)
    fig.tight_layout(rect=(0,.15,1,.88));p=folder/'GEOMETRY_SECTIONS.png';fig.savefig(p,dpi=110);vis.plt.close(fig)
    return p,dict(shown_sources=[dict(source_id=sources[i]['meta']['source_id'],b003_mm=data['bias'][i],b005_final_mm=final_b[i])for i in shown],cad_identities={case:cad['identity']for case,cad in cads.items()},section_origin_mm=origin,section_normal=v,displacement_max_mm=maxdisp,conflict=conflict)

def render_configuration(folder):
    folder=folder.resolve();assert T5 in folder.parents
    item=_lookup(folder);data=load(item);states=_load_states(folder,data)
    images,selected=render_rgb(folder,data,states);geometry,detail=render_geometry(folder,data,states)
    if geometry:images.append(geometry)
    save(folder/'REVIEW005.json',dict(scope='METHOD_SMOKE_RENDER_CHECK'if 'method_smoke'in folder.parts else'FROZEN_PREDICTION_DISPLAY',selected_frames=selected,geometry=detail,files=[asset(p)for p in images],GT='NOT_READ_BY_GALLERY',source_renderer='002 visualize_revision + 001 show_mesh/section/hero_meshes',states=list(states)))
    return images

GT_SECTION_GROUPS=('GP_IIa_4.5mm_closed_R10_single_refY','GP_Ip_10.3mm_closed_R5_single_refY')

def render_gt_section(folder):
    """Evaluation-only sections: fixed native GT XZ through its bbox center.

    Case/plane choices are prescribed before reading scores. No registration,
    prediction changes, shape metrics, or angle search are performed here.
    """
    from gt005 import verify_freeze,load_gt
    from context005 import sha
    verify_freeze()
    assert folder.parent.name in GT_SECTION_GROUPS and folder.name=='JOINT'
    manifest=read(T5/'evidence/GT_MANIFEST.json');freeze_sha=sha(T5/'PREDICTION_FREEZE.json')
    assert manifest['prediction_freeze_sha256']==freeze_sha
    entry=next(x for x in manifest['entries']if x['group']==folder.parent.name)
    assert entry['status'].startswith('VERIFIED')
    score_path=folder/'GT_SHAPE.json';score=read(score_path)
    assert score['prediction_freeze_sha256']==freeze_sha and score['status']=='EVALUATED_ALIGNED_SHAPE'
    gt=load_gt(entry);origin=(gt['V'].min(0)+gt['V'].max(0))/2;normal=np.array([0.,1.,0.]);B=np.array([[1.,0.],[0.,0.],[0.,1.]])
    gtseg=(vis.section(gt['V'],gt['F'],normal,origin)-origin)@B
    states={k:dict(np.load(folder/(k+'.npz')))for k in STATES};rows=[];points=[gtseg.reshape(-1,2)]
    for mode in ['independent','fixed_P0']:
        row={}
        for state,m in states.items():
            a=score['states'][state];M=np.asarray(a['T']if mode=='independent'else a['fixed_P0']['T'])
            assert np.allclose(M[:3,:3].T@M[:3,:3],np.eye(3),atol=1e-5)and abs(np.linalg.det(M[:3,:3])-1)<1e-5
            if mode=='fixed_P0':assert np.allclose(M,score['states']['P0']['T'])
            V=m['V']@M[:3,:3].T+M[:3,3];material=(vis.section(V,m['F'],normal,origin)-origin)@B
            cap=m['F_solid'][np.asarray(m['inferred_base_faces'],bool)];capseg=(vis.section(V,cap,normal,origin)-origin)@B
            row[state]=dict(material=material,cap=capseg,T=M);points.extend([material.reshape(-1,2),capseg.reshape(-1,2)])
        rows.append(row)
    pts=np.concatenate([p for p in points if len(p)]);low=pts.min(0);high=pts.max(0);pad=max(float(np.ptp(pts,axis=0).max())*.05,.05)
    fig,axes=vis.plt.subplots(1,2,figsize=(10.5,4.5),sharex=True,sharey=True)
    for ax,row,label in zip(axes,rows,['各状态独立 SE(3) 对齐，scale = 1','固定 P0 对齐变换：位姿漂移诊断']):
        ax.add_collection(vis.LineCollection(gtseg,colors='black',linewidths=1.6,label='Blender GT (all faces)'))
        for state,a in row.items():
            ax.add_collection(vis.LineCollection(a['material'],colors=COLORS[state],linewidths=1.3,label=state))
            ax.add_collection(vis.LineCollection(a['cap'],colors=COLORS[state],linewidths=.9,linestyles='dotted'))
        ax.set_xlim(low[0]-pad,high[0]+pad);ax.set_ylim(low[1]-pad,high[1]+pad);ax.set_aspect('equal');ax.grid(alpha=.15)
        ax.set(xlabel='GT native X − bbox center X / mm',ylabel='GT native Z − bbox center Z / mm',title=label)
    handles,labels=axes[0].get_legend_handles_labels();fig.legend(handles,labels,loc='lower center',ncol=4,fontsize=8)
    fig.suptitle(folder.parent.name+' / JOINT\naligned-shape-only · mm · no absolute Ring pose\n固定 GT 原生 XZ 截面过 bbox 中心；点线为预测推断底盖；GT保留全原面',fontsize=10)
    fig.tight_layout(rect=(0,.10,1,.79));out=folder/'GT_SECTION.png';fig.savefig(out,dpi=120);vis.plt.close(fig)
    receipt=dict(prediction_freeze_sha256=freeze_sha,GT_manifest=asset(T5/'evidence/GT_MANIFEST.json'),GT=asset(entry['mesh_path']),score=asset(score_path),predictions=[asset(folder/(k+'.npz'))for k in STATES],section_origin_GT_native_mm=origin,section_normal_GT_native=normal,plot_basis_GT_native=B,selection='Two predesignated cases; native XZ bbox-center plane, no score-based view choice',scope='aligned-shape-only; scale 1; no absolute video/Ring pose',GT_faces='all original triangles; author cap labels unavailable',prediction_faces='material F solid; inferred cap dotted',sections=[{k:dict(T=a['T'],material_segment_N=len(a['material']),cap_segment_N=len(a['cap']))for k,a in row.items()}for row in rows],image=asset(out),renderer_sha256=sha(__file__))
    save(folder/'GT_SECTION_REVIEW.json',receipt);verify_freeze();return out

def build_gallery():
    root=T5/'gallery';root.mkdir(exist_ok=True);links=[]
    for case in read(T5/'CASES.json')['cases']:
        group=case['group'];parts=[]
        for result in sorted((T5/'runs/results'/group).glob('*/RESULT.json')):
            r=read(result);folder=result.parent;review=folder/'REVIEW005.json'
            parts.append('<h2>'+vis.esc(folder.name)+'</h2><p>'+vis.esc(r.get('status',''))+' · '+vis.esc(r.get('coordinate_frame',''))+'</p>')
            for name,label in [('RESULT.json','运行与状态'),('EVALUATION.json','固定分母观测指标'),('STAGES.json','接受/拒绝日志'),('A1.json','来源复查'),('GT_SHAPE.json','独立形态GT评分')]:
                p=folder/name
                if p.exists():parts.append('<a href="'+vis.relative(p,root)+'">'+label+'</a> · ')
            if review.exists():
                for a in read(review)['files']:parts.append('<img loading="lazy" src="'+vis.relative(a['path'],root)+'">')
            else:parts.append('<p>可视化尚未生成；未隐藏此配置。</p>')
            gt_image=folder/'GT_SECTION.png'
            if gt_image.exists():parts.append('<p>冻结后独立形态评分；不代表视频/Ring绝对位姿。固定GT原生XZ截面。</p><img loading="lazy" src="'+vis.relative(gt_image,root)+'">')
        if not parts:parts=['<p>尚无运行输出；保留实体分母。</p>']
        name=group+'.html';(root/name).write_text(vis.page(group+' / 005 小试验','<p><a href="index.html">返回六实体目录</a></p>'+''.join(parts)),encoding='utf-8');links.append('<li><a href="'+vis.esc(name)+'">'+vis.esc(group)+'</a> — '+vis.esc(case['reason'])+'</li>')
    body='<p>六个独立息肉；从003工作初始化开始。每视频3张真实图片，P0/P1/P2固定相机；失败、拒绝、缺失均保留。单位mm；相机图不含GT；仅预定两例附冻结后GT截面，独立形态评分见技术报告。</p><p><a href="../TECHNICAL_REPORT.md">技术报告</a> · <a href="../CASES.json">固定案例与输入身份</a></p><ul>'+''.join(links)+'</ul>'
    p=root/'index.html';p.write_text(vis.page('005 HERO—Body 交替小试验',body),encoding='utf-8');return p

def self_test():
    fs=[dict(index=i,id=str(i),role='HOLDOUT'if i==3 else'FIT')for i in range(10)]
    selected=select_frames(fs);assert [f['index']for f in selected]==[0,3,9];assert len(select_frames(fs[:2]))==2
    fs[3]['role']='FIT';assert [f['index']for f in select_frames(fs)]==[0,5,9]
    print('gallery frame selection: 3 checks passed; no GT/data loaded')

if __name__=='__main__':
    pa=argparse.ArgumentParser();pa.add_argument('--group');pa.add_argument('--configuration');pa.add_argument('--gallery-only',action='store_true');pa.add_argument('--self-test',action='store_true');pa.add_argument('--gt-sections',action='store_true');args=pa.parse_args()
    if args.self_test:self_test()
    elif args.gt_sections:
        for group in GT_SECTION_GROUPS:
            folder=T5/'runs/results'/group/'JOINT'
            if(folder/'GT_SHAPE.json').exists()and not(folder/'GT_SECTION_REVIEW.json').exists():print(render_gt_section(folder),flush=True)
        print(build_gallery())
    else:
        if not args.gallery_only:
            for result in sorted((T5/'runs/results').glob('*/*/RESULT.json')):
                if args.group and result.parent.parent.name!=args.group:continue
                if args.configuration and result.parent.name!=args.configuration:continue
                render_configuration(result.parent);print('GALLERY',result.parent.parent.name,result.parent.name,flush=True)
        print(build_gallery())
