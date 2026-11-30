"""Selection contracts, without real images or Body/GT supervision."""
from types import SimpleNamespace
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'TASK-V6-R1-HERO-BODY-ALTERNATING-PILOT-005/code'))
from anchors007 import select_candidates, source_parent_overlap

def rows(nsource=20,n=8):
 out=[]
 for i in range(nsource):
  for k in range(n):
   out.append(dict(source_index=i,sample_index=k,video='v'+str(i%2),direction_bin=i%3,region=['TOP_PROXY','SIDE_PROXY','NECK_VISIBLE_SIDE_PROXY'][k%3],quality=1.,raw_D=10.,b003=0.,corrected_axial_Z=10.,world=[k*.2,i*.1,10.],rejection_reasons=[],parent_ids=[100*i,100*i+1],source_id=str(i)))
 return out

def test_budget_and_full_denominator():
 r=rows();result=select_candidates(r)
 assert len(result['selected'])==48
 assert len(result['candidates'])==160
 for i in range(20):assert sum(x['source_index']==i for x in result['selected'])<=4
 assert abs(sum(x['weight'] for x in result['selected'])-1)<1e-10
 assert len({x['video'] for x in result['selected']})==2
 assert len({x['region'] for x in result['selected']})==3

def test_rejected_rows_preserved_and_unselected_weight_zero():
 r=rows(2);r[0]['rejection_reasons']=['TARGET_SUPPORT_TOUCH_HOLDOUT'];r[1]['rejection_reasons']=['RING_OCCLUDED']
 result=select_candidates(r)
 assert len(result['candidates'])==16
 assert not any(x['sample_index'] in [0,1] and x['source_index']==0 for x in result['selected'])
 assert all(x['weight']==0 for x in result['candidates'] if not x['selected'])

def test_body_distance_not_selection_cutoff():
 r=rows(2);a=select_candidates(r)
 for x in r:x['body_distance_mm']=1000.
 b=select_candidates(r)
 assert [(x['source_index'],x['sample_index'])for x in a['selected']]==[(x['source_index'],x['sample_index'])for x in b['selected']]

def test_correlated_sources_do_not_multiply_total_vote():
 r=rows(3)
 for x in r:x['video']='v';x['direction_bin']=0;x['region']='SIDE_PROXY';x['parent_ids']=[1,2] if x['source_index']<2 else [10,20]
 a=select_candidates(r)['selected'];correlated=sum(x['weight']for x in a if x['source_index']<2);independent=sum(x['weight']for x in a if x['source_index']==2)
 assert abs(correlated-independent)<1e-10
 assert source_parent_overlap({'parent_ids':[1,2]}, {'parent_ids':[2,3]})==1/3

def test_native_local_geometry_keeps_sloped_surface_rejects_jump():
 from anchors007 import _local
 yy,xx=np.mgrid[:13,:13];D=8+.2*xx+.1*yy
 err,_,ok=_local(D,np.array([[6,6]]))
 assert ok[0] and err[0]<1e-10
 D[:,7:]+=2
 err,_,ok=_local(D,np.array([[6,6]]))
 assert ok[0] and err[0]>.15

def test_source_support_held_identity_prevents_eligibility():
 from source005 import source_fit_mask
 frames=[dict(case='v',id='raw_000001',index=0,role='FIT'),dict(case='v',id='raw_000010',index=1,role='HOLDOUT')]
 src=[dict(meta=dict(case='v',reference=0,raw_target=1,support=[10])),dict(meta=dict(case='v',reference=4,raw_target=40,support=[41]))]
 np.testing.assert_array_equal(source_fit_mask(frames,src),[False,True])

def test_direction_bins_separate_oblique_views_without_held_influence():
 from anchors007 import direction_bins
 a=np.deg2rad(25);axes=[np.array([0,0,1.]),np.array([np.sin(a),0,np.cos(a)]),np.array([1.,0,0])]
 C=[]
 for axis in axes:
  c=np.eye(4);c[:3,2]=axis;C.append(dict(C=c,meta=dict(case='v')))
 bins=direction_bins(C,np.array([True,True,False]))
 assert bins[0]!=bins[1] and bins[2]==-1
