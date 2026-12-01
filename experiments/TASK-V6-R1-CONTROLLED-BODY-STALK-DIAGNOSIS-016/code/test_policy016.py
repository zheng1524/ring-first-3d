from policy016 import rank_fixed

def fixture(extra=False):
    def c(name,contour,depth,status):
        return dict(id=name,status='GENERATED',local=dict(after_px=contour),HERO=dict(loss_mm=depth),direction_overlap=dict(status=status))
    candidates=[c('A',.2,1.,'BODY_FIRST_DEPTH_ONLY'),c('B',.3,.1,'BODY_FIRST_DEPTH_ONLY')]
    if extra:candidates.append(c('UNRELATED_BAD',9.,3.,'CONFLICTING_HERO_SOURCES'))
    return dict(candidates=candidates,HERO=dict(P1=dict(loss_mm=1.),sources=[dict(source_id='s1',video='v',parent_ids=[1],N=8),dict(source_id='s2',video='v',parent_ids=[2],N=8)]))

def test_baseline_global_conflict_changes_unrelated_ranking():
    a=rank_fixed(fixture(),False);b=rank_fixed(fixture(True),False)
    assert a['HERO']['hero_order'][0]=='B'
    assert b['HERO']['hero_order'][0]=='A'

def test_scope_intervention_preserves_unaffected_scores():
    a=rank_fixed(fixture(),True);b=rank_fixed(fixture(True),True)
    aa={c['id']:c['rank_hero'] for c in a['candidates']};bb={c['id']:c['rank_hero'] for c in b['candidates']}
    assert aa['A']==bb['A'] and aa['B']==bb['B']
    assert a['HERO']['hero_order'][0]==b['HERO']['hero_order'][0]=='B'
