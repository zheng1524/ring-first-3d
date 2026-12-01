"""Morphology audit only. No new tube/head fit; distance is not a part classifier."""
from common022 import *
from connections019 import wall_clusters
from scipy.spatial import cKDTree
from fit019 import load_fit
from figures019 import render,VIEWS
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.font_manager import FontProperties
from PIL import Image
import cv2
OUT=TASK22/'parts_review'
PALETTE=np.array([[165,172,180,255],[36,119,213,255],[234,177,65,255]],np.uint8)

def morph_masks(angle,error,noise,conflict):
 finite=np.isfinite(angle)&np.isfinite(error);trusted=finite&(noise<.12)&~conflict
 head=trusted&(angle<=25)&(error<=1.5)
 seeds=trusted&(angle>35)&(error>1.0)
 return head,seeds,trusted&~head

def frame_panel(ax,v,surface,classes):
 f=v['frame'];assert sha(f['RGB'])==f['RGB_sha256'];rgb=cv2.imread(f['RGB'])[:,:,::-1]/255;H,W=v['labels'].shape;yy,xx=np.mgrid[:H,:W];uv=np.c_[xx.ravel(),yy.ravel()];z,fi,_=geo.cast(scene(surface['V'],surface['F']),uv,np.array(f['K']),np.array(f['C']));valid=np.isfinite(z)&(z<v['ring']['z'].ravel()-.01);ii=np.flatnonzero(valid);flat=rgb.reshape(-1,3).copy();labels=classes[fi[ii]];alpha=np.choose(labels,[.10,.72,.28]);flat[ii]=(1-alpha[:,None])*flat[ii]+alpha[:,None]*PALETTE[labels,:3]/255;im=flat.reshape(H,W,3);ax.imshow(im);ax.axis('off');short=f['case'].rsplit('_',1)[-1]+'/'+f['id'];ax.set_title('真实 FIT '+short+'\n蓝=独立形态候选；黄=未定；保留原帧坐标',fontsize=11)
 return dict(frame=f['case']+'/'+f['id'],RGB_path=f['RGB'],RGB_sha256=sha(f['RGB']),K=f['K'],C=f['C'],visible_faces_N=len(np.unique(fi[ii])),visible_candidate_px=int((labels==1).sum()),GT_projected=False)

def main():
 verify_prediction(TASK22/'run');verify_prediction(TASK22/'retry/run');rows=[];manifest=[];cfg=read(TASK22/'run/CONFIG.json')
 for case in CASES:
  f=TASK22/'run'/case['id'];dest=OUT/case['id'];dest.mkdir(exist_ok=True);S=dict(np.load(f/'AB_SURFACE.npz'));X=dict(np.load(f/'FEATURES.npz'));H=dict(np.load(f/'HEAD.npz'));D=dict(np.load(OUT/(case['id']+'_DESCRIPTORS.npz')));head,seeds,domain=morph_masks(D['normal_angle_deg'],D['relative_curvature_error'],X['local_noise_mm'],X['source_conflict']);groups,_=wall_clusters(X,H,cfg,candidate_mask=domain);labels=np.full(len(head),2,int);labels[head]=0;partids=np.full(len(head),-1,int);records=[]
  for j,g in enumerate(groups):
   ids=g['ids'];ns=int(seeds[ids].sum());angle=float(np.median(D['normal_angle_deg'][ids]));error=float(np.median(D['relative_curvature_error'][ids]));fraction=g['area_mm2']/float(X['total_area_mm2']);candidate=ns>=8 and angle>35 and error>1 and fraction<.25
   if candidate:labels[ids]=1;partids[ids]=j
   r=dict(region=j,status='INDEPENDENT_MORPHOLOGY_CANDIDATE' if candidate else 'UNDETERMINED',sample_N=len(ids),seed_N=ns,sampled_area_mm2=g['area_mm2'],HERO_area_fraction=fraction,normal_angle_median_deg=angle,curvature_relative_error_median=error,observed_curvature_median=np.median(X['curvature'][ids],axis=0),head_curvature_median=np.median(D['curvature_head'][ids],axis=0),signed_distance_quantiles_mm=np.percentile(D['distance_mm'][ids],[10,50,90]),center_common_mm=X['P'][ids].mean(0),PCA_sigmas_mm=np.sqrt(np.linalg.eigvalsh(np.cov(X['P'][ids].T))),source_sample_N={s:int((X['owner'][ids]==k).sum()) for k,s in enumerate(['A','B'])},component_ids=np.unique(D['component'][ids]));records.append(r)
  centers=S['V'][S['F']].mean(1);faceclass=np.full(len(S['F']),2,int);facepart=np.full(len(S['F']),-1,int)
  for owner in [0,1]:
   ref=np.flatnonzero(X['owner']==owner);destids=np.flatnonzero(S['face_source']==owner);_,nn=cKDTree(X['P'][ref]).query(centers[destids]);faceclass[destids]=labels[ref[nn]];facepart[destids]=partids[ref[nn]]
  mesh=trimesh.Trimesh(S['V'],S['F'],process=False);area=mesh.area_faces
  for r in records:
   selected=facepart==r['region'];r['original_face_area_mm2']=float(area[selected].sum());r['original_source_area_mm2']={s:float(area[selected&(S['face_source']==k)].sum()) for k,s in enumerate(['A','B'])}
   if selected.any():
    export(dest/('part_%02d.ply'%r['region']),dict(V=S['V'],F=S['F'][selected]),np.tile(PALETTE[1],(int(selected.sum()),1)))
    adj=mesh.face_adjacency;r['adjacency_to_head_consistent_faces_N']=int(np.sum((selected[adj[:,0]]&(faceclass[adj[:,1]]==0))|(selected[adj[:,1]]&(faceclass[adj[:,0]]==0))));r['adjacency_to_unknown_faces_N']=int(np.sum((selected[adj[:,0]]&(faceclass[adj[:,1]]==2))|(selected[adj[:,1]]&(faceclass[adj[:,0]]==2))))
  export(dest/'HERO_PARTS.ply',S,PALETTE[faceclass]);export(dest/'FROZEN_HEAD.ply',H,np.tile([91,155,136,255],(len(H['F_solid']),1)));np.savez_compressed(dest/'PARTS_MAPPING.npz',face_class=faceclass,face_part=facepart,original_face_id=S['original_face_id'],face_source=S['face_source'],original_vertex_id=S['original_vertex_id'],sample_class=labels,sample_part=partids,sample_normal_angle_deg=D['normal_angle_deg'],sample_curvature_relative_error=D['relative_curvature_error'],sample_signed_distance_mm=D['distance_mm']);save(dest/'REGIONS.json',records)
  candidates=[r for r in records if r['status']=='INDEPENDENT_MORPHOLOGY_CANDIDATE'];summary=dict(case=case['id'],candidate_regions_N=len(candidates),candidate_original_area_mm2=float(area[faceclass==1].sum()),head_continuous_original_area_mm2=float(area[faceclass==0].sum()),unknown_original_area_mm2=float(area[faceclass==2].sum()),total_original_area_mm2=float(area.sum()),sources=read(f/'SOURCES.json'),source_independence=read(f/'INPUT.json')['source_independence'],candidate_regions=candidates,formal_result='unchanged 021 head',new_tube_fits_N=0,new_head_fits_N=0,GT_used=False,HOLDOUT_used=False,anatomical_stalk_status='NOT_CONFIRMED',rule='joint morphology and localized spatial distribution; signed distance is descriptive only');save(dest/'SUMMARY.json',summary);rows.append(summary)
  # Two actual FIT views, plus three common-scale orthographic views and a joint-evidence plot.
  views=load_fit(f,cfg)['views'];sources=read(f/'SOURCES.json');first=next(v for v in views if v['frame']['case']==sources[0]['video'] and int(v['frame']['id'].split('_')[-1])==sources[0]['target_raw']);parents=set(sum([list(map(tuple,s['parents'])) for s in sources],[]));center=H['V'].mean(0);a=np.array(first['frame']['C'])[:3,3]-center;a/=np.linalg.norm(a)
  def angle(v):
   d=np.array(v['frame']['C'])[:3,3]-center;return float(np.degrees(np.arccos(np.clip(a@d/np.linalg.norm(d),-1,1))))
  pool=[v for v in views if (v['frame']['case'],int(v['frame']['id'].split('_')[-1])) not in parents];second=max(pool,key=angle);fig,axes=plt.subplots(2,3,figsize=(18,12));fig.suptitle(case['id']+'｜先识别相对主体独立的形态，不把残差当成柄',fontsize=20,y=.977,fontweight='bold');fig.text(.5,.94,'头部与HERO均冻结；不新拟合柱体。蓝色只表示待检验附属形态，不能证明柄、背侧宽度或根部连接。',ha='center',fontsize=12);frame_records=[frame_panel(axes[0,0],first,S,faceclass),frame_panel(axes[1,0],second,S,faceclass)];R=np.load(f/'A_NATIVE.npz')['C'][:3,:3];P=np.r_[S['V'],H['V']]@R;c=(P.min(0)+P.max(0))/2;width=float(np.ptp(P,axis=0).max()*1.22);m=mesh.copy();m.visual.face_colors=PALETTE[faceclass];m.vertices=m.vertices@R-c;hm=trimesh.Trimesh(H['V']@R-c,H['F_solid'],process=False);hm.visual.face_colors=np.tile([91,155,136,255],(len(hm.faces),1));sc=scene(m.vertices,m.faces);hs=scene(hm.vertices,hm.faces)
  for ax,view in zip([axes[0,1],axes[0,2],axes[1,1]],[VIEWS[0],VIEWS[2],VIEWS[1]]):
   hero,_=render(m,sc,view,width,600);body,_=render(hm,hs,view,width,600);visible=np.any(hero<.995,axis=2);im=.18*body+.82;im[visible]=.92*hero[visible]+.08*im[visible];ax.imshow(im,extent=(-width/2,width/2,-width/2,width/2));ax.set_title(view[0]+'｜同尺度原HERO + 淡绿头部',fontsize=11);ax.set_xlabel('mm');ax.set_ylabel('mm');ax.set_aspect('equal')
  ax=axes[1,2]
  for k,name in [(0,'与头部连续'),(2,'证据不足'),(1,'独立形态候选')]:
   ids=labels==k;ax.scatter(D['distance_mm'][ids],D['normal_angle_deg'][ids],s=6,c=[PALETTE[k,:3]/255],alpha=.5,label=name,rasterized=True)
  ax.set_xlabel('到头部的有符号距离 / mm（只描述，不作筛选）');ax.set_ylabel('相对头部法向夹角 / °');ax.grid(alpha=.16);ax.set_title('近邻曲面可仍属头部；蓝点还须曲率不同且聚集',fontsize=10);ax.legend(fontsize=9,loc='best');fig.legend(handles=[Patch(color=PALETTE[0,:3]/255,label='与头部连续形态'),Patch(color=PALETTE[1,:3]/255,label='相对独立形态候选'),Patch(color=PALETTE[2,:3]/255,label='证据不足'),Patch(color='#5b9b88',label='冻结头部（淡色示意）')],loc='lower center',bbox_to_anchor=(.5,.045),ncol=4,frameon=False,fontsize=11);fig.text(.5,.025,f"三个正交图共用 {width:.2f} mm 视野；独立形态候选 {summary['candidate_original_area_mm2']:.2f} mm²；完整原面分母 {summary['total_original_area_mm2']:.2f} mm²。源身份与原面ID保留。",ha='center',fontsize=10);fig.text(.5,.009,'归类为探索性几何判断，不是柄部语义标签。区域边界、单侧法向及遮挡仍有不确定性；不跨空隙连接。',ha='center',fontsize=10);fig.subplots_adjust(left=.035,right=.985,top=.89,bottom=.11,wspace=.23,hspace=.29);path=OUT/(case['id']+'_PARTS.png');fig.savefig(path,dpi=150);plt.close(fig);save(dest/'VIEWS.json',dict(frames=frame_records,complementary_angle_deg=angle(second),common_orthographic_width_mm=width,rotation=R,center=c,original_shapes_unchanged=True));manifest.append(dict(path=str(path.relative_to(TASK22)),sha256=sha(path)));print(case['id'],[(r['region'],r['original_face_area_mm2'],r['normal_angle_median_deg']) for r in candidates],flush=True)
 save(OUT/'SUMMARY.json',rows);table(OUT/'SUMMARY.csv',[{k:v for k,v in r.items() if k not in ['sources','candidate_regions']} for r in rows]);save(OUT/'FIGURES.json',manifest);save(OUT/'RECEIPT.json',dict(UTC=now(),head_source='021 AB_2D',new_tube_fits_N=0,new_head_fits_N=0,GT_used=False,HOLDOUT_used=False,previous_attempts_stopped=True,code_sha256=sha(__file__),plan_sha256=sha(OUT/'PLAN.md')));verify_prediction(TASK22/'run');verify_prediction(TASK22/'retry/run')
if __name__=='__main__':main()
