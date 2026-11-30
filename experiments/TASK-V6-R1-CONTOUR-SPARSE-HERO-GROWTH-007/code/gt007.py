"""Postfreeze007 shape scoring using unchanged005 mesh/GT evaluator.

Importing this module reads no GT metadata or geometry. Independent source
registry audits for newly added groups are supplied after prediction freeze;
there is no shape-name, dimensions, or nearest-shape fallback.
"""
from bootstrap007 import *
from freeze007 import verify,expected_configurations
from freeze005 import table
from gt_shape005 import evaluate_shape,shape_metrics
from gt005 import load_gt
import argparse,datetime


def manifest_entries(cases,prior,extras):
    groups=sorted({x['group']for x in cases['cases']});old={x['group']:x for x in prior['entries']};new={x['group']:x for x in extras};entries=[]
    for group in groups:
        if group in new:entry=dict(new[group])
        elif group in old:entry=dict(old[group])
        else:raise ValueError('POSTFREEZE_REGISTRY_AUDIT_REQUIRED:'+group)
        assert entry['group']==group
        if entry['status'].startswith('VERIFIED'):
            for key in ['mesh_path','sha256','unit_factor_to_mm']:assert key in entry,'GT_IDENTITY_FIELD_MISSING:'+key
            assert float(entry['unit_factor_to_mm'])>0
        else:
            assert entry['status']=='NO_VERIFIED_3D_GT','EXPLICIT_GT_STATUS_REQUIRED'
        entries.append(entry)
    return entries


def prepare_manifest(extras_path):
    freeze=verify();out=T7/'evidence/GT_MANIFEST.json';assert not out.exists(),'GT_MANIFEST_ALREADY_EXISTS'
    prior=read(FROZEN005/'evidence/GT_MANIFEST.json')
    extras=read(extras_path)if extras_path else []
    if isinstance(extras,dict):extras=extras['entries']
    entries=manifest_entries(read(T7/'CASES.json'),prior,extras)
    provenance=dict(prior005_manifest=asset(FROZEN005/'evidence/GT_MANIFEST.json'),new_group_audit=asset(extras_path)if extras_path else None)
    # Verify source bytes after freeze; geometry remains unopened until evaluate.
    for entry in entries:
        if entry['status'].startswith('VERIFIED'):asset(entry['mesh_path'],entry['sha256'])
    manifest=dict(schema='007_independent_postfreeze_GT_identity',UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),prediction_freeze_sha256=sha(T7/'PREDICTION_FREEZE.json'),
        pose_scope='original shape identity only; deployment pose unknown',entries=entries,provenance=provenance,
        prediction_selection_used_GT=False,independent_physical_group_N=freeze['physical_entities'])
    save(out,manifest);return manifest


def metric_row(info,state):
    x=info['states'].get(state);row=dict(group=info['group'],configuration=info['configuration'],state=state,prediction_status=info['prediction_status'],GT_status=info['status'])
    if not x:return row
    a=x['independent'];f=x['fixed_P0']['metrics'];row.update(mean_mm=a['symmetric_mean_mm'],median_mm=a['symmetric_median_mm'],P95_mm=a['symmetric_p95_mm'],
        pred_to_GT_mean_mm=a['pred_to_GT']['mean_mm'],pred_to_GT_P95_mm=a['pred_to_GT']['p95_mm'],GT_to_pred_mean_mm=a['GT_to_pred']['mean_mm'],GT_to_pred_P95_mm=a['GT_to_pred']['p95_mm'],
        fixedP0_mean_mm=f['symmetric_mean_mm'],fixedP0_P95_mm=f['symmetric_p95_mm'],volume_status=a['volume']['status'])
    for threshold in ['0.25','0.5','1.0']:
        for metric in ['F_score','GT_coverage','prediction_precision']:
            # Evaluator exposes exact primary labels; no re-normalized domain.
            values=a['thresholds'][threshold]
            if metric in values:row[metric+'_'+threshold+'mm']=values[metric]
        row['fixedP0_Fscore_'+threshold+'mm']=f['thresholds'][threshold]['F_score'];row['fixedP0_GTcoverage_'+threshold+'mm']=f['thresholds'][threshold]['GT_coverage']
    row['Fscore05']=a['thresholds']['0.5']['F_score'];row['GTcoverage05']=a['thresholds']['0.5']['GT_coverage']
    return row


def evaluate(group_filter=None):
    freeze=verify();manifest=read(T7/'evidence/GT_MANIFEST.json');assert manifest['prediction_freeze_sha256']==sha(T7/'PREDICTION_FREEZE.json'),'STALE_GT_MANIFEST'
    entries={x['group']:x for x in manifest['entries']};cfg=read(T7/'config.json')['GT_registration'];memo={};finals=read(T7/'FINAL_INPUTS.json')
    assert len(finals)==14
    for final in finals:
        group=final['group'];configuration=final['configuration']
        if group_filter and group_filter not in group:continue
        folder=Path(final['final']['path']).parent;result=read(folder/'RESULT.json');path=folder/'GT_SHAPE.json'
        if path.exists():
            existing=read(path);assert existing['prediction_freeze_sha256']==sha(T7/'PREDICTION_FREEZE.json')and existing['GT_identity']==entries[group],'STALE_GT_SCORE';continue
        entry=entries[group];info=dict(group=group,configuration=configuration,prediction_status=result['status'],prediction_freeze_sha256=sha(T7/'PREDICTION_FREEZE.json'),
            GT_identity=entry,driver_sha256=sha(__file__),evaluator_sha256=sha(FROZEN005/'code/gt_shape005.py'),states={},prediction_changed=False,
            pose_scope='independent per-state SE(3), scale1, rigid-aligned shape only; fixedP0 transform also reported; not deployment/Ring absolute accuracy')
        if not entry['status'].startswith('VERIFIED'):
            info['status']='NO_VERIFIED_3D_GT';save(path,info);continue
        gt=load_gt(entry);T0=None
        for state in ['P0','P1','P2']:
            pred=dict(np.load(folder/(state+'.npz')));digest=hashlib.sha256(np.ascontiguousarray(pred['V']).tobytes()+np.ascontiguousarray(pred['F']).tobytes()+entry['sha256'].encode()).hexdigest()
            if digest not in memo:memo[digest]=evaluate_shape(pred,gt,volume_comparable=entry.get('volume_comparable',False),samples=cfg['surface_samples'],iterations=cfg['iterations'],seed=5005)
            score=dict(memo[digest])
            if state=='P0':T0=np.asarray(score['T'])
            score['fixed_P0']=dict(T=T0,metrics=shape_metrics(pred,gt,T0,samples=cfg['surface_samples'],seed=5005,volume_comparable=entry.get('volume_comparable',False)))
            info['states'][state]=score;print('GT007',group,configuration,state,round(score['independent']['symmetric_mean_mm'],6),flush=True)
        info['status']='EVALUATED_ALIGNED_SHAPE';save(path,info)
    verify();rows=[];files=[];done=[]
    for final in finals:
        path=Path(final['final']['path']).parent/'GT_SHAPE.json'
        if not path.exists():continue
        info=read(path);assert info['prediction_freeze_sha256']==sha(T7/'PREDICTION_FREEZE.json');done.append((info['group'],info['configuration']));files.append(asset(path))
        rows.extend(metric_row(info,state)for state in ['P0','P1','P2'])
    table(T7/'evidence/GT_SHAPE.csv',rows);table(T7/'evidence/GT_FINAL.csv',[r for r in rows if r['state']in ['P0','P2']])
    save(T7/'evidence/GT_EVALUATION_RECEIPT007.json',dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),prediction_freeze_sha256=sha(T7/'PREDICTION_FREEZE.json'),
        manifest=asset(T7/'evidence/GT_MANIFEST.json'),files=files,scored_or_explicit_missing_configurations=len(done),expected_configurations=14,all_complete=len(done)==14,
        physical_group_denominator=8,prediction_files_reverified=len(freeze['files']),shape_scope='scale1 independent SE3 plus fixedP0, unchanged whole supplied GT denominator'))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--prepare-manifest',action='store_true');parser.add_argument('--extra-entries');parser.add_argument('--group');args=parser.parse_args()
    if args.prepare_manifest:prepare_manifest(args.extra_entries)
    else:evaluate(args.group)

if __name__=='__main__':main()
