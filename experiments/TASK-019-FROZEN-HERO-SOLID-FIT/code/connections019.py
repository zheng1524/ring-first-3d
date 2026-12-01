"""Uniform observed-wall tube proposals; real Boolean, FIT-only acceptance."""
from fit019 import *
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import traceback


def wall_clusters(features,body,cfg):
 distance=signed_distance(body,features['P']);outside=distance>cfg['contain_tolerance_mm'];ids=np.flatnonzero(outside)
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


def propose(features,group,body,model,base):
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
 return mesh,dict(control_mm=controls,semiaxes_mm=sections,observed_wall_area_mm2=group['area_mm2'],observed_axial_extent_mm=length,root_bridge_length_mm=bridge,base_extension_mm=extension,half_side_completion='unobserved opposite side inferred by local elliptical cross-section prior; no claim of direct observation',axis=axis,observed_source_ids=np.unique(features['owner'][group['ids']]))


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
