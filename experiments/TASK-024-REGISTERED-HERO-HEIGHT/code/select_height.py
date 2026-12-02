"""Analyze the full base-normal point-height distribution without GT input."""
from run import *
from height import select_height

def main():
 policy=dict(version='height_distribution_v2',rule='Project all referenced trusted HERO vertices onto the normalized base normal. Split sorted signed heights at gaps >0.3 mm. Exclude isolated components only if each contains <=1% of points AND their combined population is <=1%; otherwise retain them. Final height is the maximum retained height relative to the original base.',gap_threshold_mm=.3,minority_fraction_cap=.01,point_distribution='All source-specific trusted vertices; no area weighting or overlap deduplication. P99 is diagnostic only.',authorization='User: 在基底垂直方向上点云的高度分布；少数点严重和其他点偏离则不计入统计',scope='same rule for all configurations; group maximum of final heights; no geometry deletion or refitting',post_review_revision=True,GT_threshold_tuning=False,limitations='Conservative 1-D isolated-component heuristic, not a calibrated statistical outlier test. Continuous spikes can survive; a genuine isolated sparse tip can be excluded. Source overlap and sampling density affect counts. Weak base uncertainty remains.')
 save(TASK/'HEIGHT_POLICY.json',policy);rows={}
 for a in read(TASK/'PREDICTION_FREEZE.json')['files']:
  r=read(checked(a['path'],a['sha256']))
  if r['height_mm'] is None:
   rows[r['id']]=dict(height_mm=None,raw_max_height_mm=None,p99_height_mm=None,distribution_gap_mm=None,point_N=0,removed_point_N=0,retained_point_N=0,removed_fraction=0,height_method='NOT_EVALUABLE');continue
  z=np.load(checked(r['registered_mesh']['path'],r['registered_mesh']['sha256']));V=z['V'];used=np.unique(z['F']);p=np.array(r['plane']);h=V[used]@p[:3]+p[3];out=select_height(h);assert abs(out['raw_max_height_mm']-r['height_mm'])<1e-9
  removed=used[out.pop('removed_indices')];i=int(used[out.pop('final_point_index')]);q=out['height_mm'];point=V[i];folder=TASK/'run'/r['id'];outlier_path=folder/'EXCLUDED_HEIGHT_POINTS.npz'
  np.savez_compressed(outlier_path,registered_vertex_id=removed,original_vertex_id=z['original_vertex_id'][removed],source_id=z['vertex_source_id'][removed],signed_height_mm=V[removed]@p[:3]+p[3])
  out.update(final_vertex_id=i,final_point_mm=point,final_foot_mm=point-q*p[:3],final_source_index=int(z['vertex_source_id'][i]),point_definition='Highest retained original trusted vertex',excluded_point_receipt=dict(path=str(outlier_path),sha256=sha(outlier_path)))
  rows[r['id']]=out
 save(TASK/'SELECTED_HEIGHTS.json',rows);save(TASK/'HEIGHT_SELECTION_FREEZE.json',dict(files=[dict(path=str(TASK/n),sha256=sha(TASK/n)) for n in ['PREDICTION_FREEZE.json','HEIGHT_POLICY.json','SELECTED_HEIGHTS.json']],filtered_configuration_N=sum(r['removed_point_N']>0 for r in rows.values()),height_changed_N=sum(r['height_mm'] is not None and r['height_mm']!=r['raw_max_height_mm'] for r in rows.values()),created_unix=time.time(),GT_geometry_read_in_this_selection=False));print('Excluded point counts / final heights:',[(k,r['removed_point_N'],r['raw_max_height_mm'],r['height_mm']) for k,r in rows.items() if r['removed_point_N']])
if __name__=='__main__':main()
