"""Bounded completion of the exact user-approved independent wall patches."""
from common022 import *
import connections019 as kernel
from unittest.mock import patch

def normal_axis_circle(P,N,head):
 values,vectors=np.linalg.eigh(N.T@N);axis=vectors[:,0]
 if axis@(P.mean(0)-head)<0:axis=-axis
 B=plane_basis(axis);xy=(P-P.mean(0))@B;normal=N@B;use=np.linalg.norm(normal,axis=1)>.3;xy=xy[use];normal=normal[use];normal/=np.linalg.norm(normal,axis=1,keepdims=True);nn=normal-normal.mean(0);q=xy-xy.mean(0);radius=float(np.sum(nn*q)/np.sum(nn*nn));center=xy.mean(0)-radius*normal.mean(0)
 return dict(axis=axis,normal_moment_eigenvalues=values,normal_axis_abs_mean=float(np.mean(abs(N@axis))),circle_radius_mm=radius,circle_center_xy_mm=center,circle_contact_median_mm=float(np.median(np.linalg.norm(xy-center-radius*normal,axis=1))),axis_rule='smallest eigenvector of observed normal second moment; sign away from head; no point-PCA long axis or GT',completion_prior='bounded near-circle ellipse, unobserved backside inferred')

def propose_approved(features,ids,body,model,base,cache=None):
 P=features['P'][ids];N=features['normal'][ids];head=np.array(model['p'])[:3];init=normal_axis_circle(P,N,head);r=init['circle_radius_mm']
 if not np.isfinite(r) or r<=.15:raise ValueError('NO_POSITIVE_METRIC_CIRCLE_RADIUS')
 lo=np.full(2,max(.15,.8*r));hi=np.full(2,1.2*r);original=kernel.fit_wall_section
 def bounded(xy,normals,initial=None,axis_bounds=None,max_nfev=60):
  lower,upper=lo.copy(),hi.copy()
  if axis_bounds is not None:lower=np.maximum(lower,axis_bounds[0]);upper=np.minimum(upper,axis_bounds[1])
  return original(xy,normals,initial=initial,axis_bounds=(lower,upper),max_nfev=max_nfev)
 group=dict(ids=ids,axis=init['axis'],area_mm2=float(features['area_weight'][ids].sum()))
 if cache is not None and (cache/'RAW_ESTIMATE.json').exists():
  tube=dict(np.load(cache/'RAW_ESTIMATE.npz'));proposal=read(cache/'RAW_ESTIMATE.json')
 else:
  with patch.object(kernel,'fit_wall_section',bounded):tube,proposal=kernel.propose(features,group,body,model,base,ordered_normal_sections=True)
  if cache is not None:np.savez_compressed(cache/'RAW_ESTIMATE.npz',**tube);save(cache/'RAW_ESTIMATE.json',proposal)
 proposal['completion_initialization']=init;proposal['unobserved_root_gap_mm']=proposal['root_bridge_length_mm'];proposal['connection_constructed']=bool(proposal['root_status']!='NO_AXIS_HEAD_INTERSECTION' and proposal['root_bridge_length_mm']<=max(.5,.25*proposal['observed_axial_extent_mm']))
 if not proposal['connection_constructed']:
  # Preserve the estimated four measured stations; do not construct the hypothesized gap.
  observed_controls=np.array(proposal['control_mm'])[1:];observed_sections=np.array(proposal['semiaxes_mm'])[1:];proposal['measured_station_controls_mm']=observed_controls;u=np.linspace(0,3,5);controls=np.column_stack([np.interp(u,np.arange(4),observed_controls[:,j]) for j in range(3)]);sections=np.column_stack([np.interp(u,np.arange(4),observed_sections[:,j]) for j in range(2)]);tube=sweep_mesh(controls,sections,initial_axis=np.array(proposal['initial_section_axis']));proposal['control_mm']=controls;proposal['semiaxes_mm']=sections;proposal['connection_display']='NO_BRIDGE_BUILT__INDEPENDENT_OBSERVED_STALK_SEGMENT';proposal['measured_start_control_index']=0
 else:proposal['connection_display']='SHORT_EMBEDDED_ROOT_CANDIDATE';proposal['measured_start_control_index']=1
 C=tube['centerline'];ds=np.linalg.norm(np.diff(C,axis=0),axis=1);tangent=np.diff(C,axis=0)/np.maximum(ds[:,None],1e-12);bend=np.arccos(np.clip(np.sum(tangent[1:]*tangent[:-1],axis=1),-1,1));curvature=bend/np.maximum((ds[1:]+ds[:-1])/2,1e-12);proposal['max_curvature_times_radius']=float(np.max(curvature*tube['semiaxes'][1:-1].max(1)));proposal['monotonic_axial']=bool(np.all(np.diff(C@np.array(proposal['axis']))>0));proposal['sampled_segment_centerline_length_mm']=float(ds.sum());return tube,proposal
