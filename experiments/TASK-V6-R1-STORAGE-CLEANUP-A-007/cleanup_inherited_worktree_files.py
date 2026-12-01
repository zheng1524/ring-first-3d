#!/usr/bin/env python3
"""Remove large tracked inheritance copies from superseded full worktrees."""
import argparse
import csv
import fcntl
import gzip
import hashlib
import json
import os
import stat
import subprocess
from datetime import datetime, timezone
from pathlib import Path

BASE = Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace')
ROOT = Path('/home/liu/ring_first_3d_workspace')
TASK = Path(__file__).resolve().parent
ORDER = ['TASK-V6-R1-BASE-FIRST-003', 'TASK-V6-R1-ALTERNATING-005',
         'TASK-V6-R1-ALTERNATING-006', 'TASK-V6-R1-GROWTH-007',
         'TASK-V6-R1-ADAPTIVE-008', 'TASK-V6-R1-CONSENSUS-010',
         'TASK-V6-R1-FAST-011']
OWN = {
    ORDER[1]: ['TASK-V6-R1-HERO-BODY-ALTERNATING-PILOT-005'],
    ORDER[2]: ['TASK-V6-R1-HERO-BODY-ALTERNATING-006'],
    ORDER[3]: ['TASK-V6-R1-CONTOUR-SPARSE-HERO-GROWTH-007'],
    ORDER[4]: ['TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008',
               'TASK-V6-R1-RESTORE-EVIDENCE-DRIVEN-GROWTH-009'],
    ORDER[5]: ['TASK-V6-R1-MULTIVIEW-CONSENSUS-GROWTH-010'],
    ORDER[6]: ['TASK-V6-R1-FAST-BROAD-ROOT-GROWTH-011',
               'TASK-V6-R1-MULTIVIEW-ELLIPTICAL-GROWTH-012'],
}
THRESHOLD = 262144
CURRENT = [BASE / 'TASK-V6-R1-HISTORICAL-013/experiments/TASK-V6-R1-HISTORICAL-STALK-GROWTH-013',
           BASE / 'TASK-V6-R1-LOCAL-014/experiments/TASK-V6-R1-LOCAL-BODY-AND-STALK-014']


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def tracked(root):
    output = subprocess.check_output(['git', '-C', str(root), 'ls-files', '-z', '--', 'experiments'])
    return {x.decode() for x in output.split(b'\0') if x}


def inventory():
    first = {}
    rows = []
    for w in ORDER:
        root = BASE / w
        if subprocess.check_output(['git', '-C', str(root), 'status', '--porcelain=v1', '-uno']):
            raise RuntimeError('WORKTREE_ALREADY_MODIFIED: ' + w)
        for rel in sorted(tracked(root)):
            path = root / rel
            if not path.is_file() or path.is_symlink():
                continue
            st = path.stat()
            source = first.get(rel)
            if source is None:
                first[rel] = (path, st.st_size)
                continue
            if st.st_size < THRESHOLD or source[1] != st.st_size:
                continue
            if any(rel.startswith('experiments/' + task + '/') for task in OWN.get(w, [])):
                continue
            if st.st_nlink != 1:
                continue
            rows.append({'path': str(path), 'retained_at': str(source[0]),
                         'worktree': w, 'relative_path': rel, 'size_bytes': st.st_size,
                         'allocated_bytes': st.st_blocks * 512})
    return rows


def references(rows):
    patterns = TASK / 'TARGET_PATHS.txt'
    patterns.write_text(''.join(r['path'] + '\n' for r in rows))
    cmd = ['rg', '-o', '-F', '-f', str(patterns), '--no-filename', '--glob', '*.py',
           '--glob', '*.json', '--glob', '*.csv', '--glob', '*.md', '--glob', '*.sh',
           '--glob', '*.html', '--glob', '*.log'] + [str(p) for p in CURRENT]
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode not in (0, 1):
        raise RuntimeError('REFERENCE_SCAN_ERROR: ' + p.stderr.decode()[:500])
    return set(p.stdout.decode().splitlines())


def verify(row):
    path = Path(row['path'])
    keep = Path(row['retained_at'])
    assert path.resolve(strict=True) == path and keep.resolve(strict=True) == keep
    assert path != keep and path.parent != keep.parent
    assert path.relative_to(BASE / row['worktree']) == Path(row['relative_path'])
    st = path.lstat()
    assert stat.S_ISREG(st.st_mode) and st.st_nlink == 1
    assert st.st_size == row['size_bytes'] and st.st_blocks * 512 == row['allocated_bytes']
    assert keep.stat().st_size == st.st_size
    digest = sha(path)
    assert sha(keep) == digest
    row['sha256'] = digest
    return st


def space():
    v = os.statvfs(ROOT)
    return v.f_bavail * v.f_frsize


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--execute', action='store_true')
    args = parser.parse_args()
    with open(ROOT / 'runs/v6_r1_split_handoff_001/maintenance.lock', 'a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        rows = inventory()
        hits = references(rows)
        rows = [r for r in rows if r['path'] not in hits]
        assert len(rows) >= 1000, 'CANDIDATE_SET_TOO_SMALL'
        for r in rows:
            verify(r)
        before = space()
        with gzip.open(TASK / 'RELEASE_ITEMS.csv.gz', 'wt', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        release = {'batch_id': 'A008_inherited_full_worktree_copies_20261201',
                   'status': 'PREFLIGHT_VALIDATED', 'targets': len(rows),
                   'allocated_target_bytes': sum(r['allocated_bytes'] for r in rows),
                   'excluded_current_reference_hits': len(hits),
                   'minimum_size_bytes': THRESHOLD,
                   'retained_authorities': sorted({Path(r['retained_at']).relative_to(BASE).parts[0] for r in rows}),
                   'items_sha256': sha(TASK / 'RELEASE_ITEMS.csv.gz'),
                   'space_before_available_bytes': before}
        (TASK / 'RELEASE.json').write_text(json.dumps(release, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps({k: v for k, v in release.items() if k != 'retained_authorities'}, ensure_ascii=False), flush=True)
        if not args.execute:
            return
        progress = TASK / 'DELETION_PROGRESS.ndjson'
        assert not progress.exists(), 'PROGRESS_EXISTS'
        with open(progress, 'w') as out:
            for i, r in enumerate(rows):
                st = verify(r)
                Path(r['path']).unlink()
                out.write(json.dumps({'path': r['path'], 'retained_at': r['retained_at'],
                                      'sha256': r['sha256'], 'allocated_bytes': st.st_blocks * 512,
                                      'size_bytes': st.st_size, 'status': 'DELETED',
                                      'deleted_at': datetime.now(timezone.utc).isoformat()}, ensure_ascii=False) + '\n')
                if i % 100 == 0:
                    out.flush()
                    os.fsync(out.fileno())
            out.flush()
            os.fsync(out.fileno())
        assert all(not Path(r['path']).exists() for r in rows)
        assert all(Path(r['retained_at']).is_file() for r in rows)
        after = space()
        receipt = {'batch_id': release['batch_id'], 'status': 'COMPLETE', 'deleted_files': len(rows),
                   'allocated_deleted_estimate_bytes': release['allocated_target_bytes'],
                   'space_before_available_bytes': before, 'space_after_available_bytes': after,
                   'df_available_delta_bytes': after - before, 'progress_sha256': sha(progress),
                   'completed_at': datetime.now(timezone.utc).isoformat()}
        (TASK / 'RECEIPT.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps(receipt, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
