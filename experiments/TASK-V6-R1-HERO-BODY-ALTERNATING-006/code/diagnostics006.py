"""Additive fixed-sample diagnostics; never changes/selects any prediction.

Default requires every expected completed main/control run. --group audits only
matching completed runs, explicitly recording that partial reporting scope.
No GT module or asset is loaded. Outputs live under evidence/diagnostics006.
"""
from bootstrap006 import *
from run006 import Domain006
from alignment006 import apply_field
from alignment003 import source_mesh
from freeze005 import table
import run005 as old
import argparse


def stats(values, prefix):
    x = np.asarray(values, float)
    x = x[np.isfinite(x)]
    return {prefix + '_N': len(x),
            prefix + '_mean_mm': float(x.mean()) if len(x) else None,
            prefix + '_p95_mm': float(np.percentile(x, 95)) if len(x) else None,
            prefix + '_max_mm': float(x.max()) if len(x) else None}


def depth_domain(dm, body):
    bs = scene(body['V'], body['F_solid'])
    cap = np.asarray(body['inferred_base_faces'], bool)
    rows = []
    for i, s in enumerate(dm.sources):
        z, fid = cast(bs, s['rays'])
        safe = np.clip(fid, 0, len(cap) - 1)
        hit = np.isfinite(z) & (fid < len(cap))
        caps = hit & cap[safe]
        behind = hit & (z >= s['cad_z005'] - .05)
        valid = hit & ~caps & ~behind
        rows.append(dict(z=z, valid=valid, cap=caps, behind=behind,
                         residual=np.abs(z + dm.b0[i] - s['D'])))
    return rows


def mesh_field_diagnostic(dm, i, parameters, field):
    s = dm.sources[i]
    mesh = source_mesh(s, dm.b0[i])
    before = mesh['V']; faces = mesh['F']; used = np.unique(faces)
    uv, z = project(before[used], s['K'], s['C'])
    dz = apply_field(uv, parameters)
    after = before.copy()
    after[used] = s['C'][:3, 3] + (before[used] - s['C'][:3, 3]) * (1 + dz / z)[:, None]
    z0, _ = cast(scene(before, faces), s['rays'])
    z1, _ = cast(scene(after, faces), s['rays'])
    common = np.isfinite(z0) & np.isfinite(z1)
    cross = lambda V: np.cross(V[faces[:, 1]] - V[faces[:, 0]], V[faces[:, 2]] - V[faces[:, 0]])
    n0, n1 = cross(before), cross(after)
    cz = cast(dm.cadscenes[s['meta']['case']], rays(uv, s['K'], s['C']))[0]
    return dict(full_trusted_vertex_N=len(used), full_trusted_face_N=len(faces),
                moved_vertex_N=int((np.abs(dz) > 1e-10).sum()),
                new_vertex_Ring_front_crossing_N=int(((z < cz - .05) & (z + dz >= cz - .05)).sum()),
                nonpositive_vertex_N=int((z + dz <= 0).sum()),
                normal_flip_N=int(((n0 * n1).sum(1) <= 0).sum()),
                degenerate_face_N=int((np.linalg.norm(n1, axis=1) < 2e-10).sum()),
                raw_sample_mesh_hit_N=int(np.isfinite(z0).sum()),
                mapped_sample_mesh_hit_N=int(np.isfinite(z1).sum()),
                common_sample_mesh_hit_N=int(common.sum()),
                **stats(np.abs(z0[common] + dm.b0[i] - s['D'][common]), 'raw_sample_mesh_discrepancy'),
                **stats(np.abs(z1[common] + dm.b0[i] - s['D'][common] - field[common]), 'aligned_sample_mesh_discrepancy'),
                **stats(np.abs(z1[common] - z0[common] - field[common]), 'field_vs_actual_mesh_shift'),
                scope='All trusted vertices/triangles; Ring check is vertices, not continuous triangle certification')


def audit(out, full_mesh=False):
    receipt = read(out / 'COMPLETE.json')
    for entry in receipt['files']:
        asset(entry['path'], entry['sha256'])
    result = read(out / 'RESULT.json')
    data = load(result['input']); dm = Domain006(data)
    states = {state: dict(np.load(out / (state + '.npz'))) for state in ['P0', 'P1', 'P2']}
    if (out/'REFINE.json').exists() and read(out/'REFINE.json').get('accepted'):
        states['REFINED']=dict(np.load(out/'REFINE_ACCEPTED.npz'))
    domains = {state: depth_domain(dm, body) for state, body in states.items()}
    fields = dict(np.load(out / 'A1_FIELDS.npz')); parameters = read(out / 'A1_PARAMETERS.json')
    tag = dict(group=result['group'], configuration=out.name, prediction_code_key=receipt['key'],
               status=result['status'], control=result['control'])
    depth_rows=[]; source_rows=[]; frame_rows=[]; ring_rows=[]; summary_rows=[]
    raw_evals = read(out / 'RAW_EVALUATION.json')
    if 'REFINED'in states:raw_evals['REFINED']=read(out/'REFINE_EVALUATION.json')['raw']
    for i, s in enumerate(dm.sources):
        field = fields['delta_' + str(i)]
        reconstructed = apply_field(s['uv'], parameters[i])
        assert field.shape == s['D'].shape and np.allclose(field, reconstructed, rtol=0, atol=1e-8), 'FIELD_PARAMETER_MISMATCH'
        if not dm.source_fit[i]: assert np.array_equal(field, np.zeros_like(field)), 'HOLDOUT_SOURCE_MOVED'
        identity = dict(source_id=s['meta']['source_id'], case=s['meta']['case'], role='FIT' if dm.source_fit[i] else 'HOLDOUT')
        diagnostic = dict(**tag, **identity, fixed_N=len(field), shifted_sample_N=int((abs(field)>1e-10).sum()),
                          field_max_mm=float(abs(field).max()), parameter_field_max_error_mm=float(abs(field-reconstructed).max()),
                          raw_D_sha256=hashlib.sha256(np.asarray(s['D']).tobytes()).hexdigest(),
                          ray_sha256=hashlib.sha256(np.asarray(s['rays']).tobytes()).hexdigest())
        if full_mesh and np.any(abs(field)>1e-10): diagnostic.update(mesh_field_diagnostic(dm,i,parameters[i],field))
        source_rows.append(diagnostic)
        baseline=domains['P0'][i]
        for state in states:
            a=domains[state][i]; both=baseline['valid'] & a['valid']
            depth_rows.append(dict(**tag, **identity, state=state, fixed_N=len(field), valid_N=int(a['valid'].sum()),
                missing_N=int((~a['valid']).sum()), cap_N=int(a['cap'].sum()), behind_CAD_N=int(a['behind'].sum()),
                common_valid_N=int(both.sum()), baseline_only_valid_N=int((baseline['valid'] & ~a['valid']).sum()),
                state_only_valid_N=int((~baseline['valid'] & a['valid']).sum()), missing_both_N=int((~baseline['valid'] & ~a['valid']).sum()),
                **stats(baseline['residual'][both], 'common_P0_raw_residual'),
                **stats(a['residual'][both], 'common_state_raw_residual'),
                **stats(a['residual'][a['valid']], 'conditional_state_raw_residual')))
    for state, body in states.items():
        for f in raw_evals[state]['frames']:
            frame_rows.append(dict(**tag,state=state,case=f['case'],frame=f['frame'],role=f['role'],
                fixed_N=f['fixed_N'],foreground_fixed_N=f['foreground_fixed_N'],missing_N=f['missing_N'],IoU=f['IoU']))
        images=old.image_ring(body['V'],body['F_solid'],dm.frames,data['video_cads'])
        for case in data['video_cads']:
            for role in ['FIT','HOLDOUT']:
                rows=[r for r in images if r['case']==case and r['role']==role]
                counts={k:sum(r[k]for r in rows)for k in ['ring_pixels_N','evaluable_N','front_conflict_N']}
                ring_rows.append(dict(**tag,state=state,case=case,role=role,frame_N=len(rows),**counts,
                    conflict_fraction=counts['front_conflict_N']/counts['evaluable_N'] if counts['evaluable_N'] else None))
        for role in ['FIT','HOLDOUT']:
            rows=[r for r in depth_rows if r['state']==state and r['role']==role]
            keys=['fixed_N','valid_N','missing_N','cap_N','behind_CAD_N','common_valid_N','baseline_only_valid_N','state_only_valid_N','missing_both_N']
            ids=[i for i in range(len(dm.sources))if ('FIT'if dm.source_fit[i]else'HOLDOUT')==role]
            common0=[];common1=[];conditional=[]
            for i in ids:
                a0=domains['P0'][i];a1=domains[state][i];both=a0['valid']&a1['valid']
                common0.extend(a0['residual'][both]);common1.extend(a1['residual'][both]);conditional.extend(a1['residual'][a1['valid']])
            summary_rows.append(dict(**tag,state=state,role=role,source_N=len(rows),**{k:sum(r[k]for r in rows)for k in keys},
                **stats(common0,'common_P0_raw_residual'),**stats(common1,'common_state_raw_residual'),
                **stats(conditional,'conditional_state_raw_residual'),
                raw_FIT_complete_objective=raw_evals[state]['summary']['objective'],
                independence='Source/sample counts are correlated; independent unit is physical group'))
    return dict(sources=source_rows,depth=depth_rows,frames=frame_rows,ring=ring_rows,summary=summary_rows)


def main():
    p=argparse.ArgumentParser();p.add_argument('--group');p.add_argument('--full-source-mesh',action='store_true');args=p.parse_args()
    expected=[T6/'runs/results'/i['group']/i['configuration']for i,_ in old.choices(read(T6/'evidence/SCREEN.json'))]
    expected += [T6/'runs/results'/g/'JOINT_NO_A1_CONTROL'for g in ['GP_IIa_4.5mm_closed_R10_single_refY','GP_Ip_10.3mm_closed_R5_single_refY']]
    if args.group: expected=[out for out in expected if args.group in out.parent.name and (out/'COMPLETE.json').exists()]
    assert expected,'NO_MATCHING_COMPLETED_RUNS'
    for out in expected: assert (out/'COMPLETE.json').exists(),'MISSING_EXPECTED_RUN:'+str(out)
    rows={k:[]for k in ['sources','depth','frames','ring','summary']}
    for out in expected:
        print('DIAGNOSTIC',out.parent.name,out.name,flush=True)
        result=audit(out,args.full_source_mesh)
        for k in rows:rows[k].extend(result[k])
    folder=T6/'evidence/diagnostics006'/('ALL'if not args.group else args.group)
    for k,v in rows.items():table(folder/(k+'.csv'),v)
    save(folder/'DIAGNOSTICS.json',dict(scope='ALL_EXPECTED'if not args.group else'PARTIAL_GROUP',
        physical_entities=len({out.parent.name for out in expected}),configuration_N=len(expected),
        full_source_mesh=args.full_source_mesh,GT_read=False,predictions_changed=False,
        diagnostic_code=asset(Path(__file__)),**rows))
    print('DIAGNOSTICS_SAVED',folder,flush=True)


if __name__=='__main__':main()
