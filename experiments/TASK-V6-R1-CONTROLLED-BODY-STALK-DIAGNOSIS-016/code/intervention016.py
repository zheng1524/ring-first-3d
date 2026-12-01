"""One native-gate ablation; all other original acceptance checks remain unchanged."""
from context016 import *
import ast,inspect
import accept015

def depth_tie_decision(arm,local,depth):
    vals=[local.get('before_px'),local.get('after_px'),depth.get('before_mm'),depth.get('after_mm')]
    if arm!='BODY' or any(v is None or not np.isfinite(v) for v in vals):return False
    before,after,db,da=vals
    return bool(after<=before+1e-6 and da<db-1e-6)

def _allow_depth_tie(arm,local,fit,p1,body,anchors,checks):
    if arm!='BODY':return False
    from candidates014 import body_depth_score
    depth=body_depth_score(fit,p1,body,anchors);allowed=depth_tie_decision(arm,local,depth)
    checks['contour_tie_depth_gate']=dict(depth=depth,allowed=allowed,rule='body only; contour non-worse; original007 fixed valid depth strictly improves; all remaining guards unchanged')
    return allowed

def native_finish(scoped=False):
    if not scoped:return accept015.finish
    tree=ast.parse(inspect.getsource(accept015.finish));count=0
    class Change(ast.NodeTransformer):
        def visit_Expr(self,node):
            nonlocal count
            c=node.value
            if isinstance(c,ast.Call) and isinstance(c.func,ast.Attribute) and isinstance(c.func.value,ast.Name) and c.func.value.id=='why' and c.func.attr=='append' and len(c.args)==1 and isinstance(c.args[0],ast.Constant) and c.args[0].value=='NO_FIXED_WINDOW_IMPROVEMENT':
                count+=1
                test=ast.parse('not _allow_depth_tie(arm,local,fit,p1,body,anchors,checks)',mode='eval').body
                return ast.If(test=test,body=[node],orelse=[])
            return node
    tree=Change().visit(tree);assert count==1
    ns=dict(accept015.__dict__,_allow_depth_tie=_allow_depth_tie);exec(compile(ast.fix_missing_locations(tree),str(Path(accept015.__file__))+'::body_contour_tie_gate','exec'),ns)
    return ns['finish']
