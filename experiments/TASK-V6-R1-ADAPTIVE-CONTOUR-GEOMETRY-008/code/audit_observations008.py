"""008 read-only historical / P0 observation audit; GT is never read."""
import sys,json,hashlib
from pathlib import Path
import numpy as np
T=Path(__file__).resolve().parents[1];W=T.parents[1]
S=W/'experiments/TASK-V6-R1-HERO-BODY-ALTERNATING-PILOT-005';H=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-R1-GROWTH-007/experiments/TASK-V6-R1-CONTOUR-SPARSE-HERO-GROWTH-007')
sys.path.insert(0,str(S/'code'));import context005 as c
from source005 import source_fit_mask
cases=json.load(open(H/'CASES.json'));out=[]
for item in [i for x in cases['cases']for i in x['configurations']]:
 d=c.load(item);V=d['body']['V'];F=d['body']['F_solid'];cap=d['body']['inferred_base_faces'];scene=c.scene(V,F);norm=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]);norm/=np.maximum(np.linalg.norm(norm,axis=1)[:,None],1e-20)
 anc=json.load(open(H/'runs/results'/item['group']/item['configuration']/'ANCHORS.json'))
 selected={(a['source_index'],a['sample_index']):a for a in anc['selected']};rows=[];source=[];fit=source_fit_mask(d['frames'],d['sources'])
 for si,s in enumerate(d['sources']):
  ans=scene.cast_rays(c.o3d.core.Tensor(s['rays'].astype(np.float32)),nthreads=1);z=ans['t_hit'].numpy();fid=ans['primitive_ids'].numpy().astype(int);valid=np.isfinite(z)&(fid<len(F));ids=np.flatnonzero(valid);ids=ids[~cap[fid[ids]]];depth=s['D']-d['bias'][si];res=z-depth
  n=norm[np.clip(fid,0,len(F)-1)];delta=(depth-z)[:,None]*s['rays'][:,3:];normal=(delta*n).sum(1)
  if fit[si]:
   source.append(dict(source_id=s['meta']['source_id'],video=s['meta']['case'],axis=s['C'][:3,2].tolist(),fixed_N=len(z),valid_N=len(ids),signed_axial_median_mm=float(np.median(res[ids]))if len(ids)else None,inward_fraction=float(np.mean(normal[ids]<-.05))if len(ids)else None))
  for ki in ids:
   if(si,int(ki))in selected:
    a=selected[(si,int(ki))];rows.append(dict(source_index=si,sample_index=int(ki),source_id=a['source_id'],video=a['video'],direction_bin=a['direction_bin'],region=a['region'],parent_ids=a['parent_ids'],independent_depth_agreement_N=a['independent_depth_agreement_N'],signed_axial_residual_mm=float(res[ki]),normal_correction_mm=float(normal[ki]),face=int(fid[ki]),position=(s['rays'][ki,:3]+z[ki]*s['rays'][ki,3:]).tolist(),axis=s['C'][:3,2].tolist()))
 inward=[r for r in rows if r['normal_correction_mm']<-.05 and r['signed_axial_residual_mm']<-.05];groups={}
 for r in rows:groups.setdefault((r['video'],r['direction_bin']),[]).append(r)
 bins=[dict(video=k[0],direction_bin=k[1],N=len(rr),inward_N=sum(r['normal_correction_mm']<-.05 and r['signed_axial_residual_mm']<-.05 for r in rr),normal_median_mm=float(np.median([r['normal_correction_mm']for r in rr])),signed_axial_median_mm=float(np.median([r['signed_axial_residual_mm']for r in rr])))for k,rr in groups.items()]
 masks=[]
 for f in d['frames']:
  if f['role']!='FIT':continue
  z,_=c.cast(scene,f['rays']);cad=d['video_cads'][f['case']];cz,_=c.cast(c.scene(cad['V'],cad['F']),f['rays']);pred=np.isfinite(z)&(z>0)&(z<cz-.05);target=f['target'].astype(bool)
  masks.append(dict(video=f['case'],frame=f['id'],fixed_N=len(z),negative_excess_N=int((pred&~target).sum()),positive_missing_N=int((target&~pred).sum())))
 row=dict(group=item['group'],configuration=item['configuration'],P0=item['body'],selected_anchors_N=len(selected),valid_selected_N=len(rows),inward_N=len(inward),inward_fraction=len(inward)/max(1,len(rows)),inward_video_directions=len(set((r['video'],r['direction_bin'])for r in inward)),bins=bins,anchors=rows,sources=source,FIT_mask=masks)
 out.append(row);(T/'evidence/OBSERVATION_SCREEN.json').write_text(json.dumps(dict(GT_read=False,scope='P0 only; unchanged 007 raw-anchor selection; signed axial and face-normal evidence',rows=out),indent=2));print(item['group'],item['configuration'],'anchors',len(rows),'inward',len(inward),'dirs',row['inward_video_directions'],'bins',[(x['direction_bin'],x['N'],x['inward_N'],round(x['normal_median_mm'],3))for x in bins],flush=True)
# Same observation-only rule for every configuration; case identity is not an
# eligibility input. Choose the strongest inward fraction with >=3 directions.
eligible=[r for r in out if r['valid_selected_N']>=24 and r['inward_fraction']>=.8 and r['inward_video_directions']>=3]
best=max(eligible,key=lambda r:r['inward_fraction'])if eligible else None
summary=None
if best:
 ar=best['anchors'];axes=np.asarray([x['axis']for x in ar]);angles=np.rad2deg(np.arccos(np.clip(axes@axes.T,-1,1)));b=np.load(best['P0']['path']);vv,ff=b['V'],b['F_solid'];volume=np.einsum('ij,ij->i',vv[ff[:,0]],np.cross(vv[ff[:,1]],vv[ff[:,2]])).sum()/6
 summary=dict(group=best['group'],configuration=best['configuration'],inward_N=best['inward_N'],valid_selected_N=best['valid_selected_N'],direction_bins=best['inward_video_directions'],maximum_pairwise_angle_deg=float(angles.max()),independent_agreement_anchors_N=sum(x['independent_depth_agreement_N']>0 for x in ar),sources_N=len(set(x['source_id']for x in ar)),P0_signed_volume_mm3=float(volume),normal_median_mm=float(np.median([x['normal_correction_mm']for x in ar])),axial_median_mm=float(np.median([x['signed_axial_residual_mm']for x in ar])),FIT_negative_excess_N=sum(x['negative_excess_N']for x in best['FIT_mask']),FIT_positive_missing_N=sum(x['positive_missing_N']for x in best['FIT_mask']),conclusion='Locally excessive P0 surface extent relative to reliable raw depth across independent directions. Not GT global thickness.')
protocol=dict(GT_read=False,HOLDOUT_used_for_selection=False,threshold_scope='One global observation diagnostic, not optimizer thresholds.',inward_threshold_mm=.05,minimum_valid_anchors=24,minimum_inward_fraction=.8,minimum_direction_bins=3,definitions=dict(signed_axial='BodyZ - (rawD-b003); negative means P0 ray hit is in front of raw measurement',normal_correction='dot((rawD-b003-BodyZ)*axial_ray_direction, original outward P0 triangle normal)',direction='Unchanged 007 optical-axis bins at 15 degrees, per video'),caveat='Local overthickness relative to raw measurements, not GT truth or global volume; pose, base and raw HERO systematics may remain.',all_required_cases_retained=True)
(T/'evidence/OBSERVATION_SCREEN.json').write_text(json.dumps(dict(GT_read=False,scope='P0 only; unchanged 007 raw-anchor selection; signed axial and face-normal evidence',protocol=protocol,selection=summary,rows=out),indent=2)+'\n')
# Independent local consistency diagnostic, applied identically to all P0s.
for r in out:
 ar=r['anchors'];r['local_inward_consensus']=dict(radius_mm=.5,minimum_angle_deg=15.,minimum_normal_cosine=.8,pairs_N=0,anchors_N=0)
 if not ar:continue
 P=np.asarray([x['position']for x in ar]);A=np.asarray([x['axis']for x in ar]);b=np.load(r['P0']['path']);vv,ff=b['V'],b['F_solid'];N=np.cross(vv[ff[:,1]]-vv[ff[:,0]],vv[ff[:,2]]-vv[ff[:,0]]);N/=np.maximum(np.linalg.norm(N,axis=1)[:,None],1e-20);N=N[[x['face']for x in ar]]
 D=np.linalg.norm(P[:,None]-P[None,:],axis=-1);ang=np.rad2deg(np.arccos(np.clip(A@A.T,-1,1)));inside=np.asarray([x['normal_correction_mm']<-.05 and x['signed_axial_residual_mm']<-.05 for x in ar]);good=(D<=.5)&(ang>=15.)&((N@N.T)>=.8)&inside[:,None]&inside[None,:]
 r['local_inward_consensus'].update(pairs_N=int(np.triu(good,1).sum()),anchors_N=int(good.any(1).sum()))
(T/'evidence/OBSERVATION_SCREEN.json').write_text(json.dumps(dict(GT_read=False,scope='P0 only; unchanged 007 raw-anchor selection; signed axial and face-normal evidence',protocol=protocol,selection=summary,rows=out),indent=2)+'\n')
