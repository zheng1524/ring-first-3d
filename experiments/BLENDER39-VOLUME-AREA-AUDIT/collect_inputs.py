"""Read-only inventories and exact Git-object snapshots. Run before Blender extraction."""
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parent
RAW = Path('/home/liu/polyp_research/smart_endoscope_20260805/raw')
BLEND_ROOTS = {
    'original': '/home/liu/ultralytics-main/polyp_detection/息肉建模',
    'new': '/home/liu/polyp_research/新建息肉建模(1)',
}
SOURCES = [
    ('dxy', '/home/liu/new-polyp-dxy', '75d58ca5b643fb4d8e0eb887b45ad0f056b0bb95', 'mainline/tables/group_results.csv'),
    ('hero', '/home/liu/new-polyp-dxy-hero-scene', 'e42c759caa9296485d1b2e47406f1fcf02bade26', 'research/hero_scene/results/GROUP_HEIGHT_COMPARISON.csv'),
    ('hero_configurations', '/home/liu/new-polyp-dxy-hero-scene', 'e42c759caa9296485d1b2e47406f1fcf02bade26', 'research/hero_scene/results/CONFIGURATION_HEIGHT_COMPARISON.csv'),
    ('hero_policy', '/home/liu/new-polyp-dxy-hero-scene', 'e42c759caa9296485d1b2e47406f1fcf02bade26', 'research/hero_scene/provenance/HEIGHT_POLICY.json'),
    ('old_gt', '/home/liu/ring_first_3d_workspace', '82d7ca7e6642419a7c6bb81c15f1d0b68ac0bde4', 'experiments/TASK-024-REGISTERED-HERO-HEIGHT/GT_HEIGHTS.json'),
    ('identity_record', '/home/liu/new-polyp-dxy', '75d58ca5b643fb4d8e0eb887b45ad0f056b0bb95', 'docs/DATA_MODEL.md'),
]

def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()

def write_csv(path, rows):
    rows = list(rows)
    with Path(path).open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def main():
    dest = ROOT / 'inputs'
    dest.mkdir(exist_ok=True)
    manifest = []
    for key, repo, commit, path in SOURCES:
        data = subprocess.check_output(['git', '-C', repo, 'show', f'{commit}:{path}'])
        resolved = subprocess.check_output(['git', '-C', repo, 'rev-parse', f'{commit}^{{commit}}'], text=True).strip()
        blob = subprocess.check_output(['git', '-C', repo, 'rev-parse', f'{commit}:{path}'], text=True).strip()
        manifest.append(dict(key=key, repository=repo, requested_commit=commit, actual_commit=resolved, path=path, blob=blob, sha256=hashlib.sha256(data).hexdigest()))
        if key == 'old_gt':
            # Crosscheck only; no identity or prediction is populated from this file.
            old = json.loads(data)
            rows = []
            for group, entry in sorted(old.items()):
                mesh = entry.get('mesh', {})
                identity = entry.get('identity', {})
                rows.append(dict(group=group, old_status=entry.get('status'), old_height_mm=entry.get('height_mm'), old_blender_names=';'.join(identity.get('blender_names', [])), old_blend=mesh.get('original_blend', {}), candidates=identity.get('blend_candidates', [])))
            (dest / 'old_gt_crosscheck.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2)+'\n')
        else:
            (dest / (key + Path(path).suffix)).write_bytes(data)
    (dest/'source_manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    raw_rows = []
    groups = {}
    for p in sorted(RAW.iterdir()):
        m = re.fullmatch(r'(GP_.+_closed_R(?:5|10)_single_refY)_(\d+)\.(jpg|mp4)', p.name)
        if not m:
            continue
        group, sequence, kind = m.groups()
        raw_rows.append(dict(group=group, relative_path=p.name, sequence=sequence, kind=kind, bytes=p.stat().st_size, sha256=sha(p)))
        groups.setdefault(group, {'jpg': [], 'mp4': []})[kind].append(p.name)
    write_csv(dest/'raw_files.csv', raw_rows)
    write_csv(dest/'raw_groups.csv', [dict(group=g, n_videos=len(d['mp4']), n_stills=len(d['jpg']), videos=';'.join(d['mp4']), stills=';'.join(d['jpg'])) for g,d in sorted(groups.items())])
    blends = []
    for source, root in BLEND_ROOTS.items():
        for p in sorted(Path(root).rglob('*.blend')):
            # Record all candidates, including molds and tutorials, before selecting author polyp objects.
            blends.append(dict(root_id=source, relative_path=str(p.relative_to(root)), bytes=p.stat().st_size, sha256=sha(p), primary_candidate=p.name=='息肉.blend'))
    write_csv(dest/'blend_inventory.csv', blends)
    (dest/'local_roots.json').write_text(json.dumps(dict(raw_root=str(RAW), blend_roots=BLEND_ROOTS),ensure_ascii=False,indent=2)+'\n')
    task = Path('/home/liu/下载/本地Codex任务_39组Blender核对与体积面积复算.md')
    (dest/'TASK.md').write_bytes(task.read_bytes())
    (dest/'task_source.json').write_text(json.dumps(dict(path=str(task),sha256=sha(task),authorized_date='2026-12-06'),ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(raw_groups=len(groups), raw_files=len(raw_rows), blend_files=len(blends), primary_candidates=sum(r['primary_candidate'] for r in blends))))

if __name__ == '__main__':
    main()
