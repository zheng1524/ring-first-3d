"""Package existing frozen results; never mutate predictions or frozen receipts."""
from pathlib import Path
import collections
import hashlib
import json
import subprocess

T = Path(__file__).resolve().parents[1]
W = T.parents[1]

def read(p):
    return json.loads(p.read_text())

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def save(p, obj):
    p.write_text(json.dumps(obj, ensure_ascii=False, separators=(',', ':')) + '\n')

def reduced(obj):
    if isinstance(obj, dict):
        return {k: (dict(omitted_local_only=True, count=len(v)) if k == 'pixels' and isinstance(v, list) else reduced(v)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [reduced(x) for x in obj]
    return obj

def main():
    paths = set()
    for pattern in ('*.md', '*.json', 'reproduce.sh', 'code/*.py', 'qa/*.py', 'evidence/*.json', 'evidence/*.csv', 'figures/*.png', 'postfreeze/*/*.json'):
        paths.update(T.glob(pattern))
    hero_receipts = []
    archives = []
    for d in sorted(T.glob('runs/*/*')):
        if not (d / 'RESULT.json').exists():
            continue
        first = read(d / 'FIRST.json')
        compact = reduced(first)
        compact['full_local_source'] = dict(path=str(d / 'FIRST.json'), sha256=sha(d / 'FIRST.json'))
        save(d / 'FIRST_SUMMARY.json', compact)
        proposals = read(d / 'PROPOSALS.json')
        proposals['full_local_source'] = dict(path=str(d / 'PROPOSALS.json'), sha256=sha(d / 'PROPOSALS.json'))
        proposals['proposal_view_details'] = 'Full cheap ray proposals remain local with source hash. These are per-root counts/ranges, not individual mesh outcomes. Actual budgeted targets and outcomes are in FIRST_SUMMARY and CANDIDATES.csv.'
        grouped = collections.defaultdict(list)
        for row in proposals.pop('proposals'):
            grouped[row['root_id']].append(row)
        summaries = []
        for root_id, rows in grouped.items():
            views = collections.defaultdict(collections.Counter)
            for row in rows:
                for view in row.get('views', []):
                    views[view['id']].update({k: v for k, v in view.items() if k != 'id'})
            summaries.append(dict(root_id=root_id, proposal_N=len(rows), positive_proxy_N=sum(r.get('proxy_score', 0) > 0 for r in rows), length_mm_range=[min(r['length_mm'] for r in rows), max(r['length_mm'] for r in rows)], normal_dot_range=[min(r['normal_dot'] for r in rows), max(r['normal_dot'] for r in rows)], support_view_counts=dict(collections.Counter(r['support_view'] for r in rows)), summed_proxy_view_samples=dict(views)))
        proposals['per_root_proxy_summary'] = summaries
        save(d / 'PROPOSALS_SUMMARY.json', proposals)
        result = read(d / 'RESULT.json')
        selected = result['selected']
        selected_id = selected.get('id') if isinstance(selected, dict) else selected
        keep = {selected_id}
        if 'Ip_10.3mm' in str(d):
            keep.add('EXPANDED_10')
        hero_receipts.append(dict(index=first['index'], group=first['group'], configuration=first['configuration'], P1=first['HERO']['P1'], candidates=[dict(id=c['id'], HERO=c.get('HERO'), direction_overlap=c.get('direction_overlap')) for c in first['candidates'] if c['id'] in keep]))
        for name in ('SOURCE.json', 'FRAMES.json', 'POSE.json', 'RESULT.json', 'P2.npz', 'NATIVE_WINDOWS.csv', 'IP103_FIXED_WINDOWS.csv', 'OLD_WINDOW_REPRODUCTION.json', 'FIRST_SUMMARY.json', 'PROPOSALS_SUMMARY.json'):
            p = d / name
            if p.exists():
                paths.add(p)
        # All effective real expanded geometries and their construction receipts.
        for name in ('CANDIDATE.npz', 'SWEEP.npz', 'MAPPING.json', 'EMBEDDING.json', 'RECEIPT.json', 'SCORE.json'):
            paths.update(d.glob('expanded/*/' + name))
        # Native checks are already preserved verbatim in each RESULT shortlist.
        for p in d.glob('history/**/*'):
            if p.is_file():
                archives.append(dict(path=str(p.relative_to(T)), bytes=p.stat().st_size, sha256=sha(p)))
                if p.name in ('RECEIPT.json', 'EMBEDDING.json'):
                    paths.add(p)
    save(T / 'evidence/HERO_SELECTED_RECEIPTS.json', hero_receipts)
    save(T / 'evidence/ENGINEERING_ARCHIVE_MANIFEST.json', dict(local_only_full_archives=archives, note='Original failed and superseded execution receipts remain local, immutable and hash-addressed. Selected small construction receipts are delivered.'))
    paths.update([T / 'evidence/HERO_SELECTED_RECEIPTS.json', T / 'evidence/ENGINEERING_ARCHIVE_MANIFEST.json'])
    paths.add(W / 'docs/registry/routes.yaml')
    manifest = T / 'evidence/DELIVERY_MANIFEST.json'
    paths.discard(manifest)
    paths = sorted(p for p in paths if p.is_file())
    entries = [dict(path=str(p.relative_to(W)), bytes=p.stat().st_size, sha256=sha(p)) for p in paths]
    save(manifest, dict(status='CURATED_LOCAL_DELIVERY', files=entries, file_N=len(entries), bytes=sum(e['bytes'] for e in entries), note='Manifest excludes itself. Full frozen FIRST/PROPOSALS, per-native duplicates, Boolean intermediates, and full engineering archives remain locally available with freeze hashes. Summaries omit dense HERO pixel lists and per-ray view arrays; selected/P1 HERO pixels and all effective expanded meshes are included. Upstream read-only assets/runtime are referenced by hashes, not copied.'))
    paths.append(manifest)
    subprocess.run(['git', 'add', '-f', '--'] + [str(p.relative_to(W)) for p in paths], cwd=W, check=True)
    for p in paths:
        staged = subprocess.check_output(['git', 'show', ':' + str(p.relative_to(W))], cwd=W)
        assert hashlib.sha256(staged).hexdigest() == sha(p), p
    print(json.dumps(dict(staged_files_N=len(paths), bytes=sum(p.stat().st_size for p in paths), max_file_bytes=max(p.stat().st_size for p in paths))))

if __name__ == '__main__':
    main()
