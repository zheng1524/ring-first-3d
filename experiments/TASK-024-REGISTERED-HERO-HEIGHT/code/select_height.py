"""User-requested post-review height rule; geometry and baseline freeze remain immutable."""
from run import *
from height import select_height

def main():
 policy=dict(rule='Sort all referenced trusted-vertex heights; include P99 as first upper-tail value. If any adjacent upper-tail interval is >0.3 mm, use P99; otherwise use maximum.',jump_threshold_mm=.3,percentile=99,percentile_method='numpy linear percentile over all source-specific trusted vertices; no area weighting or overlap deduplication',authorization='User: 如果P99和最高点之间有跳变，则取P99',scope='same rule for every configuration; then group maximum of final heights',post_review_revision=True,GT_threshold_tuning=False,limitations='Operational discontinuity heuristic, not a calibrated statistical test; dense connected spikes can survive; sparse valid tips can trigger; historical GT already viewed before user revision')
 save(TASK/'HEIGHT_POLICY.json',policy);rows={}
 for a in read(TASK/'PREDICTION_FREEZE.json')['files']:
  r=read(checked(a['path'],a['sha256']))
  if r['height_mm'] is None:rows[r['id']]=dict(height_mm=None,raw_max_height_mm=None,p99_height_mm=None,max_minus_p99_mm=None,tail_gap_mm=None,use_p99=False,height_method='NOT_EVALUABLE');continue
  z=np.load(checked(r['registered_mesh']['path'],r['registered_mesh']['sha256']));V=z['V'];used=np.unique(z['F']);p=np.array(r['plane']);h=V[used]@p[:3]+p[3];out=select_height(h);assert abs(out['raw_max_height_mm']-r['height_mm'])<1e-9
  # P99 is interpolated, so place its arrow on an actual trusted edge crossing that height.
  if out['use_p99']:
   q=out['height_mm'];F=z['F'];allh=V@p[:3]+p[3];hs=allh[F];face=F[np.flatnonzero((hs.min(1)<=q)&(hs.max(1)>=q))[0]];a,b=face[np.argmin(allh[face])],face[np.argmax(allh[face])];t=(q-allh[a])/(allh[b]-allh[a]);point=V[a]+t*(V[b]-V[a]);out.update(final_point_mm=point,final_foot_mm=point-q*p[:3],point_definition='P99 level on a trusted triangle edge, interpolated')
  else:out.update(final_point_mm=r['point_mm'],final_foot_mm=r['foot_mm'],point_definition='Original maximum trusted vertex')
  rows[r['id']]=out
 save(TASK/'SELECTED_HEIGHTS.json',rows);save(TASK/'HEIGHT_SELECTION_FREEZE.json',dict(files=[dict(path=str(TASK/n),sha256=sha(TASK/n)) for n in ['PREDICTION_FREEZE.json','HEIGHT_POLICY.json','SELECTED_HEIGHTS.json']],changed_N=sum(r['use_p99'] for r in rows.values()),created_unix=time.time(),GT_geometry_read_in_this_selection=False));print('P99 substitutions:',[(k,r['raw_max_height_mm'],r['height_mm']) for k,r in rows.items() if r['use_p99']])
if __name__=='__main__':main()
