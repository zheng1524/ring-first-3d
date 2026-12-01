"""Uniform observed-wall tube proposals; real Boolean, FIT-only acceptance."""
from fit019 import *
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import traceback


def wall_clusters(features,body,cfg,candidate_mask=None):
 distance=signed_distance(body,features['P']);outside=distance>cfg['contain_tolerance_mm'];ids=np.flatnonzero(outside if candidate_mask is None else candidate_mask)
 if not len(ids):return [],distance
 P=features['P'][ids];scale=np.linalg.norm(np.ptp(features['P'][features['head']],axis=0));radius=max(.35,.06*scale)
 pairs=cKDTree(P).query_pairs(radius,output_type='ndarray');graph=coo_matrix((np.ones(len(pairs)),(pairs[:,0],pairs[:,1])),shape=(len(P),len(P)))
 count,label=connected_components(graph,directed=False);groups=[]
 for k in range(count):
  selected=ids[label==k];area=float(features['area_weight'][selected].sum())
  if len(selected)<8 or area<cfg['tube_min_area_mm2']:continue
  q=features['P'][selected];vals,vec=np.linalg.eigh(np.cov(q.T));aspect=float(np.sqrt(vals[-1]/max(vals[-2],1e-8)))
  groups.append(dict(ids=selected,area_mm2=area,aspect=aspect,axis=vec[:,-1],status='PROPOSABLE' if aspect>=cfg['tube_min_aspect'] else 'NO_ELONGATED_WALL_SUPPORT'))
 return sorted(groups,key=lambda g:-g['area_mm2']),distance


def propose(features,group,body,model,base,ordered_normal_sections=False):
 if ordered_normal_sections:return propose_ordered_sections(features,group,body,model,base)
 P=features['P'][group['ids']];N=features['normal'][group['ids']];head=np.asarray(model['p'])[:3];axis=group['axis'].copy()
 if axis@(P.mean(0)-head)<0:axis=-axis
 t=P@axis;length=float(np.ptp(t));origin=P.mean(0);basis=plane_basis(axis);cross=(P-origin)@basis
 widths=np.maximum(np.percentile(abs(cross),90,axis=0),.15)
 normal=N.mean(0);normal-=axis*(normal@axis);normal/=max(np.linalg.norm(normal),1e-12)
 centers=[];radii=[];stations=np.linspace(np.percentile(t,3),np.percentile(t,97),4)
 for s in stations:
  ix=abs(t-s)<=max(.15,length*.22)
  if ix.sum()<3:ix=np.argsort(abs(t-s))[:min(8,len(t))]
  points=P[ix];center=points.mean(0)-normal*.65*min(widths);centers.append(center)
  xy=(points-center)@basis;radii.append(np.maximum(np.percentile(abs(xy),90,axis=0),.15))
 centers=np.asarray(centers);radii=np.asarray(radii);radii=np.clip(radii,widths*.55,widths*1.6)
 sc=scene(body['V'],body['F_solid']);hit=sc.compute_closest_points(o3d.core.Tensor(centers[[0]].astype(np.float32)),nthreads=2);root=hit['points'].numpy()[0].astype(float)
 vec=root-head;vec/=max(np.linalg.norm(vec),1e-12);root-=vec*max(.25,.35*min(widths))
 controls=np.r_[root[None],centers];sections=np.r_[radii[:1],radii]
 plane=np.asarray(base['plane']);lastdir=controls[-1]-controls[-2];lastdir/=max(np.linalg.norm(lastdir),1e-12);height=controls[-1]@plane[:3]+plane[3];slope=lastdir@plane[:3]
 extension=None
 if slope<-.15:
  extent=-height/slope
  if 0<extent<.75*max(length,.1):controls[-1]+=lastdir*(extent+.12);extension=float(extent)
 # Both hidden half and unobserved root-to-wall bridge are explicit priors.
 bridge=float(np.linalg.norm(controls[1]-controls[0]));mesh=sweep_mesh(controls,sections)
 return mesh,dict(head_center_mm=head,control_mm=controls,semiaxes_mm=sections,observed_wall_area_mm2=group['area_mm2'],observed_axial_extent_mm=length,root_bridge_length_mm=bridge,base_extension_mm=extension,half_side_completion='unobserved opposite side inferred by local elliptical cross-section prior; no claim of direct observation',axis=axis,observed_source_ids=np.unique(features['owner'][group['ids']]))


def fit_wall_section(xy,normals,initial=None,axis_bounds=None,max_nfev=60):
 """TASK022 optional section adapter: ellipse support points from measured normals."""
 xy=np.asarray(xy,float);normals=np.asarray(normals,float);normals/=np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-12);span=max(float(np.ptp(xy,axis=0).max()),.3)
 if initial is None:
  axes=np.maximum(np.ptp(xy,axis=0)/2,.2);center=np.mean(xy,axis=0)-np.mean(normals,axis=0)*axes.mean();p0=np.r_[center,np.log(axes),0.]
 else:p0=np.asarray(initial,float).copy()
 alo,ahi=(np.full(2,.15),np.full(2,3*span)) if axis_bounds is None else axis_bounds
 lo=np.r_[xy.min(0)-3*span,np.log(alo),-np.pi];hi=np.r_[xy.max(0)+3*span,np.log(ahi),np.pi]
 if initial is not None:lo[-1]=p0[-1]-1e-8;hi[-1]=p0[-1]+1e-8
 def contact(p):
  c=p[:2];a=np.exp(p[2:4]);ct,st=np.cos(p[4]),np.sin(p[4]);R=np.array([[ct,-st],[st,ct]]);S=(R*(a*a))@R.T;v=normals@S;return c+v/np.sqrt(np.maximum(np.sum(v*normals,axis=1,keepdims=True),1e-12))
 def residual(p):return (contact(p)-xy).ravel()
 result=least_squares(residual,np.clip(p0,lo+1e-10,hi-1e-10),bounds=(lo,hi),loss='soft_l1',f_scale=.15,max_nfev=max_nfev);p=result.x;res=np.linalg.norm(contact(p)-xy,axis=1);sv=np.linalg.svd(result.jac,compute_uv=False);ang=np.unwrap(np.sort(np.arctan2(normals[:,1],normals[:,0])));gaps=np.diff(np.r_[np.sort(np.mod(ang,2*np.pi)),np.sort(np.mod(ang,2*np.pi))[0]+2*np.pi]);span_angle=360-np.degrees(gaps.max())
 return dict(center=p[:2],axes=np.exp(p[2:4]),angle_rad=float(p[4]),parameters=p,nfev=result.nfev,success=result.success,residual_median_mm=float(np.median(res)),residual_P95_mm=float(np.percentile(res,95)),normal_span_deg=float(span_angle),jacobian_condition=float(sv[0]/max(sv[-1],1e-12)),observed_N=len(xy),normal_contact_model='x=c+S*n/sqrt(n^T*S*n); opposite side inferred, not observed')


def propose_ordered_sections(features,group,body,model,base):
 """Small 022 replacement of section/root heuristics; original sweep and union unchanged."""
 P=features['P'][group['ids']];N=features['normal'][group['ids']];axis=group['axis'].copy();head=np.array(model['p'])[:3]
 if axis@(P.mean(0)-head)<0:axis=-axis
 origin=P.mean(0);B=plane_basis(axis);t=(P-origin)@axis;xy=(P-origin)@B;nn=N@B;use=np.linalg.norm(nn,axis=1)>.3;global_fit=fit_wall_section(xy[use],nn[use]);stations=np.linspace(np.percentile(t,3),np.percentile(t,97),4);length=float(stations[-1]-stations[0]);records=[];centers=[];radii=[]
 for station in stations:
  ix=(abs(t-station)<=max(.15,length*.22))&use
  if ix.sum()<6:
   ids=np.flatnonzero(use);ix=np.zeros(len(P),bool);ix[ids[np.argsort(abs(t[ids]-station))[:min(8,len(ids))]]]=True
  r=fit_wall_section(xy[ix],nn[ix],initial=global_fit['parameters'],axis_bounds=(global_fit['axes']*.8,global_fit['axes']*1.2),max_nfev=30);records.append(r);centers.append(r['center']);radii.append(r['axes'])
 centers=np.array(centers);radii=np.array(radii)
 for a in [centers,radii]:a[1:-1]=.25*a[:-2]+.5*a[1:-1]+.25*a[2:]
 centers=origin+stations[:,None]*axis+centers@B.T;embed=max(.15,.6*float(radii[0].max()));inside=bool(occupancy(body,centers[:1])[0]);sc=scene(body['V'],body['F_solid']);ray=np.r_[centers[0],-axis][None].astype(np.float32);hit=float(sc.cast_rays(o3d.core.Tensor(ray),nthreads=2)['t_hit'].numpy()[0]);gap=0. if inside else hit
 if inside:root=centers[0]-axis*embed;status='OBSERVED_CENTER_INSIDE_HEAD'
 elif np.isfinite(hit):root=centers[0]-axis*(hit+embed);status='AXIS_INTERSECTS_HEAD'
 else:root=centers[0]-axis*max(.05,length/12);status='NO_AXIS_HEAD_INTERSECTION';gap=float('inf')
 controls=np.r_[root[None],centers];sections=np.r_[radii[:1],radii];theta=global_fit['angle_rad'];first_axis=B@np.array([np.cos(theta),np.sin(theta)]);mesh=sweep_mesh(controls,sections,initial_axis=first_axis)
 C=mesh['centerline'];ds=np.linalg.norm(np.diff(C,axis=0),axis=1);tangent=np.diff(C,axis=0)/np.maximum(ds[:,None],1e-12);bend=np.arccos(np.clip(np.sum(tangent[1:]*tangent[:-1],axis=1),-1,1));curvature=bend/np.maximum((ds[1:]+ds[:-1])/2,1e-12);kr=float(np.max(curvature*mesh['semiaxes'][1:-1].max(1))) if len(curvature) else 0.
 return mesh,dict(head_center_mm=head,control_mm=controls,semiaxes_mm=sections,observed_wall_area_mm2=group['area_mm2'],observed_axial_extent_mm=length,root_bridge_length_mm=gap,root_status=status,root_embed_mm=embed,base_extension_mm=None,half_side_completion='unobserved opposite surface inferred by measured-normal elliptical sections',axis=axis,initial_section_axis=first_axis,observed_source_ids=np.unique(features['owner'][group['ids']]),global_section=global_fit,local_sections=records,monotonic_axial=bool(np.all(np.diff(C@axis)>0)),max_curvature_times_radius=kr,parameters_fixed_after_one_estimate=True)


def connection_visibility(tube,body,views):
 rows=[]
 for v in views:
  f=v['frame'];K=np.asarray(f['K']);C=np.asarray(f['C']);shape=v['labels'].shape
  t=ray_map(tube['V'],tube['F_solid'],K,C,shape);b=ray_map(body['V'],body['F_solid'],K,C,shape)
  hidden_body=t['valid']&(b['z']<t['z']-.01);hidden_ring=t['valid']&(v['ring']['z']<t['z']-.01);visible=t['valid']&~hidden_body&~hidden_ring;known=~v['unknown']
  rows.append(dict(frame=f['case']+'/'+f['id'],exposed_foreground_N=int((visible&known&(v['labels']==1)).sum()),exposed_background_N=int((visible&known&(v['labels']==0)).sum()),unknown_N=int((visible&~known).sum()),occluded_body_N=int(hidden_body.sum()),occluded_ring_N=int(hidden_ring.sum())))
 return rows


def process(folder,cfg):
 dest=folder/'prediction';body=dict(np.load(dest/'BODY.npz'));features=dict(np.load(dest/'FEATURES.npz'));base=read(dest/'BASE.json');model=read(dest/'BODY_FIT.json');fit=load_fit(folder,cfg)
 bodyprojection=read(dest/'BODY_FIT_PROJECTION.json');groups,bodydistance=wall_clusters(features,body,cfg);bodycoverage=float(np.mean(bodydistance<=cfg['contain_tolerance_mm']))
 save(dest/'WALL_REGIONS.json',dict(groups=groups,full_input_area_mm2=float(features['total_area_mm2']),body_covered_fraction=bodycoverage,outside_sample_N=int((bodydistance>cfg['contain_tolerance_mm']).sum()),source_expansion='AB baseline retained; optional C/D not introduced in four-case first pass'))
 rows=[];valid=[];attempt=0
 for j,group in enumerate(groups):
  if group['status']!='PROPOSABLE':rows.append(dict(region=j,status=group['status'],area_mm2=group['area_mm2'],aspect=group['aspect']));continue
  if attempt>=cfg['tube_max_candidates']:rows.append(dict(region=j,status='FIXED_PROPOSAL_BUDGET',area_mm2=group['area_mm2']));continue
  attempt+=1;name='CANDIDATE_%02d'%j
  try:
   tube,receipt=propose(features,group,body,model,base);save(dest/(name+'_PROPOSAL.json'),receipt);np.savez_compressed(dest/(name+'_TUBE.npz'),**tube)
   export(folder/'delivery'/(name.lower()+'_tube.ply'),tube,np.tile([219,147,57,255],(len(tube['F_solid']),1)))
   intersections=self_intersections(tube)
   if intersections:raise ValueError('SELF_INTERSECTING_TUBE:'+str(intersections))
   union=exact_union(body,tube,folder/'boolean'/name);np.savez_compressed(dest/(name+'_UNCUT_UNION.npz'),**union)
   candidate=clip_boolean(union['V'],union['F_solid'],np.asarray(base['plane']));check=mesh_checks(candidate);np.savez_compressed(dest/(name+'.npz'),**candidate)
   export(folder/'delivery'/(name.lower()+'.ply'),candidate,np.tile([219,147,57,255],(len(candidate['F_solid']),1)))
   projection=projection_metrics(candidate,fit['views']);vis=connection_visibility(tube,body,fit['views']);coverage=float(np.mean(signed_distance(candidate,features['P'])<=cfg['contain_tolerance_mm']));gain=coverage-bodycoverage
   bgchange=(projection['total']['background_outside_N']-bodyprojection['total']['background_outside_N'])/max(1,bodyprojection['total']['foreground_N'])
   goodviews=sum(r['exposed_foreground_N']>=cfg['tube_visible_foreground_min_px'] and r['exposed_background_N']<=max(2,.05*r['exposed_foreground_N']) for r in vis)
   reasons=[]
   if self_intersections(candidate):reasons.append('UNION_SELF_INTERSECTION')
   if not(check['watertight'] and check['winding_consistent'] and check['components_N']==1 and check['volume_mm3']>0):reasons.append('INVALID_CONNECTED_SOLID')
   if gain<cfg['tube_coverage_gain_min']:reasons.append('INSUFFICIENT_SURFACE_COVERAGE_GAIN')
   if bgchange>cfg['tube_background_increase_max_fraction']:reasons.append('FIT_BACKGROUND_CONTRADICTION')
   if goodviews<cfg['tube_min_support_views']:reasons.append('INSUFFICIENT_EXPOSED_FOREGROUND_VIEWS')
   if receipt['root_bridge_length_mm']>max(1.,receipt['observed_axial_extent_mm']):reasons.append('LONG_UNOBSERVED_ROOT_BRIDGE')
   row=dict(region=j,name=name,status='ACCEPTED' if not reasons else 'CANDIDATE_ONLY',reasons=reasons,coverage_fraction=coverage,coverage_gain=gain,background_change_per_foreground=bgchange,good_FIT_views_N=goodviews,check=check,projection=projection,visibility=vis,proposal=receipt)
   rows.append(row);valid.append((row,candidate));print(folder.name,name,row['status'],reasons,'gain',gain,'background_change',bgchange,flush=True)
  except Exception as exc:
   row=dict(region=j,name=name,status='FAILED_CANDIDATE',error=repr(exc),trace=traceback.format_exc());rows.append(row);save(dest/(name+'_FAILED.json'),row);print(folder.name,name,'FAILED',repr(exc),flush=True)
 accepted=[(r,m) for r,m in valid if r['status']=='ACCEPTED']
 selected=max(accepted,key=lambda a:a[0]['coverage_gain']-2*a[0]['background_change_per_foreground']) if accepted else None
 final=selected[1] if selected else body;status='BODY_PLUS_CONNECTED_TUBE' if selected else 'BODY_ONLY_CONNECTION_UNPROVEN'
 np.savez_compressed(dest/'FINAL.npz',**final);export(folder/'delivery/final_solid.ply',final,np.tile([91,155,136,255],(len(final['F_solid']),1)))
 result=dict(case=folder.name,status=status,selected_candidate=selected[0]['name'] if selected else None,candidates=rows,body_coverage_fraction=bodycoverage,final_coverage_fraction=selected[0]['coverage_fraction'] if selected else bodycoverage,body_sha256=sha(dest/'BODY.npz'),final_sha256=sha(dest/'FINAL.npz'),base_status=base['status'],FIT_only=True,P0_P1_read=False,GT_read=False)
 save(dest/'RESULT.json',result);return dict(case=folder.name,status=status)
