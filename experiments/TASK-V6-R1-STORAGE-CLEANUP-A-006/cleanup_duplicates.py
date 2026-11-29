#!/usr/bin/env python3
"""Release audited old-worktree duplicates without touching the R1 chain."""
import argparse
import csv
import fcntl
import gzip
import hashlib
import json
import os
import stat
import subprocess
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path('/home/liu/ring_first_3d_workspace')
AUDIT = ROOT / 'experiments/TASK-V6-R1-STORAGE-REAUDIT-002/DUPLICATE_STATUS.csv.gz'
HERE = Path(__file__).resolve().parent
WT_ROOT = Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace')
BASE003 = WT_ROOT / 'TASK-V6-R1-BASE-FIRST-003/experiments/TASK-V6-R1-BASE-FIRST-HERO-ALIGNMENT-003'
BASE002 = WT_ROOT / 'TASK-V6-R1-BODY-INIT-002/experiments/TASK-V6-R1-DXY-HERO-BODY-INIT-002'
M4 = WT_ROOT / 'TASK-V6-R1-M4-002/experiments/TASK-V6-R1-M4-REGISTRATION-MAINLINE-002'
KEEP_WORKTREE = 'TASK-V6-FULL-RUN-001'


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def protected_paths():
    with open(BASE002 / 'evidence/PRESERVE_DEPENDENCIES.csv', newline='') as f:
        paths = {r['path'] for r in csv.DictReader(f)}
    def walk(x):
        if isinstance(x, dict):
            if isinstance(x.get('path'), str):
                paths.add(x['path'])
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    with open(M4 / 'evidence/RETAIN_DEPENDENCIES.json') as f:
        walk(json.load(f))
    return paths


def candidate_rows():
    with gzip.open(AUDIT, 'rt', newline='') as f:
        rows = list(csv.DictReader(f))
    missing = defaultdict(list)
    for r in rows:
        if r['status'] == 'RETAINED_MISSING':
            missing[r['retained_at']].append(r)
        else:
            assert r['status'] == 'BOTH_MATCH'
    chosen = {}
    for original, group in missing.items():
        assert len(group) == 8, (original, len(group))
        assert len({r['audit_sha256'] for r in group}) == 1
        keep, = (r for r in group if r['worktree'] == KEEP_WORKTREE)
        chosen[original] = keep['path']
    for r in rows:
        r['keep_at'] = r['retained_at'] if r['status'] == 'BOTH_MATCH' else chosen[r['retained_at']]
    targets = [r for r in rows if r['path'] != r['keep_at']]
    assert len(targets) == 6470 and len(chosen) == 74
    return targets, chosen


def check_references(targets):
    pats = HERE / 'TARGET_PATHS.txt'
    pats.write_text(''.join(r['path'] + '\n' for r in targets))
    cmd = ['rg', '-q', '-F', '-f', str(pats), '--glob', '*.py', '--glob', '*.json',
           '--glob', '*.csv', '--glob', '*.md', '--glob', '*.html', '--glob', '*.log',
           str(BASE003), str(BASE002)]
    result = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    assert result.returncode == 1, ('CURRENT_CONSUMER_REFERENCE_OR_SCAN_ERROR', result.returncode, result.stderr.decode()[:500])
    return hashlib.sha256(pats.read_bytes()).hexdigest()


def verify_row(r, protected):
    path = Path(r['path'])
    keep = Path(r['keep_at'])
    assert r['path'] not in protected and str(keep) not in protected
    try:
        path.relative_to(WT_ROOT)
    except ValueError:
        raise AssertionError('OUTSIDE_OLD_WORKTREE: ' + str(path))
    assert keep != path
    assert path.parent.parent != WT_ROOT
    assert path.resolve(strict=True) == path
    assert keep.resolve(strict=True) == keep
    st = path.lstat()
    assert stat.S_ISREG(st.st_mode) and st.st_nlink == 1
    assert st.st_size == int(r['size_bytes'])
    assert st.st_blocks * 512 == int(r['allocated_bytes'])
    assert sha(path) == r['audit_sha256'] == r['current_source_sha256']
    assert sha(keep) == r['audit_sha256']
    return st


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--execute', action='store_true')
    args = parser.parse_args()
    lock = ROOT / 'runs/v6_r1_split_handoff_001/maintenance.lock'
    with open(lock, 'a') as lockfile:
        fcntl.flock(lockfile, fcntl.LOCK_EX | fcntl.LOCK_NB)
        targets, chosen = candidate_rows()
        protected = protected_paths()
        refs_sha = check_references(targets)
        for r in targets:
            verify_row(r, protected)
        before = os.statvfs(ROOT).f_bavail * os.statvfs(ROOT).f_frsize
        manifest = {'batch_id': 'A006_old_worktree_duplicates_20261129',
                    'status': 'PREFLIGHT_VALIDATED', 'targets': len(targets),
                    'allocated_target_bytes': sum(int(r['allocated_bytes']) for r in targets),
                    'retained_main_workspace_copies': 5952,
                    'rebound_original_paths': chosen,
                    'current_consumer_reference_scan': 'NO_EXACT_TARGET_PATH_MATCH_IN_002_OR_003_TEXT',
                    'target_paths_sha256': refs_sha, 'space_before_available_bytes': before}
        (HERE / 'RELEASE.json').write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n')
        print(json.dumps({k: v for k, v in manifest.items() if k != 'rebound_original_paths'}, ensure_ascii=False))
        if not args.execute:
            return
        progress = HERE / 'DELETION_PROGRESS.ndjson'
        assert not progress.exists(), 'PROGRESS_EXISTS'
        with open(progress, 'w') as out:
            for i, r in enumerate(targets):
                st = verify_row(r, protected)
                Path(r['path']).unlink()
                rec = {'path': r['path'], 'sha256': r['audit_sha256'], 'keep_at': r['keep_at'],
                       'allocated_bytes': st.st_blocks * 512, 'size_bytes': st.st_size,
                       'device': st.st_dev, 'inode': st.st_ino, 'status': 'DELETED',
                       'deleted_at': datetime.now(timezone.utc).isoformat()}
                out.write(json.dumps(rec, ensure_ascii=False) + '\n')
                if i % 100 == 0:
                    out.flush()
                    os.fsync(out.fileno())
            out.flush()
            os.fsync(out.fileno())
        assert all(not Path(r['path']).exists() for r in targets)
        assert all(Path(r['keep_at']).is_file() for r in targets)
        after = os.statvfs(ROOT).f_bavail * os.statvfs(ROOT).f_frsize
        receipt = {'batch_id': manifest['batch_id'], 'status': 'COMPLETE',
                   'deleted_files': len(targets), 'allocated_deleted_estimate_bytes': manifest['allocated_target_bytes'],
                   'space_before_available_bytes': before, 'space_after_available_bytes': after,
                   'df_available_delta_bytes': after - before, 'progress_sha256': sha(progress),
                   'completed_at': datetime.now(timezone.utc).isoformat()}
        (HERE / 'RECEIPT.json').write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + '\n')
        print(json.dumps(receipt, ensure_ascii=False))


if __name__ == '__main__':
    main()
