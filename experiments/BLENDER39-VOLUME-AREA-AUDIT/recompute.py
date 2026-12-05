"""Reproduce all 39 rows and matched error summaries from the bundled small inputs.

No original videos, Blender projects, GT alignment, training networks or new HERO runs.
Primary common cohort requires finite D, HERO H, Blender H/V/S. Area-only sensitivity
uses every valid D/H/S row and re-fits all design folds on that larger cohort.
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from audit_math import fit_fold, fit_intercept, summarize
from collect_inputs import write_csv

ROOT=Path(__file__).resolve().parent
NAN=float('nan')
METHODS=['D_only','HERO','GT_height']

def number(x):
    try:return float(x)
    except (ValueError,TypeError):return NAN

def table(name):
    return list(csv.DictReader((ROOT/'inputs'/name).open(encoding='utf-8')))

def add_errors(row,metric,method,pred,gt):
    name=metric+'_'+method
    row[name]=pred
    row[name+'_error']=pred-gt
    row[name+'_abs_error']=abs(pred-gt)
    row[name+'_error_pct']=100*(pred-gt)/gt
    row[name+'_APE_pct']=100*abs(pred-gt)/gt

def area_predictions(rows,train):
    folds=[]
    for design in sorted({r['design_id'] for r in rows}):
        a,b,ids=fit_fold(train,design);a0=fit_intercept(train,design)
        train_rows=[r for r in train if r['design_id']!=design]
        folds.append(dict(test_design=design,fold_role='HELD_OUT_EVALUATION' if any(r['design_id']==design for r in train) else 'EXCLUDED_DESIGN_DISPLAY_ONLY',n_train_designs=len(ids),n_train_groups=len(train_rows),
                          training_designs=';'.join(ids),training_groups=';'.join(r['group'] for r in train_rows),
                          a_D_only=a0,a_HERO=a,b_HERO=b,GT_height_coefficients='identical_to_HERO'))
        for r in rows:
            if r['design_id']!=design:continue
            d=r['D_mm'];h=r['H_HERO_mm'];gt_h=r['H_GT_mm']
            r['area_a_D_only']=a0;r['area_a_HERO']=a;r['area_b_HERO']=b
            for name,value in zip(METHODS,[d*d*math.exp(a0),d*d*math.exp(a+b*math.log(h/d)) if np.isfinite(h) else NAN,d*d*math.exp(a+b*math.log(gt_h/d))]):
                add_errors(r,'S',name,value,r['S_GT_mm2'])
    return folds

def summaries(rows,cohort,metrics):
    output=[]
    for metric in metrics:
        for method in METHODS:
            stats=summarize([r[f'{metric}_{method}_abs_error'] for r in rows],[r[f'{metric}_{method}_APE_pct'] for r in rows],[r['design_id'] for r in rows])
            for weighting in ['design','group']:
                output.append(dict(cohort=cohort,metric=metric,unit='mm3' if metric=='V' else 'mm2',method=method,weighting=weighting,
                    n_groups=stats['n_groups'],n_designs=stats['n_designs'],MAE=stats[weighting+'_MAE'],MedAPE_pct=stats[weighting+'_MedAPE_pct']))
    return output

def run(output):
    output.mkdir(parents=True,exist_ok=True)
    manifest=json.loads((ROOT/'inputs/source_manifest.json').read_text())
    for source in manifest:
        if source['key']=='old_gt':continue
        path=ROOT/'inputs'/(source['key']+Path(source['path']).suffix)
        assert hashlib.sha256(path.read_bytes()).hexdigest()==source['sha256']
    source_map={r['key']:r for r in manifest}
    bindings=table('design_bindings.csv');raw=table('raw_groups.csv')
    assert len(bindings)==39 and {r['group'] for r in bindings}=={r['group'] for r in raw}
    dxy={r['group_id']:(i+2,r) for i,r in enumerate(table('dxy.csv'))}
    hero={r['group']:(i+2,r) for i,r in enumerate(table('hero.csv'))}
    configurations=table('hero_configurations.csv')
    meshes={(r['root_id'],r['relative_path']):r for r in json.loads((ROOT/'inputs/blender_measurements.json').read_text())}
    old={r['group']:r for r in json.loads((ROOT/'inputs/old_gt_crosscheck.json').read_text())}
    rows=[]
    for binding in bindings:
        r=dict(binding);group=r['group'];dline,d=dxy[group];hline,h=hero[group]
        m=meshes[r['root_id'],r['blend_relative_path']]
        assert m['sha256']==r['blend_sha256'] and len(m['mesh_objects'])==1
        mesh=m['mesh_objects'][0]
        valid_configs=[(i+2,c) for i,c in enumerate(configurations) if c['group']==group and np.isfinite(number(c['height_mm']))]
        height=number(h['height_mm'])
        if np.isfinite(height):
            assert height>0 and height==max(number(c['height_mm']) for _,c in valid_configs)
            assert any(c['configuration']==h['configuration'] and number(c['height_mm'])==height for _,c in valid_configs)
        else:assert not valid_configs
        r.update(D_mm=float(d['DXY_MID_mm']),dxy_source_row=dline,dxy_source_path=source_map['dxy']['path'],dxy_commit=source_map['dxy']['actual_commit'],dxy_source_sha256=source_map['dxy']['sha256'],
                 hero_source_row=hline,hero_source_path=source_map['hero']['path'],hero_commit=source_map['hero']['actual_commit'],hero_source_sha256=source_map['hero']['sha256'],
                 hero_configuration=h['configuration'],hero_status=h['status'],hero_height_method=h['height_method'],
                 hero_valid_configuration_rows=';'.join(str(i) for i,c in valid_configs),H_HERO_mm=height,
                 H_GT_mm=mesh['H_GT_mm'],V_GT_mm3=mesh['V_GT_mm3'],S_GT_mm2=mesh['S_GT_mm2'],
                 GT_pose='UNKNOWN_EVALUATION_ONLY',GT_area_includes_author_base=True,
                 volume_status=mesh['volume_status'],raw_signed_tetra_volume_mm3=mesh['signed_volume_mm3'],
                 boundary_edges=mesh['boundary_edges'],nonmanifold_edges=mesh['nonmanifold_edges'],inconsistent_edges=mesh['inconsistent_edges'],
                 degenerate_faces=mesh['degenerate_faces'],factor_to_mm=m['factor_to_mm'],mesh_sha256=mesh['mesh_sha256'],
                 X_extent_mm=mesh['dimensions_mm'][0],Y_extent_mm=mesh['dimensions_mm'][1],
                 old_height_crosscheck_mm=number(old[group]['old_height_mm']),old_height_delta_mm=mesh['H_GT_mm']-number(old[group]['old_height_mm']))
        r['primary_common_pair']=all(np.isfinite(r[k]) and r[k]>0 for k in ['D_mm','H_HERO_mm','H_GT_mm','V_GT_mm3','S_GT_mm2'])
        r['missing_reason']=';'.join(filter(None,[h['status'] if not np.isfinite(height) else '',mesh['volume_status'] if not np.isfinite(mesh['V_GT_mm3']) else '']))
        d=r['D_mm']
        for method,pred in zip(METHODS,[math.pi*d**3/12,math.pi*d*d*height/6,math.pi*d*d*r['H_GT_mm']/6]):
            add_errors(r,'V',method,pred,r['V_GT_mm3'])
        rows.append(r)
    paired=[r for r in rows if r['primary_common_pair']]
    train=[dict(group=r['group'],design_id=r['design_id'],D=r['D_mm'],H=r['H_HERO_mm'],S=r['S_GT_mm2']) for r in paired]
    folds=area_predictions(rows,train)
    write_csv(output/'GROUP_RESULTS.csv',rows)
    write_csv(output/'AREA_FOLDS.csv',folds)
    summary=summaries(paired,'PRIMARY_COMMON_VALID_VOLUME_AND_AREA',['V','S'])
    area_rows=[dict(r) for r in rows if np.isfinite(r['H_HERO_mm']) and np.isfinite(r['S_GT_mm2'])]
    area_train=[dict(group=r['group'],design_id=r['design_id'],D=r['D_mm'],H=r['H_HERO_mm'],S=r['S_GT_mm2']) for r in area_rows]
    area_folds=area_predictions(area_rows,area_train)
    summary+=summaries(area_rows,'AREA_ALL_VALID_HERO_RETRAINED',['S'])
    write_csv(output/'AREA_ALL_HERO_RESULTS.csv',[{k:r[k] for k in ['group','design_id','D_mm','H_HERO_mm','H_GT_mm','S_GT_mm2','area_a_D_only','area_a_HERO','area_b_HERO']+['S_'+m+s for m in METHODS for s in ['', '_error','_abs_error','_error_pct','_APE_pct']]} for r in area_rows])
    write_csv(output/'AREA_ALL_HERO_FOLDS.csv',area_folds)
    write_csv(output/'ERROR_SUMMARY.csv',summary)
    designs=[]
    for design in sorted({r['design_id'] for r in rows}):
        these=[r for r in rows if r['design_id']==design];first=these[0]
        designs.append({**{k:first[k] for k in ['design_id','root_id','blend_relative_path','blend_sha256','object_name','X_extent_mm','Y_extent_mm','H_GT_mm','V_GT_mm3','S_GT_mm2','volume_status','raw_signed_tetra_volume_mm3','boundary_edges','nonmanifold_edges','inconsistent_edges','degenerate_faces']},'n_acquisition_groups':len(these),'groups':';'.join(r['group'] for r in these)})
    write_csv(output/'DESIGN_GT.csv',designs)
    low=[r for r in paired if r['H_GT_mm']<=2]
    low_summary=[]
    for metric in ['V','S']:
        for method in METHODS:
            vals=[r[f'{metric}_{method}_error_pct'] for r in low]
            med=np.median([np.median([r[f'{metric}_{method}_error_pct'] for r in low if r['design_id']==d]) for d in sorted({r['design_id'] for r in low})])
            low_summary.append(dict(metric=metric,method=method,n_groups=len(low),n_designs=len({r['design_id'] for r in low}),n_overestimated=sum(x>0 for x in vals),design_median_signed_error_pct=float(med),group_median_signed_error_pct=float(np.median(vals))))
    write_csv(output/'LOW_HEIGHT_DIAGNOSTIC.csv',low_summary)
    coverage=dict(n_raw_groups=len(raw),n_designs=len(designs),n_with_HERO=int(sum(np.isfinite(r['H_HERO_mm']) for r in rows)),
                  n_valid_volume=int(sum(np.isfinite(r['V_GT_mm3']) for r in rows)),primary_common_groups=len(paired),primary_common_designs=len({r['design_id'] for r in paired}),
                  area_all_HERO_groups=len(area_rows),area_all_HERO_designs=len({r['design_id'] for r in area_rows}),
                  no_HERO=[r['group'] for r in rows if not np.isfinite(r['H_HERO_mm'])],excluded_primary=[dict(group=r['group'],reason=r['missing_reason']) for r in rows if not r['primary_common_pair']],
                  physical_specimen_identity='NOT_VERIFIED',GT_pose='UNKNOWN_EVALUATION_ONLY')
    (output/'COVERAGE.json').write_text(json.dumps(coverage,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(coverage,ensure_ascii=False))
    return rows,summary

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,default=ROOT/'results');args=ap.parse_args()
    run(args.output)
