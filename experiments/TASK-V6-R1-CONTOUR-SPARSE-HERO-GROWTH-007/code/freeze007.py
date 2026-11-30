"""Atomic007 prediction freeze; no GT geometry or manifest access.

The raw observations and imported historical kernels are protected by content
hash in addition to local predictions. Source photos are read only for hashes.
"""
from bootstrap007 import *
from freeze005 import table
import datetime


def expected_configurations(cases):
    main=[(c['group'],i['configuration'])for c in cases['cases']for i in c['configurations']]
    controls=[(g,c+'_CONTOUR_ONLY')for g,c in main if any(k in g for k in ['Ip_10.3','Ip_12.0'])]
    assert len(main)==11 and len(controls)==3 and len({g for g,_ in main})==8,'EXPECTED_DENOMINATOR_CHANGED'
    expected=main+controls
    assert len(set(expected))==len(expected),'DUPLICATE_CONFIGURATION'
    return expected


def _asset_records(value):
    """Traverse identity records without opening referenced GT or data files."""
    if isinstance(value,dict):
        if isinstance(value.get('path'),str)and isinstance(value.get('sha256'),str):yield value
        for x in value.values():yield from _asset_records(x)
    elif isinstance(value,list):
        for x in value:yield from _asset_records(x)


def _unique(records):
    result={}
    for row in records:
        p=str(Path(row['path']).resolve());h=row['sha256']
        if p in result:assert result[p]['sha256']==h,'INCONSISTENT_ASSET_IDENTITIES:'+p
        result[p]=dict(path=p,sha256=h,bytes=Path(p).stat().st_size)
    return [result[k]for k in sorted(result)]


def _dependencies():
    """Resolve scientific source modules actually imported in this CPU runtime."""
    import objective007,anchors007,sweep007,gates007,run005,alignment006
    wanted=[];root=Path(__file__).resolve().parents[3]
    prefixes=[root,Path('/home/liu/ring_first_3d_workspace'),c3.T3 if hasattr(c3,'T3')else Path('/nonexistent')]
    # Include imported upstream loaders, not Python/ML distributions or weights.
    prefixes.append(Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace'))
    for module in list(sys.modules.values()):
        fn=getattr(module,'__file__',None)
        if not fn:continue
        p=Path(fn).resolve()
        if p.suffix=='.py'and any(p.is_relative_to(base)for base in prefixes)and p.exists():wanted.append(p)
    relatives=[
        'TASK-E4-STRUCTURED-BODY-UPDATE-002/code/bspline_sweep.py',
        'TASK-E4-STRUCTURED-BODY-UPDATE-002/code/rmf.py',
        'TASK-E4-STRUCTURED-BODY-UPDATE-002/code/projection_gate.py',
        'TASK-E4-STRUCTURED-BODY-UPDATE-002/code/ring_collision_gate.py',
        'TASK-E4-STRUCTURED-BODY-UPDATE-002/code/common.py',
        'TASK-E4-2D-CONTOUR-GUIDED-INIT-A-HERO-001/legacy015/safe_geometry.py',
        'TASK-E4-MULTIVIEW-STRUCTURAL-UPDATE-001/code/body_update.py',
        'TASK-E4-G01-G03-GROWTH-RECOVERY-001/code/lengths.py']
    for repo in [root,Path('/home/liu/ring_first_3d_workspace')]:
        for relative in relatives:wanted.append(repo/'src/ring_first_3d/mainline/lineage/experiments'/relative)
        wanted.extend((repo/'src/ring_first_3d/mainline/lineage/experiments/TASK-E4-G01-G03-GROWTH-RECOVERY-001/code').glob('*.py'))
        for relative in ['src/ring_first_3d/contour_guided/correspondence.py','src/ring_first_3d/contour_guided/visibility.py','src/ring_first_3d/multisurface/geometry.py']:
            p=repo/relative
            if p.exists():wanted.append(p)
    # Postfreeze evaluator code is frozen now, without importing/reading GT data.
    wanted.extend((FROZEN005/'code').glob('*.py'));wanted.extend((FROZEN006/'code').glob('*.py'))
    return [asset(p)for p in sorted(set(wanted))]


def verify():
    path=T7/'PREDICTION_FREEZE.json';record=read(path)
    assert record['GT_accessed']is False
    assert record['main_configurations']==11 and record['controls']==3 and record['physical_entities']==8
    for row in record['files']:asset(row['path'],row['sha256'])
    return record


def main():
    ensure_unfrozen();cases=read(T7/'CASES.json');expected=expected_configurations(cases);codekey=key007();files=[];records=[];finals=[];rows=[];stages=[]
    for group,configuration in expected:
        folder=T7/'runs/results'/group/configuration;c=read(folder/'COMPLETE.json');assert c['key']==codekey,'STALE_COMPLETE:'+str(folder)
        for row in c['files']:
            asset(row['path'],row['sha256'])
            if Path(row['path']).suffix in ['.npz','.json']:files.append(row)
        files.extend(asset(p)for p in sorted(folder.rglob('*'))if p.is_file()and p.suffix in ['.npz','.json'])
        files.append(asset(folder/'COMPLETE.json'));result=read(folder/'RESULT.json');assert result['group']==group and result['configuration']==configuration
        frozen=read(folder/'BODY_FROZEN.json');asset(folder/'P2.npz',frozen['mesh']['sha256']);records.append(result)
        source=read(folder/'INPUTS.json');files.extend(_asset_records(source))
        for frame in source['frames']:
            for key in ['RGB','Mask']:files.append(asset(frame[key]))
        rec=source['record003']
        for ip,ih in zip(rec.get('source_indices',[]),rec.get('source_index_sha256',[])):
            asset(ip,ih);files.append(asset(ip));files.extend(_asset_records(read(ip)))
        finals.append(dict(group=group,configuration=configuration,control=result['control'],final=asset(folder/'P2.npz'),parent_P0=asset(folder/'P0.npz'),
            body_freeze=asset(folder/'BODY_FROZEN.json'),hero_alignment=asset(folder/'HERO_ALIGNMENT.json'),units='mm',
            mesh_contract='V/F/F_solid authoritative; original inherited metadata provenance only; new topology in GROWTH_MAPPING.json; Raw and aligned HERO separate',
            camera_transform_policy='unchanged frozen003 fixed metric video transforms',source_bias_policy='unchanged003 b; post-Body aligned field separate'))
        ev=read(folder/'EVALUATION.json')
        for state in ['P0','P1','P2']:
            a=ev[state];rows.append(dict(group=group,configuration=configuration,state=state,status=result['status'],**a['summary'],anchor_MAE_mm=a['anchors']['MAE_mm'],anchor_P95_mm=a['anchors']['P95_mm']))
        for block in read(folder/'STAGES.json'):
            stages.append(dict(group=group,configuration=configuration,stage=block['stage'],accepted=block['accepted'],steps=block['steps'],reasons=';'.join(sorted({r for trial in block['trials']for r in trial['reasons']}))))
        growth=read(folder/'GROWTH.json')
        for i,trial in enumerate(growth.get('gate_trials',[])):
            stages.append(dict(group=group,configuration=configuration,stage='SWEEP_CANDIDATE_'+str(i),accepted=trial['accepted'],steps=None,reasons=';'.join(trial['reasons'])))
    files.extend(_asset_records(cases));files.extend(_asset_records(read(T7/'evidence/INPUT_AUDIT.json')))
    for row in _asset_records(read(T7/'evidence/READONLY_CONTROLS.json')):asset(row['path'],row['sha256'])
    science=['bootstrap007.py','anchors007.py','objective007.py','sweep007.py','run007.py','gates007.py','freeze007.py','gt007.py','posthero007.py','diagnostics007.py','boolean_diagnostic007.py','python007.sh']
    files.extend(asset(T7/'code'/n)for n in science)
    for name in ['config.json','CASES.json','PLAN.md','TASK.md','BOOLEAN_DIAGNOSTIC_PROTOCOL.md','evidence/BOOLEAN_IMPORT_REPAIR.json','evidence/KERNEL_HASHES.json','evidence/INPUT_AUDIT.json','evidence/READONLY_CONTROLS.json']:files.append(asset(T7/name))
    files.extend(asset(p)for p in sorted((T7/'evidence/protected_inputs').rglob('*'))if p.is_file())
    # Loading alignment006 must preserve007's output boundary: no adapter source edits.
    sys.modules['bootstrap006']=sys.modules['bootstrap007']
    dependencies=_dependencies();save(T7/'evidence/EXECUTED_DEPENDENCIES.json',dependencies);files.extend(dependencies);files.append(asset(T7/'evidence/EXECUTED_DEPENDENCIES.json'))
    save(T7/'FINAL_INPUTS.json',finals);files.append(asset(T7/'FINAL_INPUTS.json'));table(T7/'evidence/OBSERVATIONS.csv',rows);table(T7/'evidence/STAGES.csv',stages)
    files=_unique(files)
    for row in files:asset(row['path'],row['sha256'])
    assert codekey==key007(),'SCIENTIFIC_CODE_CHANGED_DURING_FREEZE'
    save(T7/'PREDICTION_FREEZE.json',dict(schema='007_frozen_predictions_before_GT_v1',UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        base_commit='e9a5cbb8ecdfe035424e541ca5420bb49da994fa',code_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=T7).decode().strip(),code_key=codekey,
        GT_accessed=False,GT_manifest_accessed=False,physical_entities=8,main_configurations=11,controls=3,records=records,files=files,
        scientific_boundary='Body frozen before display-only HERO alignment; all raw anchors/cameras/b003 unchanged; HOLDOUT does not select'))
    print('FROZEN007',len(records),'configs',len(files),'unique files',sha(T7/'PREDICTION_FREEZE.json'),flush=True)

if __name__=='__main__':main()
