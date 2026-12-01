"""One-factor proposal experiment: depth-residual regional priority, same two-patch budget."""
from context016 import *
from adapter016 import load_control,install_control_guard
import ast,inspect,copy
import regions014,candidates014,hero015,hypotheses015

def depth_region_locator():
    tree=ast.parse(inspect.getsource(regions014.locate));count=0
    for n in ast.walk(tree):
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and isinstance(n.func.value,ast.Name) and n.func.value.id=='candidates' and n.func.attr=='sort':
            kw=next(k for k in n.keywords if k.arg=='key')
            kw.value=ast.parse("lambda r: (abs(r['depth_axial_median_mm']) if np.isfinite(r['depth_axial_median_mm']) else 0., r['quality'])",mode='eval').body;count+=1
    assert count==1
    ns=dict(regions014.__dict__);exec(compile(ast.fix_missing_locations(tree),str(Path(regions014.__file__))+'::depth_region_priority','exec'),ns)
    return ns['locate']

def body_ablation(name):
    install_control_guard();manifest,fit,p1,ev,anchors=load_control(name);root=T/'controls'/name
    assert (root/'BLIND_FREEZE.json').exists()
    out=root/'body_region_ablation';assert not (out/'PREDICTION_FREEZE.json').exists()
    regions,audit,corr,frames=depth_region_locator()(fit,p1,ev,anchors)
    save(out/'REGIONS.json',dict(regions=regions,audit=audit,one_factor='candidate region sort key only; original two-patch budget, geodesic construction and amount schedule unchanged'))
    roi=hypotheses015.full_windows(ev);oldfirst=read(root/'blind/015/FIRST.json');cs=[copy.deepcopy(c) for c in oldfirst['candidates'] if c['arm']!='BODY014']
    for r in regions:
        for j,amount in enumerate([-.3,-.15,.15,.3]):
            body,mapping=candidates014.body_candidate(p1,r,amount);d=out/('region_%02d'%r['index'])/('BODY_%02d'%j);d.mkdir(parents=True,exist_ok=True);np.savez_compressed(d/'CANDIDATE.npz',**body);save(d/'MAPPING.json',mapping)
            local=regions014.score(ev,body,roi)
            cs.append(dict(id='DEPTH_REGION_BODY_%d_%d'%(r['index'],j),arm='BODY014',candidate_path=str(d/'CANDIDATE.npz'),candidate_sha256=sha(d/'CANDIDATE.npz'),mapping_path=str(d/'MAPPING.json'),status='GENERATED',local=local,exposure=dict(status='NOT_APPLICABLE_SAME_TOPOLOGY'),generator_control_mm=None,amount_mm=amount,region_vertex=r['vertex']))
    hero=hero015.compare_batch(fit,p1,cs,anchors)
    save(out/'FIRST.json',dict(index=0,group=name,configuration='CONTROL',candidates=cs,HERO=hero,changed_factor='body region sorting only; other coarse meshes reused byte-for-byte',formal_P2=False,GT_read=False,HOLDOUT_read=False))
    save(out/'PREDICTION_FREEZE.json',dict(status='PROPOSAL_ABLATION_FROZEN',files={str(p.relative_to(out)):sha(p) for p in sorted(out.rglob('*')) if p.is_file()},code_sha256=sha(Path(__file__))))
    print('016_BODY_REGION_ABLATION_FROZEN',name,[r['vertex'] for r in regions],flush=True)
