"""Bind postfreeze new-group GT status to DXY rows and original author files."""
import csv
import hashlib
import json
import shutil
from pathlib import Path


TASK = Path(__file__).resolve().parent.parent
FREEZE = TASK / 'PREDICTION_FREEZE.json'
DXY = Path('/home/liu/new-polyp-dxy/validation/frozen39/GT_mapping.csv')
HISTORICAL = Path('/home/liu/polyp_research/result/complete_morphometry_volume_network/training_data/evaluation_manifest.csv')
PRIOR = Path('/home/liu/polyp_research/experiments/dxy_remeasurement_20260917/01_inputs/blender_gt_mapping.csv')
EXPECTED = {
    'GP_Ip_20.0mm_closed_R10_single_refY': '01p-20-',
    'GP_Ip_8.8mm_closed_R10_single_refY': '01p-8.8-（8.8、8.78、10.2）',
    'GP_Ip_5.6mm_closed_R10_single_refY': '01p-5.6-（5.72、5.63、7.41）',
}


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def rows(path):
    with path.open(newline='', encoding='utf-8') as stream:
        return list(csv.DictReader(stream))


def evidence(path, key, value):
    matches = [row for row in rows(path) if row[key] == value]
    return dict(path=str(path), sha256=sha(path), bytes=path.stat().st_size, matching_rows=matches)


freeze_hash = sha(FREEZE)
export_path = TASK / 'evidence/BLENDER_EXPORTS012.json'
exports = {item['group']: item for item in json.loads(export_path.read_text(encoding='utf-8'))}
assert set(exports) == set(EXPECTED)
assert all(item['prediction_freeze_sha256'] == freeze_hash for item in exports.values())
entries = []
for group, model in EXPECTED.items():
    dxy = evidence(DXY, 'group', group)
    prior = evidence(PRIOR, 'group_key', group)
    historical_group = ('GP_Ip_8.8mm_closed_R5_single_refY' if 'Ip_8.8mm' in group else group)
    historical = evidence(HISTORICAL, 'group', historical_group)
    assert len(dxy['matching_rows']) == len(prior['matching_rows']) == 1
    assert len(historical['matching_rows']) == 1
    assert historical['matching_rows'][0]['blender_model_name'] == model
    export = exports[group]
    source = Path(export['source_path'])
    assert source.parent.name == model and source.name == '息肉.blend'
    if historical_group != group:
        counterpart = evidence(DXY, 'group', historical_group)
        assert len(counterpart['matching_rows']) == 1
        assert counterpart['matching_rows'][0]['GT_mm'] == dxy['matching_rows'][0]['GT_mm']
        identity_scope = ('R10 DXY row is a same-name R5 nominal alias; historical R5 maps to this original model, '
                          'author mesh transverse extent matches shared DXY; cross-Ring same-specimen rule applies')
    else:
        counterpart = None
        identity_scope = 'Exact DXY group plus historical original model name and content-addressed author Blender'
    item = dict(group=group, physical_identity=group.split('_closed_')[0],
                DXY_evidence=[dxy, prior, historical] + ([counterpart] if counterpart else []),
                historical_blender_model_name=model,
                author_original_blend=str(source),
                volume_comparable=False, cap_semantics_verified=False,
                deployment_pose_known=False,
                prediction_selection_used_GT=False)
    if export['status'] == 'EXPORTED':
        assert source.exists() and sha(source) == export['source_sha256']
        mesh = Path(export['mesh_path'])
        assert sha(mesh) == export['mesh_sha256']
        transverse_mm = max(export['bbox_extent_mm'][:2])
        assert abs(transverse_mm - float(dxy['matching_rows'][0]['GT_mm'])) < 0.03
        backup = TASK / 'evidence/gt_original012/source_blends' / export['source_sha256'] / source.name
        backup.parent.mkdir(parents=True, exist_ok=True)
        if not backup.exists():
            shutil.copy2(source, backup)
        assert sha(backup) == export['source_sha256']
        item.update(status='VERIFIED_ORIGINAL_BLENDER_SHAPE', mesh_path=str(mesh),
                    sha256=export['mesh_sha256'], unit_factor_to_mm=1.0,
                    original_blend=dict(path=str(source), sha256=export['source_sha256'], bytes=source.stat().st_size),
                    original_backup=dict(path=str(backup), sha256=sha(backup), bytes=backup.stat().st_size),
                    unit_evidence=dict(export_metadata_path=str(export_path), export_metadata_sha256=sha(export_path),
                                       scene_unit_system=export['scene_unit_system'],
                                       scene_scale_length=export['scene_scale_length'],
                                       native_unit_factor_to_mm=export['native_unit_factor_to_mm'],
                                       rule='Evaluated object matrix_world, native METRIC scale_length*1000; no nominal resizing'),
                    object_selection=dict(name=export['selected_object'], inventory=export['inventory'],
                                          basis=export['object_selection_basis']),
                    DXY_transverse_extent_check=dict(author_bbox_xy_mm=export['bbox_extent_mm'][:2],
                                                     mapped_DXY_mm=float(dxy['matching_rows'][0]['GT_mm']),
                                                     maximum_extent_difference_mm=abs(transverse_mm-float(dxy['matching_rows'][0]['GT_mm']))),
                    identity_scope=identity_scope)
    else:
        item.update(status='NO_VERIFIED_3D_GT',
                    missing_assets=['ORIGINAL_AUTHOR_OBJECT_OR_UNITS_NOT_VERIFIED'],
                    identity_scope='Author original exists but object/units gate did not pass')
    entries.append(item)
manifest = dict(schema='012_postfreeze_new_group_GT_audit', prediction_freeze_sha256=freeze_hash,
                configurations_N=5, physical_groups_N=3, entries=entries,
                source_files_read_only=True, GT_used_for_prediction=False)
target = TASK / 'evidence/NEW_GT_MANIFEST012.json'
target.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
assert sha(FREEZE) == freeze_hash
print('012_NEW_GT_MANIFEST', sha(target), [(entry['group'], entry['status']) for entry in entries], flush=True)
