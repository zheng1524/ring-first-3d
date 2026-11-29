"""003 fixed-domain evaluation and thin reuse of the frozen 002 final gallery."""
from context003 import *
import argparse,csv,html,os
from observations import CFG
import visualize_revision as vis

STAGES=('original002','base_first','source_corrected','final')
LABELS=('原002','先裁工作体','来源校正后','最终细化')

def depth_metrics(z,fid,cap_faces,cz,D,b,raw_cut,corrected_cut):
 finite=np.isfinite(z)&(z>0)&(fid>=0)&(fid<len(cap_faces))
 cap=np.zeros(len(z),bool);cap[finite]=cap_faces[fid[finite]]
 hit=finite&~cap&(z<cz-CFG['cad_tolerance_mm'])
 err=np.abs(z[hit]+b-D[hit]);corrected=D-b
 return dict(fixed_N=len(z),valid_N=int(hit.sum()),invalid_N=int((~hit).sum()),no_intersection_N=int((~finite).sum()),cap_only_N=int(cap.sum()),model_CAD_occluded_N=int((finite&(z>=cz-CFG['cad_tolerance_mm'])).sum()),original_on_cut_side_N=int(raw_cut.sum()),corrected_on_cut_side_N=int(corrected_cut.sum()),bias_mm=float(b),MAE_mm=float(err.mean())if len(err)else None,p95_mm=float(np.percentile(err,95))if len(err)else None,status='EVALUABLE'if len(err)else'NOT_EVALUABLE',original_CAD_conflict_N=int((D>=cz-CFG['cad_tolerance_mm']).sum()),corrected_CAD_conflict_N=int((corrected>=cz-CFG['cad_tolerance_mm']).sum()),corrected_negative_Z_N=int((corrected<=0).sum()))

def select_frames(frames,limit=6):
 """Round-robin videos and roles; uniform positions within each fixed stratum."""
 strata=[]
 for case in sorted({f['case']for f in frames}):
  for role in ('FIT','HOLDOUT'):
   fs=sorted([f for f in frames if f['case']==case and f['role']==role],key=lambda f:(f.get('index',0),f['id']))
   if fs:strata.append(fs)
 counts=[0]*len(strata)
 for i in range(min(limit,sum(map(len,strata)))):
  j=next((j for j in range(i%len(strata),i%len(strata)+len(strata))if counts[j%len(strata)]<len(strata[j%len(strata)])),None)
  if j is not None:counts[j%len(strata)]+=1
 return [fs[int(i)] for fs,n in zip(strata,counts) for i in np.linspace(0,len(fs)-1,n).astype(int)]

def inputs(folder):
 folder=Path(folder);r=read(folder/'RESULT.json');up=r['upstream_result'];path=asset(up['path'],up['sha256'])['path']if isinstance(up,dict)else up
 old=old_load(path);frames,sources=old_views(old['record'])
 for f in frames:
  d=f['DXY_record'];f['DXY']=dict(d,available=d.get('selected')is not None,**(d.get('selected')or {}))
 return r,old,frames,sources

def mesh_metrics(body,p,b,frames,sources,plane,cad,cadscene,cad_frame,cad_source):
 bs=scene(body['V'],body['F_solid']);cap_faces=np.asarray(body['inferred_base_faces'],bool);projections=[];depth=[]
 for f,cz in zip(frames,cad_frame):
  z,fid=cast(bs,f['rays']);finite=np.isfinite(z)&(z>0)&(fid>=0)&(fid<len(cap_faces));pred=finite&(z<cz-CFG['cad_tolerance_mm']);target=f['target'].astype(bool)
  cap=np.zeros(len(z),bool);cap[finite]=cap_faces[fid[finite]]
  projections.append(dict(case=f['case'],frame=f['id'],role=f['role'],fixed_N=len(z),foreground_fixed_N=int(target.sum()),foreground_hit_N=int((target&pred).sum()),foreground_miss_N=int((target&~pred).sum()),false_positive_N=int((~target&pred).sum()),IoU=float((target&pred).sum()/max(1,(target|pred).sum())),inferred_cap_pixels_N=int((cap&pred).sum()),CAD_occluded_N=int((finite&~pred).sum())))
 for s,bi,cz in zip(sources,b,cad_source):
  z,fid=cast(bs,s['rays']);raw=corrected_points(s['rays'],s['D'],0);corrected=corrected_points(s['rays'],s['D'],bi)
  cut=np.zeros(len(z),bool)if plane is None else raw@plane[:3]+plane[3]<0
  ccut=np.zeros(len(z),bool)if plane is None else corrected@plane[:3]+plane[3]<0
  row=depth_metrics(z,fid,cap_faces,cz,s['D'],bi,cut,ccut);row.update(source_id=s['meta']['source_id'],case=s['meta']['case']);depth.append(row)
 signed=cadscene.compute_signed_distance(o3d.core.Tensor(body['V'].astype(np.float32)),nthreads=1).numpy()
 return dict(projections=projections,depth=depth,CAD=dict(vertex_N=len(signed),inside_vertex_N=int((signed<0).sum()),beyond_tolerance_vertex_N=int((signed< -CFG['cad_tolerance_mm']).sum()),penetration_max_mm=float(max(0,-signed.min()))if len(signed)else None,scope='vertices only; not exhaustive triangle collision'),GT='NOT_EVALUABLE')

def summarize(stage):
 rows=stage['depth'];projs=stage['projections'];out={k:sum(x[k]for x in rows)for k in ('fixed_N','valid_N','invalid_N','no_intersection_N','cap_only_N','original_on_cut_side_N','corrected_on_cut_side_N','model_CAD_occluded_N','corrected_CAD_conflict_N')}
 good=[x['MAE_mm']for x in rows if x['MAE_mm']is not None]
 out.update(source_N=len(rows),source_evaluable_N=len(good),source_balanced_MAE_mm=float(np.mean(good))if good else None,CAD_penetration_max_mm=stage['CAD']['penetration_max_mm'])
 for role in ('FIT','HOLDOUT'):
  pp=[x for x in projs if x['role']==role];out[role+'_frame_N']=len(pp);out[role+'_mean_IoU']=float(np.mean([x['IoU']for x in pp]))if pp else None
 return out

def evaluate_configuration(folder):
 folder=Path(folder);r,old,frames,sources=inputs(folder);base=read(folder/'BASE.json');oldr=old['record'];b0=np.array([x['b_mm']for x in oldr['bias']]);b1=np.array([x['b_mm']for x in r['bias']]);p0=np.array(oldr['p']);p1=np.array(r['p'])
 assert [x['source_id']for x in r['bias']]==[s['meta']['source_id']for s in sources], 'SOURCE_ORDER_CHANGED'
 plane=np.asarray(base['plane'])if r['base_applied']else None;plane0=np.asarray(old['base']['plane'])if oldr['base_applied']else None
 cad=dict(np.load(r['cad']['path']));cs=scene(cad['V'],cad['F']);cf=[cast(cs,f['rays'])[0]for f in frames];cd=[cast(cs,s['rays'])[0]for s in sources]
 work=dict(np.load(folder/'WORK_BODY.npz'));final=dict(np.load(folder/'BODY.npz'));stages={}
 for name,body,p,b,pl in zip(STAGES,[old['body'],work,work,final],[p0,p0,p0,p1],[b0,b0,b1,b1],[plane0,plane,plane,plane]):
  row=mesh_metrics(body,p,b,frames,sources,pl,cad,cs,cf,cd)
  row['analytic_check']=evaluate(p,b,frames,sources,pl,cad);row['summary']=summarize(row);stages[name]=row
 alignment=read(folder/'ALIGNMENT.json')
 for name in STAGES:
  overlap=alignment.get('overlap_before'if name in STAGES[:2]else'overlap_after',{})
  stages[name]['fixed_source_overlap']=overlap
  stages[name]['summary']['total_bias_saturated_N']=sum(abs(float(x))>.39 for x in (b0 if name in STAGES[:2]else b1))
  stages[name]['summary']['increment_bias_saturated_N']=0 if name in STAGES[:2]else sum(bool(x.get('near_increment_bound'))for x in alignment.get('sources',[]))
 fixed=[(s['meta']['source_id'],len(s['D']))for s in sources]
 assert all([(x['source_id'],x['fixed_N'])for x in stages[name]['depth']]==fixed for name in STAGES)
 files=[asset(folder/x)for x in ('RESULT.json','BODY.npz','WORK_BODY.npz','BASE.json','ALIGNMENT.json')]
 out=dict(group=r['group'],configuration=r['configuration'],coordinate_frame=r['coordinate_frame'],GT='NOT_EVALUABLE',protocol='Frozen 002 samples, source order, masks, cameras, CAD and qualified transforms. Invalid/cap/cut samples remain in fixed denominator. MAE conditional on valid hits; never compare it without invalid_N.',fixed_sources=[dict(source_id=s['meta']['source_id'],case=s['meta']['case'],fixed_N=len(s['D']))for s in sources],fixed_frames=[dict(case=f['case'],frame=f['id'],role=f['role'],fixed_N=len(f['rays']))for f in frames],stages=stages,alignment=read(folder/'ALIGNMENT.json'),files=files,code_sha256=sha(__file__))
 save(folder/'EVALUATION.json',out);return out

def render_configuration(folder):
 folder=Path(folder);r,old,fs,ss=inputs(folder);body=dict(np.load(folder/'BODY.npz'));base=read(folder/'BASE.json');plane=np.asarray(base['plane'])if base.get('plane')is not None else None
 cad=dict(np.load(r['cad']['path']));cs=scene(cad['V'],cad['F']);bs=scene(body['V'],body['F_solid']);selected=select_frames(fs)
 fig,axes=vis.plt.subplots(max(1,len(selected)),1,figsize=(9,5.8*max(1,len(selected))),squeeze=False)
 for ax,f in zip(axes[:,0],selected):vis.render_rgb_axis(ax,f,bs,cs)
 fig.suptitle(f"{r['group']} / {r['configuration']}\n紫：本帧二维主体；绿：最终主体可见投影\n{r['coordinate_frame']}；基底 {r['base_status']}；三维单位 mm；真实 GT 不可评价",fontsize=11,y=.995)
 fig.tight_layout(rect=(0,0,1,1-.14/max(1,len(selected))));fig.savefig(folder/'RGB_PROJECTIONS.png',dpi=110);vis.plt.close(fig)
 _geometry(r,folder,fs,ss,body,base,cad,plane,bs,cs)
 out=dict(selected_frames=[dict(case=f['case'],frame=f['id'],role=f['role'])for f in selected],files=[asset(folder/f)for f in ('RGB_PROJECTIONS.png','GEOMETRY_SECTIONS.png')],GT='NOT_EVALUABLE',code_sha256=sha(__file__))
 save(folder/'REVIEW.json',out);return out

def section_origin(body):
 return np.asarray(body['V'])[np.unique(body['F'])].mean(axis=0)

def _geometry(r,folder,fs,ss,body,base,cad,plane,bs,cs):
 raw=dict(np.load(folder/'CORRECTED_OBSERVATIONS.npz'));b=np.array([x['b_mm']for x in r['bias']]);meshes=vis.hero_meshes(ss,b)
 shown=[]
 for case in sorted({s['meta']['case']for s in ss}):
  same=[s for s in ss if s['meta']['case']==case];shown.extend([same[k]for k in np.unique(np.linspace(0,len(same)-1,min(2,len(same))).astype(int))])
 colors=['#d28b27','#008b99','#b85380','#6e68b0'];n=plane[:3]if plane is not None else fs[0]['C'][:3,2];n=n/np.linalg.norm(n);u=basis(n)[:,0];v=np.cross(n,u);center=np.array(r['p'][:3]);origin=section_origin(body);V=body['V'];F=body['F'];cap=body['F_solid'][body['inferred_base_faces']]
 missing=[]
 for s,bi in zip(ss,b):
  z,fid=cast(bs,s['rays']);cz=cast(cs,s['rays'])[0];finite=np.isfinite(z)&(fid>=0)&(fid<len(body['F_solid']));is_cap=np.zeros(len(z),bool);is_cap[finite]=body['inferred_base_faces'][fid[finite]];hit=finite&~is_cap&(z<cz-CFG['cad_tolerance_mm']);missing.extend(corrected_points(s['rays'],s['D'],bi)[~hit])
 missing=np.asarray(missing).reshape(-1,3);P=np.concatenate([x for x in (V,cad['V'],raw['raw_X'],raw['corrected_X'])if len(x)]);mid=(P.min(0)+P.max(0))/2;rad=max(np.ptp(P,axis=0).max()/2,3)*1.08
 fig=vis.plt.figure(figsize=(10,25));ax1=fig.add_subplot(411,projection='3d');ax2=fig.add_subplot(412,projection='3d');ax3=fig.add_subplot(413);ax4=fig.add_subplot(414)
 for ax,near in ((ax1,False),(ax2,True)):
  vis.show_mesh(ax,V,F,vis.COL['body'],.25);vis.show_mesh(ax,V,cap,vis.COL['cap'],.7);vis.show_mesh(ax,cad['V'],cad['F'],'#303030',.5,1500)
  for j,(RV,RF,CV)in enumerate(meshes):vis.show_mesh(ax,RV,RF,colors[j%len(colors)],.06,500);vis.show_mesh(ax,CV,RF,colors[j%len(colors)],.18,500)
  if len(missing):ax.scatter(*missing.T,s=6,c=vis.COL['missing'],marker='x',alpha=.5)
  if plane is not None:
   anchor=center-(center@n+plane[3])*n;radius=max(2,float(np.max(np.exp(np.array(r['p'])[6:]))));corners=anchor+np.array([[-1,-1],[1,-1],[1,1],[-1,1]])@np.c_[u,v].T*radius;ax.add_collection3d(vis.Poly3DCollection([corners],facecolor='#aaaaaa',alpha=.16));ax.quiver(*anchor,*n,length=2,color='#222222')
  lo,hi=mid-rad,mid+rad
  if near:
   rr=min(rad*.65,max(2,np.ptp(V,axis=0).max()*.35));focus=center if plane is None else center-(center@n+plane[3])*n;lo=focus-rr;hi=focus+rr
  ax.set_xlim(lo[0],hi[0]);ax.set_ylim(lo[1],hi[1]);ax.set_zlim(lo[2],hi[2]);ax.set_box_aspect((1,1,1));ax.view_init(18,-65);ax.set(xlabel='X / mm',ylabel='Y / mm',zlabel='Z / mm',title='全范围：固定毫米尺度'if not near else'基底邻域近景')
 for ax,normal,B,label in ((ax3,v,np.c_[u,n],'沿基底法向的真实三角面剖面'),(ax4,n,np.c_[u,v],'平行基底的真实三角面剖面')):
  for VV,FF,col,lw in ((V,F,vis.COL['body'],1.5),(V,cap,vis.COL['cap'],2),(cad['V'],cad['F'],'#303030',.7)):
   seg=vis.section(VV,FF,normal,origin);ax.add_collection(vis.LineCollection((seg-origin)@B,colors=col,linewidths=lw))
  for j,(RV,RF,CV)in enumerate(meshes):
   for VV,style,alpha in ((RV,'dashed',.3),(CV,'solid',.85)):
    seg=vis.section(VV,RF,normal,origin);ax.add_collection(vis.LineCollection((seg-origin)@B,colors=colors[j%len(colors)],linewidths=.8,linestyles=style,alpha=alpha))
  if ax is ax3 and plane is not None:ax.axhline(-(origin@n+plane[3]),color='#333333',ls='--',lw=.8)
  if len(missing):
   close=missing[abs((missing-origin)@normal)<.3]
   if len(close):ax.scatter(*((close-origin)@B).T,s=8,c=vis.COL['missing'],marker='x')
  ax.autoscale();ax.set_aspect('equal');ax.set(xlabel='截面水平 / mm',ylabel='截面垂直 / mm',title=label+'\n截面点：保留面顶点均值 '+np.array2string(origin,precision=2)+' mm');ax.grid(alpha=.2)
 for j,s in enumerate(shown):ax4.plot([],[],color=colors[j%len(colors)],label=f"S{j+1}: {s['meta']['source_id']}")
 if shown:ax4.legend(fontsize=6,loc='upper left')
 fig.suptitle(f"{r['group']} / {r['configuration']}\n{r['coordinate_frame']}；{r['base_status']}；单位 mm；真实 GT 不可评价\n绿：最终主体；紫：推断底盖；黑：CAD；来源各色（Raw 淡虚线 / 校正实线）\n深红× 未解释 {len(missing)}/{sum(len(s['D'])for s in ss)}；每视频均匀显示2来源，数值保留全部",fontsize=11,y=.997)
 fig.tight_layout(rect=(0,0,1,.95));fig.savefig(folder/'GEOMETRY_SECTIONS.png',dpi=105);vis.plt.close(fig)

def build_gallery():
 root=T/'gallery';root.mkdir(exist_ok=True);rows=[];links=[]
 for group in sorted((T/'runs/results').iterdir()):
  if not group.is_dir():continue
  parts=[]
  for result in sorted(group.glob('*/RESULT.json')):
   folder=result.parent;r=read(result);evpath=folder/'EVALUATION.json';review=folder/'REVIEW.json'
   if not evpath.exists():continue
   ev=read(evpath);parts.append('<h2>'+vis.esc(r['configuration'])+'</h2><p>'+vis.esc(r['coordinate_frame'])+'；真实 GT 不可评价。中间阶段仅见数值文件。</p>')
   parts.append('<p><a href="'+vis.relative(evpath,root)+'">完整固定分母评价</a> · <a href="'+vis.relative(folder/'ALIGNMENT.json',root)+'">全部来源校正证据</a></p>')
   if review.exists():
    for image in ('RGB_PROJECTIONS.png','GEOMETRY_SECTIONS.png'):parts.append('<img loading="lazy" src="'+vis.relative(folder/image,root)+'" style="width:100%;height:auto">')
   for stage,label in zip(STAGES,LABELS):rows.append(dict(group=r['group'],configuration=r['configuration'],coordinate_frame=r['coordinate_frame'],stage=stage,stage_zh=label,**ev['stages'][stage]['summary']))
  if not parts:continue
  oldpage=BASE_T/'runs/results'/group.name/'index.html';parts.insert(0,'<p><a href="'+vis.relative(oldpage,root)+'">002 冻结图集与完整 DXY 过程</a></p>')
  path=root/(group.name+'.html');path.write_text(vis.page(group.name+' / 003 最终结果',''.join(parts)),encoding='utf-8');links.append('<li><a href="'+vis.esc(path.name)+'">'+vis.esc(group.name)+'</a></li>')
 (root/'index.html').write_text(vis.page('003 截断优先与多 HERO 相对对齐','<p>仅最终结果图；mm；LOCAL / JOINT 按各配置标识；真实 GT 不可评价。四阶段数值及失败分母完整保留。</p><p><a href="../evidence/EVALUATION_SUMMARY.csv">全组数值表 CSV</a></p><ul>'+''.join(links)+'</ul>'),encoding='utf-8')
 (T/'evidence').mkdir(exist_ok=True)
 if rows:
  with (T/'evidence/EVALUATION_SUMMARY.csv').open('w',newline='',encoding='utf-8-sig')as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 save(T/'evidence/EVALUATION_SUMMARY.json',dict(rows=rows,configuration_N=len(rows)//4,GT='NOT_EVALUABLE'))
 return root/'index.html'

if __name__=='__main__':
 pa=argparse.ArgumentParser();pa.add_argument('--group');pa.add_argument('--configuration');pa.add_argument('--render',action='store_true');pa.add_argument('--gallery-only',action='store_true');pa.add_argument('--no-gallery',action='store_true');args=pa.parse_args()
 if not args.gallery_only:
  for result in sorted((T/'runs/results').glob('*/*/RESULT.json')):
   if args.group and result.parent.parent.name!=args.group:continue
   if args.configuration and result.parent.name!=args.configuration:continue
   evaluate_configuration(result.parent)
   if args.render:render_configuration(result.parent)
   print('REVIEW',result.parent.parent.name,result.parent.name,flush=True)
 if not args.no_gallery:build_gallery()
