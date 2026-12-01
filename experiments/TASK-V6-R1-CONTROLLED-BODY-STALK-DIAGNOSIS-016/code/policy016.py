"""Single-factor replay of the ORIGINAL 015 ranking block on identical observations.

No second depth evaluator: compile its original AST tail verbatim. Diagnostic ON
changes only the assignment to the batch-global conflict switch. Candidate-local
conflict receipts stay intact. This is a causal ablation, not a validated release.
"""
from context016 import *
import ast,copy

def ranking_block(scoped):
    path=T15/'code/hero015.py'
    frozen=next(r for r in read(T15/'PREDICTION_FREEZE.json')['code'] if r['path']==str(path))
    assert sha(path)==frozen['sha256']
    fn=next(n for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='compare_batch')
    start=next(i for i,n in enumerate(fn.body) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='meaningful' for t in n.targets))
    body=copy.deepcopy(fn.body[start:]);changed=0
    if scoped:
        for n in body:
            if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='conflict' for t in n.targets):
                assert isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name) and n.value.func.id=='any'
                n.value=ast.Constant(False);changed+=1
        assert changed==1
    new=ast.FunctionDef(name='original_rank',args=ast.arguments(posonlyargs=[],args=[ast.arg(arg=k) for k in ['good','outcomes','source_records']],vararg=None,kwonlyargs=[],kw_defaults=[],kwarg=None,defaults=[]),body=body,decorator_list=[])
    module=ast.fix_missing_locations(ast.Module(body=[new],type_ignores=[]));ns=dict(np=np);exec(compile(module,str(path)+'::ranking_block','exec'),ns)
    return ns['original_rank']

def rank_fixed(first,scoped=False):
    first=copy.deepcopy(first);good=[c for c in first['candidates'] if c['status']=='GENERATED'];outcomes=[first['HERO']['P1']]+[c['HERO'] for c in good]
    for o in outcomes:
        if o['loss_mm'] is None:o['loss_mm']=float('nan')
    first['HERO']=ranking_block(scoped)(good,outcomes,first['HERO']['sources'])
    first['diagnostic_policy']=dict(batch_conflict_ablation=scoped,measurement_arrays_changed=False,GT_read=False,production_approved=False,source='original015 AST ranking block; only global conflict boolean disabled when ON')
    return first

def policy_cohort():
    rows=[]
    for i in range(11):
        original=read(old(i)/'FIRST.json');a=rank_fixed(original);b=rank_fixed(original,True)
        assert a['HERO']['hero_order']==original['HERO']['hero_order']
        assert a['HERO']['status']==original['HERO']['status']
        path=T/'real/policy'/str(i);save(path/'OFF.json',a);save(path/'ON.json',b)
        cc={c['id']:c for c in b['candidates'] if c['status']=='GENERATED'};form=read(old(i)/'RESULT.json');selected=form['selected']['id'] if form['selected'] else None
        rows.append(dict(index=i,group=original['group'],configuration=original['configuration'],baseline_status=a['HERO']['status'],ablation_status=b['HERO']['status'],baseline_top=a['HERO']['hero_order'][0] if a['HERO']['hero_order'] else None,ablation_top=b['HERO']['hero_order'][0] if b['HERO']['hero_order'] else None,order_changed=a['HERO']['hero_order']!=b['HERO']['hero_order'],formal015_selected=selected,formal015_fixed_depth_mm=cc[selected]['HERO']['loss_mm'] if selected else None,P1_fixed_depth_mm=b['HERO']['P1']['loss_mm'],source_N=len(b['HERO']['sources']),disjoint_parent_groups_N=b['HERO']['disjoint_parent_groups_N'],fixed_pixels=b['HERO']['P1'].get('fixed_pixel_N'),native_revalidated=False,scope='same frozen mesh/observation pool; original ranking block executed; no new formal P2'))
    table(T/'evidence/COHORT_POLICY_ABLATION.csv',rows);print('016_POLICY_COHORT_PASS',len(rows),flush=True)
