"""Actual mesh rendering and source-hashed RGB; common mm viewport within each case."""
from common021 import *
from evaluate021 import verify,held_arcs
from evaluate019 import held_views
from fit019 import load_fit
from arcs021 import real_arcs
from figures019 import render,VIEWS,blend,load_mesh,OLD as RENDERER
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import cv2,argparse
BLUE=np.array([100,128,168,255]);GREEN=np.array([63,154,127,255]);PURPLE=np.array([151,112,187,255])

def rejected_trace(folder):
 attempts=read(folder/'registration/ATTEMPTS.json');r=max(attempts,key=lambda a:a['unique_area_mm2']);s=next(s for s in read(folder/'SOURCES.json') if s['source_id']==r['source_id']);m=dict(np.load(folder/s['file']));m['V']=geo.apply_axial(m['V'],m['C'],r['increment_mm']);m=attach(m);selected=read(folder/'registration/SELECTED.json');refs=[attach(dict(np.load(folder/x['file']))) for x in selected];cfg=read(folder.parent/'CONFIG018.json');owners=[geo.ownership(a,m,cfg) for a in refs];keep=trusted_new_mask(owners);area=trimesh.Trimesh(m['V'],m['F'],process=False).area_faces;np.testing.assert_allclose(area[keep].sum(),r['unique_area_mm2'],atol=1e-8)
 d=dict(V=m['V'],F=m['F'][keep]);export(folder/'delivery/REJECTED_C_NOVEL_ONLY.ply',d,np.tile([214,65,102,255],(keep.sum(),1)));np.savez_compressed(folder/'evaluation/REJECTED_C_TRACE.npz',original_face_id=m['original_face_id'][keep],original_vertex_id=m['original_vertex_id'],retained_candidate_face_index=np.flatnonzero(keep),V=m['V'],F=m['F'][keep]);save(folder/'evaluation/REJECTED_C_TRACE.json',dict(source=s['source_id'],target=s['target_raw'],parents=s['parents'],unique_area_mm2=r['unique_area_mm2'],conflict_area_mm2=r['conflict_area_mm2'],reasons=r['reasons'],status='REJECTED_DIAGNOSTIC_NOT_ADOPTED_NOT_FITTED',actual_multi_C_D_trace='NOT_APPLICABLE_NO_ADOPTED_C_OR_D; synthetic merge regression only',input_sha256=sha(folder/s['file']),increment_mm=r['increment_mm']));return r

def setup(folder):
 cells=read(folder/'heads/CELLS.json');meshes=dict(hero=load_mesh(folder/'delivery/AB_surface.ply'),old=load_mesh(folder/'heads/AB_BASE/head.ply',BLUE),new=load_mesh(folder/'heads'/cells['AB_2D']/'head.ply',GREEN),gt=load_mesh(folder/'delivery/GT_display.ply',PURPLE));trace=rejected_trace(folder);meshes['rejected']=load_mesh(folder/'delivery/REJECTED_C_NOVEL_ONLY.ply');R=np.load(folder/'AB_CAMERAS.npz')['C'][0,:3,:3];allV=np.concatenate([m.vertices@R for m in meshes.values()]);center=(allV.min(0)+allV.max(0))/2;width=float(np.ptp(allV,axis=0).max()*1.2);images={};checks={}
 for key,m in meshes.items():
  z=m.copy();z.vertices=z.vertices@R-center;sc=scene(z.vertices,z.faces);result=[render(z,sc,v,width,500) for v in [VIEWS[0],VIEWS[3]]];images[key]=[r[0] for r in result];checks[key]=[r[1] for r in result]
 save(folder/'evaluation/RENDER_CAMERA.json',dict(rotation_common_to_A=R,center_A_mm=center,width_mm=width,panel_pixels=500,mm_per_pixel=width/500,views=[VIEWS[0],VIEWS[3]],mesh_sha256={k:sha(folder/'delivery'/v) for k,v in [('hero','AB_surface.ply'),('gt','GT_display.ply')]},checks=checks,renderer=str(RENDERER),renderer_sha256=sha(RENDERER),GT_pose='baseline full-GT independent shape pose, same-side candidate for flat cases; deployment pose unknown'))
 return images,width,trace

def mesh_panel(ax,im,width,title):
 ax.imshow(im,extent=(-width/2,width/2,-width/2,width/2));ax.axis('off');ax.set_title(title,fontsize=11);scale=max(s for s in [.1,.2,.5,1,2,5,10,20] if s<width*.2);x=-.44*width;y=-.44*width;ax.plot([x,x+scale],[y,y],c='#334155',lw=2);ax.text(x+scale/2,y+.025*width,f'{scale:g} mm',fontsize=9,ha='center')

def real_panel(ax,v,m,color,title,arcs=True):
 f=v['frame'];assert sha(f['RGB'])==f['RGB_sha256'];rgb=cv2.imread(f['RGB'])[:,:,::-1]/255.;labels=v['labels'];r=ray_map(m['V'],m['F_solid'],np.array(f['K']),np.array(f['C']),labels.shape);vis=r['valid']&(r['z']<v['ring']['z']-.01);known=~v['unknown'];bg=(labels==0)&known;fg=(labels==1)&known;rgb[vis]=.77*rgb[vis]+.23*color[:3]/255.;rgb[vis&bg]=.45*rgb[vis&bg]+.55*np.array([1.,.18,.18]);ax.imshow(rgb)
 if vis.any():ax.contour(vis,levels=[.5],colors=[color[:3]/255.],linewidths=1.1)
 if v['ring']['valid'].any():ax.contour(v['ring']['valid'],levels=[.5],colors=['#f6cb48'],linewidths=.65)
 a,_=real_arcs(f,labels)
 if arcs:
  if len(a['uv']):ax.scatter(*a['uv'].T,s=3,c='#32f2cf',linewidths=0)
  if len(a['Q']):ax.scatter(*a['Q'].T,s=1.5,c='#c5c5c5',linewidths=0,alpha=.6)
  if len(a['suspected']):ax.scatter(*a['suspected'].T,s=2,c='#f2a33c',linewidths=0)
 domain=(labels>0)|vis;y,x=np.nonzero(domain);box=[max(0,x.min()-15),min(labels.shape[1],x.max()+15),max(0,y.min()-15),min(labels.shape[0],y.max()+15)];ax.set_xlim(box[:2]);ax.set_ylim(box[3],box[2]);ax.axis('off');ax.set_title(title+f'\nFG {(vis&fg).sum()}/{fg.sum()} · BG {(vis&bg).sum()} px',fontsize=10)
 return dict(frame=f['case']+'/'+f['id'],RGB_sha256=sha(f['RGB']),crop=box,known_foreground_N=int(fg.sum()),covered_N=int((vis&fg).sum()),background_N=int((vis&bg).sum()),GT_projected=False)

def detail(run,case):
 f=run/case;im,w,tr=setup(f);cfg=read(run/'CONFIG021.json');fit=load_fit(f,cfg)['views'];held=held_arcs(f,held_views(f));sel=read(f/'arcs/SELECTION.json');chosen=sel['selected_indices'];angles=np.array(sel['all_ray_angles_deg']);ii,jj=max([(i,j) for i in chosen for j in chosen],key=lambda p:angles[p]);cells=read(f/'heads/CELLS.json');old=dict(np.load(f/'heads/AB_BASE/HEAD.npz'));new=dict(np.load(f/'heads'/cells['AB_2D']/'HEAD.npz'));rows=[r for r in read(run/'RESULTS.json') if r['case']==case];a,b=rows[:2];heldv=next((v for v in held if v['frame']['id']=='raw_000685'),held[-1]);g=read(f/'evaluation/GT.json')
 fig,axes=plt.subplots(3,4,figsize=(21,16));fig.subplots_adjust(left=.025,right=.985,top=.89,bottom=.09,hspace=.25,wspace=.10)
 mesh_panel(axes[0,0],im['hero'][0],w,'实际冻结 HERO：A 蓝 / B 橙\n无合格 C/D，第二行引用第一行')
 mesh_panel(axes[0,1],blend(im['old'][0],im['gt'][0],.65,.35),w,'双源基线 + 固定展示 GT（紫）\n前视 / 同一毫米尺度')
 mesh_panel(axes[0,2],blend(im['new'][0],im['gt'][0],.65,.35),w,'二维更新 + 同一 GT（紫）\n前视 / 不重新摆位')
 mesh_panel(axes[0,3],blend(blend(im['old'][1],im['new'][1]),im['gt'][1],.7,.3),w,'侧视：蓝灰基线 / 绿更新 / 紫 GT\nGT 仅独立刚体形状对照')
 manifest=[]
 for offset,index in enumerate([ii,jj]):
  v=fit[index];label=v['frame']['case'].split('_')[-1]+'/'+v['frame']['id'];manifest.append(real_panel(axes[1,offset*2],v,old,BLUE,'FIT '+label+' · 基线'));manifest.append(real_panel(axes[1,offset*2+1],v,new,GREEN,'同帧 · 二维更新'))
 manifest.append(real_panel(axes[2,0],heldv,old,BLUE,'留出 '+heldv['frame']['case'].split('_')[-1]+'/'+heldv['frame']['id']+' · 基线'));manifest.append(real_panel(axes[2,1],heldv,new,GREEN,'同一真实留出 · 二维更新'))
 mesh_panel(axes[2,2],blend(im['hero'][0],im['rejected'][0],.75,.25),w,f'诊断：最大独有区候选原帧 {tr["target_raw"]}\n洋红 {tr["unique_area_mm2"]:.2f} mm²，未纳入 / 未拟合')
 ax=axes[2,3];ax.axis('off');lines=[f'选中 FIT 最大夹角 {sel["selected_max_angle_deg"]:.2f}°',f'本页两帧夹角 {angles[ii,jj]:.2f}°',f'全 FIT 最大夹角 {sel["all_max_angle_deg"]:.2f}°','',f'长轴 {max(a["axes_full_mm"]):.2f} → {max(b["axes_full_mm"]):.2f} mm',f'体积 {a["volume_mm3"]:.1f} → {b["volume_mm3"]:.1f} mm³',f'共同头部包含 {a["AB_head_inclusion"]:.3f} → {b["AB_head_inclusion"]:.3f}',f'留出头缘绝对误差',f'{a["HOLDOUT_edge_absolute_mean_px"]:.2f} → {b["HOLDOUT_edge_absolute_mean_px"]:.2f} px',f'独立 GT 双向均值',f'{a["GT_symmetric_mean_mm"]:.3f} → {b["GT_symmetric_mean_mm"]:.3f} mm','',f'候选冲突面积 {tr["conflict_area_mm2"]:.2f} mm²','未因有独有区而强行接入','GT 朝向多解：'+str(g['nearoptimal_rotation_spread_deg']>30)]
 ax.text(.02,.98,'\n'.join(lines),va='top',fontsize=12)
 fig.suptitle('TASK-021｜'+case+'：冻结来源、真实头缘与共享头部更新',fontsize=22,fontweight='bold',y=.97);fig.text(.5,.925,'六例统一策略；本例仅两源。紫色 GT 由双源基线一次确定展示摆位；不用于真实相机投影。',ha='center',fontsize=13)
 fig.text(.5,.055,'真实图：青点=入选真实边缘（头缘代理，Ip20可能混入柄端）；灰点=补弧（权重0）；橙点=未入选真实边缘；黄线=Ring；红色=背景越界。',ha='center',fontsize=11);fig.text(.5,.029,'三维图来自实际 PLY。候选洋红区仅用于解释拒绝；正式新增可信面积为0。GT完整表面可能含柄；无根部/最低点强制对齐。',ha='center',fontsize=11)
 out=run.parent/'figures';out.mkdir(exist_ok=True);fig.savefig(out/(case+'_DETAIL.png'),dpi=135);plt.close(fig);save(out/(case+'_DETAIL.json'),dict(real_frames=manifest,FIT_pair_angle_deg=angles[ii,jj],GT=g['side'],prediction_frozen=True))

def overview(run):
 fig,axes=plt.subplots(4,6,figsize=(27,18));fig.subplots_adjust(left=.035,right=.99,top=.91,bottom=.06,hspace=.25,wspace=.04);cfg=read(run/'CONFIG021.json')
 for r,case in enumerate(CASES[2:]):
  f=run/case['id'];im,w,tr=setup(f);cells=read(f/'heads/CELLS.json');m=dict(np.load(f/'heads'/cells['AB_2D']/'HEAD.npz'));held=held_arcs(f,held_views(f));no=(f/'heads/NO_2D_UPDATE.json').exists();g=read(f/'evaluation/GT.json')
  entries=[(im['hero'][0],case['id']+'\nA/B 两源，C/D 未纳入'),(blend(im['old'][0],im['gt'][0]),'基线前视 + GT'),(blend(im['new'][0],im['gt'][0]),'更新前视 + GT' if not no else '无足够真实头缘：保留基线'),(blend(im['old'][1],im['gt'][1]),'基线侧视 + GT'),(blend(im['new'][1],im['gt'][1]),'更新侧视 + GT')]
  for col,(pic,title) in enumerate(entries):mesh_panel(axes[r,col],pic,w,title)
  v=held[-1];real_panel(axes[r,5],v,m,GREEN,'留出 '+v['frame']['case'].split('_')[-1]+'/'+v['frame']['id'])
  if g['side'].get('score_pose_flipped'):axes[r,1].text(.5,-.03,'主分数最佳姿态翻底；图用同侧候选',ha='center',transform=axes[r,1].transAxes,color='#a72848',fontsize=9)
 fig.suptitle('TASK-021｜其余四例紧凑对照：每行共用毫米尺度与基线确定的 GT 摆位',fontsize=23,fontweight='bold');fig.text(.5,.025,'蓝灰=基线；绿=二维更新；紫=GT。扁平病例检查同侧；主评分仍保留各结果独立最佳刚体姿态。真实图无 GT 投影。',ha='center',fontsize=13);fig.savefig(run.parent/'figures/OTHER_FOUR_OVERVIEW.png',dpi=135);plt.close(fig)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,default=TASK21/'run');a=p.parse_args();verify(a.run)
 for c in CASES[:2]:detail(a.run,c['id']);print(c['id'],'FIGURE_READY',flush=True)
 overview(a.run);verify(a.run)
