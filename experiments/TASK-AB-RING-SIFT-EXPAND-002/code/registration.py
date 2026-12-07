"""Shared trusted-surface placement and fixed-plane registration diagnostics.

No new reconstruction, ICP, shape correction or source selection by appearance.
"""
from __future__ import annotations
import sys,traceback
from pathlib import Path
import numpy as np
import trimesh
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import TASK,read,save,sha,array_sha
from assets import Assets
from solve_batch import load_frozen

METHODS=('Ring_first','SIFT')
COLORS=('#2477b5','#e58125')
DISPLAY_VERTICES_PER_SOURCE=2000


def place(V,C):
 C=np.asarray(C);return np.asarray(V)@C[:3,:3].T+C[:3,3]


def cubic_bounds(arrays):
 xyz=np.concatenate([np.asarray(a).reshape(-1,3) for a in arrays if np.asarray(a).size])
 low,high=xyz.min(0),xyz.max(0);center=(low+high)/2;radius=max(float(np.max(high-low))*.54,1.)
 return center-radius,center+radius


def section_segments(V,F,y):
 mesh=trimesh.Trimesh(vertices=V,faces=F,process=False)
 return trimesh.intersections.mesh_plane(mesh,plane_normal=[0,1,0],plane_origin=[0,y,0])


def camera_ok(C):
 if C is None:return False
 C=np.asarray(C,float)
 return C.shape==(4,4) and np.isfinite(C).all()


def ring_reference(frame,Cmethod):
 """Each video's own historical local Ring in that camera; display reference only."""
 Cnative=np.asarray(frame['ring_local_c2w'],float)
 if not camera_ok(Cnative):raise ValueError('VIDEO_LOCAL_RING_CAMERA_MISSING')
 kind='R5' if '_R5_' in frame['video'] else 'R10'
 path=Path('/home/liu/ring_first_3d_workspace/runs/m2f5_unified/cad')/(kind+'.npz')
 cad=np.load(path);local=(cad['V']-Cnative[:3,3])@Cnative[:3,:3]
 return place(local,Cmethod),dict(video=frame['video'],raw_frame=frame['raw_frame'],path=str(path),sha256=sha(path),historical_local_camera_sha256=array_sha(Cnative),camera_local_ring_sha256=array_sha(local),display_only=True,used_in_fit_or_metrics=False)


def source_bundle(assets,rank,pair,pose):
 graph=assets.graphs[pair['graph_id']];frames=graph['frames'];mapping={(f['video'],int(f['raw_frame'])):i for i,f in enumerate(frames)}
 out=TASK/'local_results/graphs'/graph['graph_id'];receipt=read(out/'RESULT.json')
 for name in ['RAW_UNSCALED.npz','FRAME_CHECKS.json']:assert sha(out/name)==receipt['output_hashes'][name],name
 C=np.load(out/'RAW_UNSCALED.npz')['c2w'];checks=read(out/'FRAME_CHECKS.json');module=load_frozen()
 Csift,scale=module.metric_scale(C,pair['A_index'],pose['scale_anchor_indices'],pose['scale_baseline_mm'])
 np.testing.assert_allclose(scale,pose['scale_mm_per_unit'],rtol=0,atol=1e-12)
 np.testing.assert_allclose(Csift[pair['B_index']],pose['B_c2w_in_A_mm'],rtol=0,atol=1e-10)
 commonA=np.asarray(frames[pair['A_index']]['ring_common_c2w'],float);H=np.linalg.inv(commonA)
 Cring=np.array([H@np.asarray(f['ring_common_c2w'],float) if camera_ok(f.get('ring_common_c2w')) else np.full((4,4),np.nan) for f in frames])
 videos=[pair['A_video'],pair['B_video']];assert len(set(videos))==2
 A=assets.source(pair['A_source_id']);section_y=float(np.median(A['V'][:,1]))
 source_rows=[s for s in assets.all_sources.values() if s['group']==pair['group'] and s['case'] in videos]
 retained=[];audit=[];clouds={m:[] for m in METHODS};sections={m:[] for m in METHODS};bounds_points=[]
 for source in sorted(source_rows,key=lambda s:s['source_id']):
  sid=source['source_id'];key=(source['case'],int(source['target']));ix=mapping.get(key)
  row=dict(source_id=sid,video=source['case'],raw_frame=source['target'],graph_frame_index=ix,status='NOT_EVALUABLE',reason=None)
  if not source.get('usable'):row['reason']='FROZEN_SOURCE_NOT_USABLE'
  elif ix is None:row['reason']='SOURCE_REFERENCE_NOT_IN_FROZEN_GRAPH'
  elif not camera_ok(frames[ix].get('ring_common_c2w')):row['reason']='HISTORICAL_COMMON_CAMERA_MISSING'
  elif not checks[ix]['valid']:row['reason']='SIFT_REFERENCE_GEOMETRY_NOT_ACCEPTED'
  else:
   try:
    for field,digest_field in [('raw_mesh','raw_mesh_sha256'),('native_depth','native_sha256'),('selection','selection_sha256')]:assert sha(source[field])==source[digest_field],('SOURCE_HASH_DRIFT',sid,field)
    group=next(g for g in assets.groups if g['group']==source['group']);assert sha(source['group_file'])==group['M4_group_sha256'],'M4_GROUP_DRIFT'
    native=np.load(source['native_depth']);Cnative=native['c2w'][int(native['reference'])]
    # Validation only: old per-video camera converts to saved COMMON exactly once.
    np.testing.assert_allclose(np.asarray(source['T_local_to_common'])@Cnative,np.asarray(frames[ix]['ring_common_c2w']),rtol=0,atol=1e-8)
    data=assets.source(sid);V,F=np.asarray(data['V']),np.asarray(data['F']);display_ids=np.unique(np.linspace(0,len(V)-1,min(DISPLAY_VERTICES_PER_SOURCE,len(V)),dtype=int))
    vi=videos.index(source['case']);counts={};hashes={};pending={}
    for method,poses in [('Ring_first',Cring),('SIFT',Csift)]:
     positioned=place(V,poses[ix]);cut=section_segments(positioned,F,section_y)
     pending[method]=(positioned,cut)
     counts[method]=len(cut);hashes[method]=array_sha(positioned)
    for method,(positioned,cut) in pending.items():
     clouds[method].append((vi,positioned[display_ids]));sections[method].append((vi,cut))
     bounds_points.extend([positioned.min(0)[None],positioned.max(0)[None]])
    row.update(status='SHARED_BOTH_METHODS',reason=None,vertex_count=len(V),face_count=len(F),camera_local_vertices_sha256=array_sha(V),faces_sha256=array_sha(F),positioned_vertices_sha256=hashes,section_segments=counts,display_vertex_count=len(display_ids),display_vertex_indices_sha256=array_sha(display_ids),source_kind='001_FROZEN_CORRECTED' if assets.sources.get(sid,{}).get('old_case') else 'M4_ORIGINAL_TRUSTED',source_hashes={field:source[digest_field] for field,digest_field in [('raw_mesh','raw_mesh_sha256'),('native_depth','native_sha256'),('selection','selection_sha256')]})
    retained.append(sid)
   except Exception as error:row.update(reason='SOURCE_LOAD_OR_IDENTITY_FAILURE',error=repr(error),traceback=traceback.format_exc())
  audit.append(row)
 cameras={m:poses[[pair['A_index'],pair['B_index']]] for m,poses in [('Ring_first',Cring),('SIFT',Csift)]};rings={m:[] for m in METHODS};ring_audit=[]
 for label,index in [('A',pair['A_index']),('B',pair['B_index'])]:
  for method,poses in [('Ring_first',Cring),('SIFT',Csift)]:
   try:
    V,record=ring_reference(frames[index],poses[index]);rings[method].append((label,V));ring_audit.append(dict(record,method=method,label=label));bounds_points.extend([V.min(0)[None],V.max(0)[None]])
   except Exception as error:ring_audit.append(dict(method=method,label=label,status='NOT_EVALUABLE',reason=repr(error)))
 for cams in cameras.values():bounds_points.append(cams[:,:3,3])
 lo,hi=cubic_bounds(bounds_points);counts={v:dict(eligible=sum(s['video']==v and s['status']=='SHARED_BOTH_METHODS' for s in audit),total=sum(s['video']==v for s in audit)) for v in videos}
 status='COMPLETE_SHARED_TWO_VIDEO_SURFACES' if all(counts[v]['eligible']>0 for v in videos) else 'NOT_EVALUABLE_TWO_VIDEO_SURFACES'
 return dict(status=status,videos=videos,source_counts=counts,source_audit=audit,retained_source_ids=retained,section_y_mm=section_y,section_rule='median Y of the representative frozen A camera-local trusted vertices, chosen before either method placement',scale_mm_per_unit=scale,scale_anchor_indices=pose['scale_anchor_indices'],scale_baseline_mm=pose['scale_baseline_mm'],bounds_low_mm=lo,bounds_high_mm=hi,clouds=clouds,sections=sections,cameras=cameras,rings=rings,ring_audit=ring_audit,raw_graph_sha256=sha(out/'RAW_UNSCALED.npz'))


def figure(rank,pair,bundle,path):
 import matplotlib
 matplotlib.use('Agg')
 from matplotlib import pyplot as plt
 from matplotlib.collections import LineCollection
 from mpl_toolkits.mplot3d.art3d import Line3DCollection
 fig=plt.figure(figsize=(15.5,12),facecolor='white');grid=fig.add_gridspec(2,2,height_ratios=[1.18,1],hspace=.25,wspace=.18)
 lo,hi=bundle['bounds_low_mm'],bundle['bounds_high_mm'];section_y=bundle['section_y_mm'];videos=bundle['videos']
 section_vertices=[segments.reshape(-1,3) for method in METHODS for _,segments in bundle['sections'][method] if len(segments)]
 if section_vertices:
  points=np.concatenate(section_vertices);xlo,xhi=points[:,0].min(),points[:,0].max();zlo,zhi=points[:,2].min(),points[:,2].max();pad=max(xhi-xlo,zhi-zlo,1.)*.06;xlim=(xlo-pad,xhi+pad);zlim=(zlo-pad,zhi+pad)
 else:xlim=(lo[0],hi[0]);zlim=(lo[2],hi[2])
 for column,method in enumerate(METHODS):
  ax=fig.add_subplot(grid[0,column],projection='3d');labels=set()
  for vi,V in bundle['clouds'][method]:
   label='video '+videos[vi].rsplit('_',1)[1] if vi not in labels else None;labels.add(vi)
   ax.scatter(V[:,0],V[:,1],V[:,2],s=.8,c=COLORS[vi],alpha=.24,label=label,rasterized=True,depthshade=False)
  for label,V in bundle['rings'][method]:
   ids=np.linspace(0,len(V)-1,min(600,len(V)),dtype=int);P=V[ids];ax.scatter(P[:,0],P[:,1],P[:,2],s=.5,c='black',alpha=.35,rasterized=True);center=V.mean(0)
   offset=np.array([.085,0,.04 if label=='A' else -.04])*(hi-lo);text_position=center+offset
   ax.plot([center[0],text_position[0]],[center[1],text_position[1]],[center[2],text_position[2]],color='black',lw=.5)
   ax.text(*text_position,label+' Ring ref',fontsize=8,color='black')
  for label,C in zip(['A','B'],bundle['cameras'][method]):
   origin=C[:3,3];ax.scatter(*origin,marker='^',s=45,c='black');ax.text(*origin,' '+label,fontsize=11)
   direction=C[:3,2]*min(float(np.max(hi-lo))*.08,5.);ax.quiver(*origin,*direction,color='black',arrow_length_ratio=.25,linewidth=.9)
  for vi,segments in bundle['sections'][method]:
   if len(segments):ax.add_collection3d(Line3DCollection(segments,colors=COLORS[vi],linewidths=.7,alpha=.65))
  ax.set_xlim(lo[0],hi[0]);ax.set_ylim(lo[1],hi[1]);ax.set_zlim(lo[2],hi[2]);ax.set_box_aspect([1,1,1]);ax.view_init(elev=22,azim=-65)
  ax.set_xlabel('A-local X (mm)');ax.set_ylabel('A-local Y (mm)');ax.set_zlabel('A-local Z (mm)');ax.set_title(method+' | same trusted source surfaces',fontsize=12)
  if labels:ax.legend(loc='upper left',fontsize=9)
  ax2=fig.add_subplot(grid[1,column]);drawn=set();segment_count=0
  for vi,segments in bundle['sections'][method]:
   if not len(segments):continue
   segment_count+=len(segments);label='video '+videos[vi].rsplit('_',1)[1] if vi not in drawn else None;drawn.add(vi)
   ax2.add_collection(LineCollection(segments[:,:,[0,2]],colors=COLORS[vi],linewidths=.8,alpha=.7,label=label))
  ax2.set_xlim(*xlim);ax2.set_ylim(*zlim);ax2.set_aspect('equal',adjustable='box');ax2.grid(alpha=.2);ax2.set_xlabel('A-local X (mm)');ax2.set_ylabel('A-local Z (mm)');ax2.set_title(f'Full-triangle section: Y = {section_y:.4f} mm | {segment_count} segments',fontsize=11)
  if drawn:ax2.legend(fontsize=9)
  else:ax2.text(.5,.5,'NO TRIANGLE INTERSECTION',transform=ax2.transAxes,ha='center')
 group=pair['group'];a=pair['A_video'].rsplit('_',1)[1];b=pair['B_video'].rsplit('_',1)[1]
 fig.suptitle(f"Cross-video rank {rank['rank']} | {group}\nA {a}/{pair['A_raw']} -> B {b}/{pair['B_raw']} | cross joint {rank['cross_joint_render_pairs']}/{rank['cross_denominator']}",fontsize=14,y=.98)
 counts='; '.join(f"video {v.rsplit('_',1)[1]} shared sources {bundle['source_counts'][v]['eligible']}/{bundle['source_counts'][v]['total']}" for v in videos)
 fig.text(.035,.065,counts+f" | one A-side scale: {bundle['scale_mm_per_unit']:.6f} mm/unit",fontsize=10)
 fig.text(.035,.043,'Same source-local geometry in both arms; no ICP or shape adjustment. Black Rings: each video own historical reference, DISPLAY ONLY.',fontsize=9)
 fig.text(.035,.023,'3D: up to 2,000 uniformly indexed vertices/source; sections: ALL original trusted triangles. Consistency only; independent non-ring annotation / true pose: NA.',fontsize=9)
 if bundle['status']!='COMPLETE_SHARED_TWO_VIDEO_SURFACES':fig.text(.5,.1,bundle['status'],ha='center',color='red',fontsize=11)
 fig.subplots_adjust(top=.89,bottom=.13,left=.07,right=.96);path.parent.mkdir(parents=True,exist_ok=True);fig.savefig(path,dpi=150);plt.close(fig)
 return dict(section_xlim_mm=xlim,section_zlim_mm=zlim,view_elevation_deg=22,view_azimuth_deg=-65,threeD_equal_aspect=True,section_equal_aspect=True)


def main():
 rank_path=TASK/'metrics/GROUP_RANKING.json';assert rank_path.is_file(),'WAIT_FOR_COMPLETED_GROUP_RANKING'
 assert (TASK/'metrics/RENDER_COMPLETE.json').is_file(),'WAIT_FOR_RENDER_COMPLETE'
 guard=read(TASK/'provenance/FROZEN_COMPLETE.json')
 for name,digest in guard['artifacts'].items():assert sha(TASK/'provenance'/name)==digest,('FROZEN_DRIFT',name)
 ranked=read(rank_path);selected=[r for r in ranked if r['selected_for_registration']];assert len(selected)<=3
 assert [r['group'] for r in ranked]==[r['group'] for r in sorted(ranked,key=lambda r:(-r['cross_joint_render_pairs'],-(r['cross_joint_fraction'] or 0),r['group']))], 'RANKING_ORDER_DRIFT'
 pairs={p['pair_id']:p for p in read(TASK/'provenance/PAIRS.json')};poses={p['pair_id']:p for p in read(TASK/'metrics/PAIR_POSES.json')};assets=Assets();rows=[]
 for rank in selected:
  row=dict(group=rank['group'],rank=rank['rank'],representative_pair_id=rank['representative_pair_id'],selection_rule=rank['representative_rule'],group_ranking_sha256=sha(rank_path),registration_code_sha256=sha(__file__),independent_nonring_correspondence_error='NOT_EVALUABLE_NO_VERIFIED_UNUSED_ANNOTATIONS',interpretation='conditional shared-HERO surface consistency; not independent 3D pose or shape accuracy')
  try:
   pid=rank['representative_pair_id'];assert pid is not None,'NO_JOINT_NONEMPTY_CROSS_PAIR';pair=pairs[pid];assert pair['cross_video'] and poses[pid]['scale_valid']
   bundle=source_bundle(assets,rank,pair,poses[pid]);path=TASK/'figures/registration'/(rank['group']+'.png');display=figure(rank,pair,bundle,path)
   row.update({k:v for k,v in bundle.items() if k not in ['clouds','sections','cameras','rings']});row.update(figure=str(path.relative_to(TASK)),figure_sha256=sha(path),display=display,source_subset_same_in_both_methods=True)
  except Exception as error:row.update(status='NOT_EVALUABLE',reason=repr(error),traceback=traceback.format_exc())
  rows.append(row);save(TASK/'metrics/REGISTRATION_FIGURES.json',rows);print('REGISTRATION',rank['group'],row['status'],flush=True)
 if not selected:save(TASK/'metrics/REGISTRATION_FIGURES.json',[])
if __name__=='__main__':main()
