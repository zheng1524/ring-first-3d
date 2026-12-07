import importlib.util
from pathlib import Path
P=Path(__file__).resolve().parents[1]/'code/report.py'
s=importlib.util.spec_from_file_location('expand_report',P);r=importlib.util.module_from_spec(s);s.loader.exec_module(r)

def pair(pid,group='g1',cross=False,new=True):
 return dict(pair_id=pid,group=group,cross_video=cross,new_group=new,old_group=not new,historical_pair=False,independent_B=True,parent_disjoint=None,ring_historical_geometry_pass=False)
def rows(p,success=True):
 return [dict(p,method=m,registered_pair=success,geometric_pair=success if m=='SIFT' else False,scale_valid=success,render_status='SUCCESS' if success else 'NOT_EVALUABLE',prediction_valid_pixels=8 if success else None,IoU=.5 if success else None,target_coverage=.8 if success else None,shared_B_RGB_MAE_0_255=10 if success else None,reason=None if success else 'GEOMETRY',failure_stage=None if success else 'POSE') for m in r.METHODS]

def test_group_equal_weight_uses_groups_not_repeated_pairs_and_keeps_noA():
 pairs=[pair('a'),pair('b'),pair('c'),pair('d','g2')]
 data=rows(pairs[0])+rows(pairs[1])+rows(pairs[2],False)+rows(pairs[3])
 groups=[dict(group=n,selected_A=[] if n=='g3' else [{}],old_group=False,new_group=True,prelisted_videos=['v1','v2'],physical_design=n,M4_status='CONNECTED') for n in ['g1','g2','g3']]
 summary=r.group_summary(groups,pairs,data,[],[])
 assert len(summary)==3
 assert next(x for x in summary if x['group']=='g3')['pair_denominator']==0
 assert next(x for x in summary if x['group']=='g3')['SIFT_metric_pose_fraction'] is None
 result=r.aggregate(groups,pairs,data,summary,[])
 assert result['cohorts']['all']['methods']['SIFT']['metric_pose']==3
 assert result['cohorts']['all']['methods']['SIFT']['denominator']==4
 assert result['group_equal_weight']['SIFT']['metric_pose_fraction_mean']==(2/3+1)/2
 assert result['group_equal_weight']['SIFT']['contributing_groups']==2

def test_cross_ranking_tie_is_fraction_then_name_and_never_truthscore():
 pairs=[pair('z','a',True),pair('b','a',True),pair('x','b',True),pair('y','b',True),pair('w','b',True),pair('q','c',True)]
 data=sum([rows(p,p['pair_id']!='w') for p in pairs],[])
 groups=[dict(group=n,selected_A=[{}],old_group=False,new_group=True,prelisted_videos=['v1','v2'],physical_design=n,M4_status='CONNECTED') for n in ['a','b','c']]
 diffs=[dict(pair_id=k,D_image=.2) for k in ['z','b','x','y','q']]
 summary=r.group_summary(groups,pairs,data,diffs,[]);rank=r.group_ranking(summary,pairs,data,diffs)
 assert [x['group'] for x in rank]==['a','b','c']
 assert rank[0]['representative_pair_id']=='b'

def test_duplicate_or_missing_method_rows_fail_closed():
 p=pair('a')
 for data in [rows(p)[:1],rows(p)+rows(p)]:
  try:r.validate_pair_rows([p],data)
  except ValueError:pass
  else:raise AssertionError('invalid denominator accepted')

def test_ring_q1_is_diagnostic_not_deleted_from_main():
 p=pair('a');data=rows(p)
 result=r.cohort_summary([p],data,[])
 assert result['methods']['Ring_first']['metric_pose']==1
 assert result['methods']['Ring_first']['geometry']==0
 assert result['methods']['Ring_first']['render']==1
def test_null_D_is_not_comparable_or_a_representative():
 p=pair('empty','g1',True);data=rows(p)
 result=r.cohort_summary([p],data,[dict(pair_id='empty',D_image=None)])
 assert result['joint_render']==1 and result['D_evaluable']==0
 groups=[dict(group='g1',selected_A=[{}],old_group=False,new_group=True,prelisted_videos=['v1','v2'],physical_design='g1',M4_status='CONNECTED')]
 summary=r.group_summary(groups,[p],data,[dict(pair_id='empty',D_image=None)],[])
 rank=r.group_ranking(summary,[p],data,[dict(pair_id='empty',D_image=None)])
 assert rank[0]['representative_pair_id'] is None

def test_independent_B_truth_comparison_excludes_parent_leakage():
 a=pair('independent');b=pair('parent');b['independent_B']=False
 data=rows(a)+rows(b)
 for row in data:
  row['IoU']=.9 if row['pair_id']=='independent' else .1
 result=r.cohort_summary([a],data,[])
 assert result['true_B']['metrics']['IoU']['paired_denominator']==1
 assert result['true_B']['metrics']['IoU']['Ring_first_mean']==.9
