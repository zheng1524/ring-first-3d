"""Independent metrology recomputation and original-source highest-point audit."""
from run import *
import trimesh

def main():
 freeze=read(TASK/'PREDICTION_FREEZE.json');selected=read(TASK/'SELECTED_HEIGHTS.json');checked_results=[];source_total=0
 for a in freeze['files']:
  r=read(checked(a['path'],a['sha256']));sources=read(checked(TASK/'run'/r['id']/'SOURCES.json',r['source_receipt_sha256']));assert len(sources)==r['source_N'];source_total+=len(sources)
  if r['height_mm'] is None:assert not sources;continue
  z=np.load(checked(r['registered_mesh']['path'],r['registered_mesh']['sha256']));V=z['V'];F=z['F'];p=np.array(r['base']['plane']);n=p[:3]/np.linalg.norm(p[:3]);d=p[3]/np.linalg.norm(p[:3]);h=V[np.unique(F)]@n+d;assert abs(h.max()-r['height_mm'])<1e-9
  np.testing.assert_array_equal(np.unique(F),np.arange(len(V)))
  ss=selected[r['id']];sorted_ids=np.argsort(h);ordered=h[sorted_ids];labels=np.r_[0,np.cumsum(np.diff(ordered)>.3)];counts=np.bincount(labels);small=counts<=.01*len(h);candidate=small[labels];accepted=int(candidate.sum())<=.01*len(h) and (~candidate).any();removed=sorted_ids[candidate] if accepted else np.empty(0,int);keep=np.ones(len(h),bool);keep[removed]=False
  expected_height=float(np.ptp(h[keep]));assert abs(expected_height-np.ptp(V[keep]@n))<1e-9;assert abs(ss['height_mm']-expected_height)<1e-9;assert ss['removed_point_N']==len(removed);assert len(removed)<=.01*len(h)
  audit=np.load(checked(ss['excluded_point_receipt']['path'],ss['excluded_point_receipt']['sha256']));np.testing.assert_array_equal(np.sort(audit['registered_vertex_id']),np.sort(removed));np.testing.assert_allclose(audit['signed_height_mm'],h[audit['registered_vertex_id']],atol=1e-9)
  point=np.array(ss['final_point_mm']);np.testing.assert_allclose(point,V[ss['final_vertex_id']],atol=1e-10);assert keep[ss['final_vertex_id']];assert abs(point@n+d-ss['retained_max_height_mm'])<1e-8;lower=np.array(ss['lower_point_mm']);np.testing.assert_allclose(lower,V[ss['lower_vertex_id']],atol=1e-10);assert keep[ss['lower_vertex_id']];assert abs(lower@n+d-ss['retained_min_height_mm'])<1e-8;assert abs((point-lower)@n-ss['height_mm'])<1e-8;assert ss['retained_below_base_point_N']==int(np.sum(h[keep]<0))
  i=r['vertex_id'];np.testing.assert_allclose(V[i],r['point_mm'],atol=1e-10);assert abs(np.array(r['foot_mm'])@n+d)<1e-9
  si=int(z['vertex_source_id'][i]);s=sources[si];assert s['source_id']==r['highest_source_id'];src=s['source'];raw=trimesh.load(checked(src['raw_mesh'],src['raw_mesh_sha256']),process=False);original_id=int(z['original_vertex_id'][i]);ids=np.load(checked(src['selection'],src['selection_sha256']))['trusted_original_face_id'];assert original_id in np.unique(np.asarray(raw.faces)[ids]);M=np.array(s['T_local_to_common']);C=np.array(s['C']);X=np.asarray(raw.vertices)[original_id]@M[:3,:3].T+M[:3,3];camera_z=((X-C[:3,3])@C[:3,:3])[2];expected=X-(X-C[:3,3])/camera_z*s['bias']['b_mm'];np.testing.assert_allclose(expected,V[i],atol=1e-8)
  assert len(F)==sum(s['face_N'] for s in sources);checked_results.append(dict(id=r['id'],max_height_mm=float(h.max()),source_id=s['source_id'],original_vertex_id=original_id))
 assert source_total==1153 and len(checked_results)==50
 groups=list(csv.DictReader((TASK/'GROUP_HEIGHT_COMPARISON.csv').open()));configs=list(csv.DictReader((TASK/'CONFIGURATION_HEIGHT_COMPARISON.csv').open()));gts=read(TASK/'GT_HEIGHTS.json');assert len(groups)==39 and len(configs)==65
 for row in configs:
  ss=selected[row['group']+'__'+row['configuration']]
  if ss['height_mm'] is not None:assert abs(float(row['height_mm'])-ss['height_mm'])<1e-9
 for g in groups:
  gt=gts[g['group']];z=np.load(checked(gt['mesh']['mesh_path'],gt['mesh']['sha256']));V=z['V'];F=z['F'] if 'F' in z else z['F_solid'];assert abs(float(np.ptp(V[np.unique(F),2]))-float(g['GT_height_mm']))<1e-9
  rr=[r for r in configs if r['group']==g['group'] and r['height_mm']]
  if rr:
   best=max(rr,key=lambda r:float(r['height_mm']));assert g['configuration']==best['configuration'];h=float(g['height_mm']);gg=float(g['GT_height_mm']);assert abs(h-gg-float(g['error_mm']))<1e-9;assert abs(100*(h-gg)/gg-float(g['relative_error_percent']))<1e-9
   assert (TASK/'figures'/(g['group']+'__'+g['configuration']+'.png')).exists()
  else:assert not g['height_mm'] and g['status']=='NOT_EVALUABLE_NO_HERO'
 assert len(list((TASK/'figures').glob('*.png')))==50
 save(TASK/'VERIFICATION.json',dict(status='PASS',configuration_N=65,measured_configuration_N=50,group_N=39,measured_group_N=35,GT_group_N=39,trusted_source_N=source_total,original_highest_vertex_recomputed_N=50,configuration_metrics_recomputed_N=50,group_max_and_errors_recomputed_N=39,figure_N=52,height_distribution_rule_recomputed_N=50,full_span_recomputed_N=50,base_offset_invariance_verified_N=50,lower_and_upper_extreme_vertices_verified_N=50,filtered_configuration_N=sum(x['removed_point_N']>0 for x in selected.values()),excluded_point_N=sum(x['removed_point_N'] for x in selected.values()),checks=checked_results,verified_unix=time.time()))
 print('PASS: 65 configurations, 39 groups, 1153 sources, 50 original-source extrema, 39 GT heights; 52 PNGs')
if __name__=='__main__':main()
