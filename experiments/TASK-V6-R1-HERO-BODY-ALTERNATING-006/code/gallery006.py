"""Thin 006 gallery: 005 frame/render/HTML helpers, actual meshes and native field.

No prediction changes and no GT reads during ordinary rendering. Full trusted
HERO face connectivity is preserved, with original vertex/face ID maps. Two
sources per video are shown/exported; all sources remain in numeric evaluation.
"""
from bootstrap006 import *
import gallery005 as old
from alignment006 import apply_field
import argparse,cv2

vis=old.vis
COL={'P0':'#626b78','P1':'#d88c24','P2':'#20996c','hero0':'#e49a35','hero1':'#00a4be','candidate':'#bd405f'}

def axial_field_vertices(V,C,K,parameters):
    """Move axial Z using native pixels, preserving the original camera rays."""
    uv,z=project(V,K,C);delta=apply_field(uv,parameters)
    safe=np.where(abs(z)>1e-12,z,np.inf)
    moved=C[:3,3]+(V-C[:3,3])*(1+delta/safe)[:,None]
    return moved,delta

def accepted_parameters(folder,n):
    p=folder/'A1_PARAMETERS.json'
    if not p.exists():return [{'status':'INSUFFICIENT'}for _ in range(n)]
    record=read(p);rows=record if isinstance(record,list)else record['parameters']
    assert len(rows)==n
    return rows

def selected_source_ids(sources,parameters):
    """First temporal + largest accepted deformation; never GT/view selection."""
    ids=[]
    for case in sorted({s['meta']['case']for s in sources}):
        same=[i for i,s in enumerate(sources)if s['meta']['case']==case]
        moved=[float(abs(apply_field(sources[i]['uv'],parameters[i])).mean())for i in same]
        first=same[0];second=same[int(np.argmax(moved))]if max(moved,default=0)>1e-9 else same[-1]
        ids.extend(sorted(set([first,second])))
    return ids

def full_heroes(folder,data):
    sources=data['sources'];pars=accepted_parameters(folder,len(sources));rows=[]
    fields_path=folder/'A1_FIELDS.npz'
    if fields_path.exists():
        fields=np.load(fields_path)
        for i,s in enumerate(sources):
            key='delta_'+str(i)
            if key in fields:assert np.allclose(apply_field(s['uv'],pars[i]),fields[key],atol=1e-8),'ACCEPTED_FIELD_PARAMETERS_MISMATCH:'+str(i)
    for i in selected_source_ids(sources,pars):
        s=sources[i];m=s['meta']['source'];raw=trimesh.load(m['raw_mesh'],process=False)
        # Full raw vertices and original trusted face IDs, exactly as 005 renderer.
        V=np.asarray(raw.vertices);F=np.asarray(raw.faces);ids=np.load(m['selection'])['trusted_original_face_id'];M=np.asarray(m['T_local_to_common'])
        V=V@M[:3,:3].T+M[:3,3];before=old.apply_axial(V,s['C'],float(data['bias'][i]))
        after,delta=axial_field_vertices(before,s['C'],s['K'],pars[i]);used=np.unique(F[ids])
        # Compact exports retain all trusted triangles and explicit original maps.
        inverse=np.full(len(V),-1,int);inverse[used]=np.arange(len(used));faces=inverse[F[ids]]
        p=folder/('HERO_MAPPED_'+str(i)+'.npz')
        np.savez_compressed(p,V_before=before[used],V_after=after[used],F=faces,original_vertex_id=used,original_face_id=ids,axial_delta_mm=delta[used],C=s['C'],K=s['K'])
        rows.append(dict(source=i,case=s['meta']['case'],source_id=s['meta']['source_id'],before=before[used],after=after[used],F=faces,delta=delta[used],path=p,original_face_N=len(ids),raw_mesh=asset(m['raw_mesh']),selection=asset(m['selection']),parameters=pars[i]))
    return rows

def combined_scene(heroes,case,state):
    chosen=[h for h in heroes if h['case']==case]
    if not chosen:return None
    vs=[];fs=[];offset=0
    for h in chosen:vs.append(h[state]);fs.append(h['F']+offset);offset+=len(h[state])
    return scene(np.concatenate(vs),np.concatenate(fs))

def hero_axis(ax,f,hero_scene,cad,title):
    rgb=cv2.imread(f['RGB'])[:,:,::-1];ax.imshow(rgb)
    if hero_scene is not None:
        x,y,pred=vis.visible_projection(hero_scene,cad,f,rgb.shape)
        if pred.any()and not pred.all():ax.contour(x,y,pred,levels=[.5],colors=[COL['hero1']],linewidths=1.2)
    curve=np.asarray(f.get('DXY_curve',[])).reshape(-1,2)
    if len(curve):ax.plot(curve[:,0],curve[:,1],color=vis.PURPLE,lw=.7)
    ax.set_xlim(0,rgb.shape[1]);ax.set_ylim(rgb.shape[0],0);ax.axis('off');ax.set_title(title if hero_scene is not None else title+' / NO HERO',fontsize=9)

def render_rgb(folder,data,states,heroes):
    meshes={k:scene(m['V'],m['F_solid'])for k,m in states.items()};images=[];selected=[]
    for case in sorted({f['case']for f in data['frames']}):
        ff=old.select_frames([f for f in data['frames']if f['case']==case]);cad0=data['video_cads'][case];cad=scene(cad0['V'],cad0['F'])
        hs0=combined_scene(heroes,case,'before');hs1=combined_scene(heroes,case,'after')
        fig,axes=vis.plt.subplots(len(ff),4,figsize=(15,2.65*len(ff)),squeeze=False)
        for axesrow,f in zip(axes,ff):
            for ax,state in zip(axesrow[:2],['P0','P2']):
                if state in meshes:vis.render_rgb_axis(ax,f,meshes[state],cad)
                else:ax.imshow(cv2.imread(f['RGB'])[:,:,::-1]);ax.axis('off')
                label=final_state_info(folder)['label']if state=='P2'else state
                ax.set_title(f"{label} / {f['id']} / {f['role']}",fontsize=9)
            hero_axis(axesrow[2],f,hs0,cad,'HERO / A1 前（含003偏置）')
            hero_axis(axesrow[3],f,hs1,cad,'HERO / A1 最终接受后')
            selected.append(dict(case=case,frame=f['id'],role=f['role'],RGB=asset(f['RGB'])))
        status=read(folder/'RESULT.json')['status'];fig.suptitle(f"{folder.parent.name} / {folder.name} / video {case.rsplit('_',1)[-1]}\n{status} · 同一冻结相机；绿 Body / 青 HERO / 紫 DXY · HERO仅显示下列固定≤2来源完整可信面 · GT未参与",fontsize=9,y=.995)
        fig.tight_layout(rect=(0,0,1,.94));p=folder/('RGB_'+case.rsplit('_',1)[-1]+'.png');fig.savefig(p,dpi=110);vis.plt.close(fig);images.append(p)
    return images,selected

def candidate_mesh(folder):
    files=sorted(folder.glob('GROWTH_CANDIDATE_*.npz'))
    if not files:return None,None
    # First complete explicit seed attempt, never choose the best-looking result.
    p=files[0];return dict(np.load(p)),p

def section_frame(folder,states,candidate):
    p0=states['P0'];normal=np.asarray([0.,0.,1.]);origin=p0['V'][np.unique(p0['F'])].mean(0)
    # Added vertices unambiguously identify the new geometric candidate.
    n0=len(states.get('P1',p0)['V'])
    if candidate is not None and len(candidate['V'])>n0:
        tip=candidate['V'][n0:].mean(0)
        # Boundary attachment is exact shared old/new connectivity.
        F=candidate['F'];mixed=(F<n0).any(1)&(F>=n0).any(1);base=np.unique(F[mixed][F[mixed]<n0]);root=candidate['V'][base].mean(0)if len(base)else origin
        direction=tip-root
        if np.linalg.norm(direction)>1e-10:normal=direction/np.linalg.norm(direction);origin=root
    u=np.eye(3)[np.argmin(abs(normal))];u-=normal*(u@normal);u/=np.linalg.norm(u);plane_normal=np.cross(u,normal)
    return origin,plane_normal,np.c_[u,normal]

def render_geometry(folder,data,states,heroes):
    cand,cp=candidate_mesh(folder);origin,normal,B=section_frame(folder,states,cand);fig=vis.plt.figure(figsize=(14,4.8));axs=[fig.add_subplot(131,projection='3d'),fig.add_subplot(132,projection='3d')];sec=fig.add_subplot(133)
    ext=[m['V'][np.unique(m['F'])]for m in states.values()]+[x['V']for x in data['video_cads'].values()]
    if cand is not None:ext.append(cand['V'])
    xyz=np.concatenate(ext);mid=(xyz.min(0)+xyz.max(0))/2;radius=max(float(np.ptp(xyz,axis=0).max())/2,1)*1.07
    for ax,state,hero_state in zip(axs,['P0','P2'],['before','after']):
        for cad in data['video_cads'].values():vis.show_mesh(ax,cad['V'],cad['F'],'#242424',.15,1000)
        if state in states:
            m=states[state];vis.show_mesh(ax,m['V'],m['F'],COL[state],.6,1800)
            if len(m['V'])>len(states['P0']['V']):
                new=(m['F']>=len(states['P0']['V'])).any(1);vis.show_mesh(ax,m['V'],m['F'][new],'#c04077',.8,1000)
        for h in heroes:vis.show_mesh(ax,h[hero_state],h['F'],COL['hero0'if state=='P0'else'hero1'],.12,600)
        ax.set_xlim(mid[0]-radius,mid[0]+radius);ax.set_ylim(mid[1]-radius,mid[1]+radius);ax.set_zlim(mid[2]-radius,mid[2]+radius);ax.set_box_aspect((1,1,1));ax.view_init(18,-65);ax.set(xlabel='X / mm',ylabel='Y / mm',zlabel='Z / mm',title=(state if state=='P0'else final_state_info(folder)['label'])+' + HERO '+('before'if state=='P0'else'after'))
    for state in ['P0','P2']:
        if state not in states:continue
        m=states[state];seg=vis.section(m['V'],m['F'],normal,origin);sec.add_collection(vis.LineCollection((seg-origin)@B,colors=COL[state],linewidths=1.6,label=state if state=='P0'else final_state_info(folder)['label']))
        cap=m['F_solid'][np.asarray(m['inferred_base_faces'],bool)];seg=vis.section(m['V'],cap,normal,origin);sec.add_collection(vis.LineCollection((seg-origin)@B,colors=COL[state],linestyles='dotted',linewidths=.7))
        if state=='P2'and len(m['V'])>len(states['P0']['V']):
            added=(m['F']>=len(states['P0']['V'])).any(1);seg=vis.section(m['V'],m['F'][added],normal,origin);sec.add_collection(vis.LineCollection((seg-origin)@B,colors='#c04077',linewidths=2.0,label='accepted added faces'))
    if cand is not None:
        seg=vis.section(cand['V'],cand['F'],normal,origin);sec.add_collection(vis.LineCollection((seg-origin)@B,colors=COL['candidate'],linewidths=1.1,linestyles='dashed',label='first stalk candidate (see gate log)'))
    for j,h in enumerate(heroes):
        for st,col in [('before',COL['hero0']),('after',COL['hero1'])]:
            seg=vis.section(h[st],h['F'],normal,origin);sec.add_collection(vis.LineCollection((seg-origin)@B,colors=col,linewidths=.65,label='HERO '+st if j==0 else None))
    for j,cad in enumerate(data['video_cads'].values()):
        seg=vis.section(cad['V'],cad['F'],normal,origin);sec.add_collection(vis.LineCollection((seg-origin)@B,colors='black',linewidths=.65,label='Ring CAD'if j==0 else None))
    sec.autoscale();sec.set_aspect('equal');sec.grid(alpha=.15);sec.set(xlabel='section U / mm',ylabel='section axis / mm',title='真实三角面截线（非点云连线）');handles,labels=sec.get_legend_handles_labels();fig.legend(handles,labels,fontsize=6,loc='lower center',bbox_to_anchor=(.81,.005),ncol=2)
    r=read(folder/'RESULT.json');status=r['status'];disp=dict(r.get('displacement',{}));hero=r.get('HERO',{});finalinfo=final_state_info(folder);n0=len(states['P0']['V']);disp.update(max_mm=float(np.linalg.norm(states['P2']['V'][:n0]-states['P0']['V'],axis=1).max()),added_vertex_N=len(states['P2']['V'])-n0);status+=' / '+finalinfo['label'];fig.suptitle(f"{folder.parent.name} / {folder.name} · {status}\nBody原顶点最大位移 {disp.get('max_mm',0):.4f} mm；HERO轴深度最大位移 {hero.get('axial_max_mm',0):.4f} mm；新增顶点 {disp.get('added_vertex_N',0)}\n同尺度；柄候选虚线不代表接受或解剖恢复；GT未读取",fontsize=9)
    fig.tight_layout(rect=(0,.13,1,.87));p=folder/'GEOMETRY_SECTIONS.png';fig.savefig(p,dpi=110);vis.plt.close(fig)
    return p,dict(section_origin_mm=origin,section_normal=normal,section_basis=B,candidate_file=asset(cp)if cp else None,candidate_selection='first explicit candidate by filename; no GT/no best-image selection')

def final_state_info(folder):
    path=folder/'P2.npz';state='P2';label='P2';ref=folder/'REFINE.json'
    if ref.exists():
        r=read(ref)
        if r.get('accepted',False):
            path=folder/'REFINE_ACCEPTED.npz';asset(path,r['accepted_file']['sha256']);state='REFINED';label='REFINED (old Body fixed)'
    return dict(path=path,state=state,label=label)

def load_display_states(folder,data):
    states=old._load_states(folder,data);info=final_state_info(folder)
    if info['state']=='REFINED':states['P2']=dict(np.load(info['path']))
    return states,info

def render_configuration(folder):
    item=old._lookup(folder);data=load(item);states,final_info=load_display_states(folder,data);heroes=full_heroes(folder,data)
    images,selected=render_rgb(folder,data,states,heroes);p,detail=render_geometry(folder,data,states,heroes);images.append(p)
    sources=[dict(source=h['source'],source_id=h['source_id'],case=h['case'],full_trusted_faces=h['original_face_N'],axial_shift_max_mm=float(abs(h['delta']).max())if len(h['delta'])else 0,export=asset(h['path']),raw=h['raw_mesh'],selection=h['selection'],parameters=h['parameters'])for h in heroes]
    receipt=dict(final_display=dict(state=final_info['state'],label=final_info['label'],file=asset(final_info['path']),in_memory_P2_alias_only=True,original_P2_unchanged=True),selected_frames=selected,geometry=detail,sources=sources,source_selection='first source plus largest accepted mean sample shift per video; full triangles preserved; no GT selection',files=[asset(p)for p in images],GT='NOT_READ',source_renderer='005 select_frames + 002 RGB + 001 show_mesh/section + existing HTML')
    save(folder/'REVIEW006.json',receipt)
    # Existing gallery consumes this small presentation schema unchanged.
    save(folder/'REVIEW005.json',dict(files=receipt['files'],scope='006_ADAPTER_NOT_005_RESULT'))
    return images

def render_gt_section(folder):
    """Reuse frozen GT loader and exact section helper; select final state explicitly.

    Same two preset cases, same native GT XZ bbox-center plane and scale1 plots.
    REFINE_ACCEPTED is read in memory; parent P2 files/metrics remain untouched.
    """
    from gt005 import verify_freeze,load_gt
    verify_freeze();assert folder.parent.name in old.GT_SECTION_GROUPS
    final=final_state_info(folder);manifest=read(T6/'evidence/GT_MANIFEST.json');freeze_sha=sha(T6/'PREDICTION_FREEZE.json')
    assert manifest['prediction_freeze_sha256']==freeze_sha
    entry=next(x for x in manifest['entries']if x['group']==folder.parent.name);assert entry['status'].startswith('VERIFIED')
    scores=read(folder/'GT_SHAPE.json');assert scores['prediction_freeze_sha256']==freeze_sha
    assert final['state'] in scores['states'],'FINAL_STATE_GT_SCORE_MISSING'
    gt=load_gt(entry);origin=(gt['V'].min(0)+gt['V'].max(0))/2;normal=np.array([0.,1.,0.]);B=np.array([[1.,0.],[0.,0.],[0.,1.]])
    gtseg=(vis.section(gt['V'],gt['F'],normal,origin)-origin)@B
    states={'P0':dict(np.load(folder/'P0.npz')),final['state']:dict(np.load(final['path']))};points=[gtseg.reshape(-1,2)];rows=[]
    for mode in ['independent','fixed_P0']:
        row={}
        for state,m in states.items():
            score=scores['states'][state];M=np.asarray(score['T']if mode=='independent'else score['fixed_P0']['T'])
            assert np.allclose(M[:3,:3].T@M[:3,:3],np.eye(3),atol=1e-5)and abs(np.linalg.det(M[:3,:3])-1)<1e-5
            if mode=='fixed_P0':assert np.allclose(M,scores['states']['P0']['T'])
            V=m['V']@M[:3,:3].T+M[:3,3];material=(vis.section(V,m['F'],normal,origin)-origin)@B;cap=m['F_solid'][np.asarray(m['inferred_base_faces'],bool)];capseg=(vis.section(V,cap,normal,origin)-origin)@B
            row[state]=dict(material=material,cap=capseg,T=M);points.extend([material.reshape(-1,2),capseg.reshape(-1,2)])
        rows.append(row)
    pts=np.concatenate([p for p in points if len(p)]);lo=pts.min(0);hi=pts.max(0);pad=max(float(np.ptp(pts,axis=0).max())*.05,.05)
    fig,axes=vis.plt.subplots(1,2,figsize=(10.5,4.5),sharex=True,sharey=True)
    for ax,row,label in zip(axes,rows,['各状态独立 SE(3) 对齐，scale = 1','固定 P0 对齐变换：位姿漂移诊断']):
        ax.add_collection(vis.LineCollection(gtseg,colors='black',linewidths=1.6,label='Blender GT (all faces)'))
        for state,a in row.items():
            color=COL['P0'if state=='P0'else'P2'];name='P0'if state=='P0'else final['label']
            ax.add_collection(vis.LineCollection(a['material'],colors=color,linewidths=1.3,label=name));ax.add_collection(vis.LineCollection(a['cap'],colors=color,linewidths=.9,linestyles='dotted'))
        ax.set_xlim(lo[0]-pad,hi[0]+pad);ax.set_ylim(lo[1]-pad,hi[1]+pad);ax.set_aspect('equal');ax.grid(alpha=.15);ax.set(xlabel='GT native X − bbox center / mm',ylabel='GT native Z − bbox center / mm',title=label)
    handles,labels=axes[0].get_legend_handles_labels();fig.legend(handles,labels,loc='lower center',ncol=3,fontsize=8)
    fig.suptitle(folder.parent.name+' / JOINT\n独立形态对齐；不代表Ring绝对位姿；最终 '+final['label']+'\n固定GT原生XZ截面；点线=推断底盖；GT保留全原面',fontsize=9)
    fig.tight_layout(rect=(0,.10,1,.79));out=folder/'GT_SECTION.png';fig.savefig(out,dpi=120);vis.plt.close(fig)
    save(folder/'GT_SECTION_REVIEW.json',dict(prediction_freeze_sha256=freeze_sha,final_display_state=final['state'],final_prediction=asset(final['path']),P0=asset(folder/'P0.npz'),GT=asset(entry['mesh_path']),score=asset(folder/'GT_SHAPE.json'),section_origin_GT_native_mm=origin,section_normal_GT_native=normal,scope='aligned shape only, scale1; parent P2 unchanged',image=asset(out)))
    verify_freeze();return out

def build_gallery():
    p=old.build_gallery()
    for page in p.parent.glob('*.html'):
        s=page.read_text();s=s.replace('005 小试验','006 小试验').replace('005 HERO—Body 交替小试验','006 Body引导HERO与新增柄候选').replace('P0/P1/P2固定相机','P0/最终Body、HERO贴合前后固定相机').replace('来源复查','Body引导HERO贴合').replace('六个独立息肉；从003工作初始化开始。','六个独立息肉；从与005相同的003工作初始化开始。')
        if page.stem!='index':
            for result in sorted((T6/'runs/results'/page.stem).glob('*/RESULT.json')):
                folder=result.parent;info=final_state_info(folder);detail='<p>最终展示：'+vis.esc(info['label'])+'；状态文件 <a href="'+vis.relative(info['path'],p.parent)+'">'+vis.esc(info['path'].name)+'</a>。原 P2 和 RESULT 保持原始记录。</p>'
                if(folder/'REFINE.json').exists():detail+='<p><a href="'+vis.relative(folder/'REFINE.json',p.parent)+'">新增顶点受限重试：完整接受／拒绝记录</a></p>'
                scorefile=folder/'GT_SHAPE.json'
                if(T6/'PREDICTION_FREEZE.json').exists()and scorefile.exists():
                    score=read(scorefile);a=score.get('states',{}).get(info['state'],{}).get('independent')
                    if a:detail+='<p>最终 '+vis.esc(info['state'])+' 独立形态评分：mean '+format(a['symmetric_mean_mm'],'.5f')+' mm；P95 '+format(a['symmetric_p95_mm'],'.5f')+' mm。非绝对位姿评价。</p>'
                heading='<h2>'+vis.esc(folder.name)+'</h2>';s=s.replace(heading,heading+detail)
        page.write_text(s)
    return p

def self_test():
    old.self_test()
    C=np.eye(4);K=np.array([[80.,0,40.],[0,70.,35.],[0,0,1.]])
    V=np.array([[1.,2.,10.],[-2.,1.,9.],[0.,0.,11.]])
    params=dict(status='SCALAR',center=np.array([40.,35.]),scale=np.array([100.,100.]),centers=np.zeros((9,2)),coefficients_mm=np.zeros(9),scalar_mm=.03)
    after,delta=axial_field_vertices(V,C,K,params);a,za=project(V,K,C);b,zb=project(after,K,C)
    assert np.allclose(a,b,atol=1e-10)and np.allclose(zb-za,delta)
    unchanged,_=axial_field_vertices(V,C,K,{'status':'INSUFFICIENT'});assert np.array_equal(unchanged,V)
    print('006 native full-mesh axial field projection and no-op checks passed')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--group');p.add_argument('--configuration');p.add_argument('--self-test',action='store_true');p.add_argument('--gallery-only',action='store_true');p.add_argument('--gt-sections',action='store_true');a=p.parse_args()
    if a.self_test:self_test()
    elif a.gt_sections:
        for group in old.GT_SECTION_GROUPS:
            folder=T6/'runs/results'/group/'JOINT'
            if(folder/'GT_SHAPE.json').exists():render_gt_section(folder)
        print(build_gallery())
    else:
        if not a.gallery_only:
            for r in sorted((T6/'runs/results').glob('*/*/RESULT.json')):
                if a.group and r.parent.parent.name!=a.group:continue
                if a.configuration and r.parent.name!=a.configuration:continue
                render_configuration(r.parent);print('GALLERY',r.parent.parent.name,r.parent.name,flush=True)
        print(build_gallery())
