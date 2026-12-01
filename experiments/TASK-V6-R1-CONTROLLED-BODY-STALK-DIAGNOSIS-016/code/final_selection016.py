"""One-factor replay of original final-selection AST on fixed native-accepted pools."""
from context016 import *
import ast,inspect,copy
import accept015

def select_fixed(eligible,body_near_tolerance=.1):
    tree=ast.parse(inspect.getsource(accept015.finish));body=tree.body[0].body
    pos=next(j for j,n in enumerate(body) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='selected' for t in n.targets))
    part=ast.Module(body=copy.deepcopy(body[pos:pos+2]),type_ignores=[])
    count=0
    for n in ast.walk(part):
        if isinstance(n,ast.Constant) and n.value==.1:n.value=body_near_tolerance;count+=1
    assert count==1
    ns=dict(accept015.__dict__,eligible=eligible);exec(compile(ast.fix_missing_locations(part),'original_accept015_final_selection','exec'),ns)
    return ns['selected']

def selection_replay():
    rows=[]
    for label,path in [(str(i),old(i)/'RESULT.json') for i in range(11)]+[('6_HISTORICAL_INJECTION',T/'real/replay/6/native_diagnosis/RESULT.json')]:
        r=read(path);eligible=[c for c in r['shortlisted'] if c['status']=='ACCEPTED'];off=select_fixed(eligible);on=select_fixed(eligible,0.)
        cid=lambda c:c['id'] if c else 'P1'
        assert cid(off)==cid(r['selected'])
        rows.append(dict(case=label,group=r['group'],configuration=r['configuration'],pool_sha256=sha(path),accepted_N=len(eligible),OFF_selected=cid(off),ON_selected=cid(on),OFF_native_px=off['local']['after_px'] if off else float('nan'),ON_native_px=on['local']['after_px'] if on else float('nan'),changed=cid(off)!=cid(on),oracle=False,historical_candidate_injected=label.endswith('INJECTION'),one_factor='near body preference tolerance .1px -> 0px; same candidates, native gates, metrics; diagnostic only'))
    table(T/'evidence/FINAL_SELECTION_FIXED_POOL.csv',rows)
    print('016_FINAL_SELECTION_REPLAY',len(rows),flush=True)

if __name__=='__main__':selection_replay()
