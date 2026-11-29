#!/usr/bin/env python3
"""Retire old standalone geometry whose archived metrics are complete."""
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

ROOT = Path('/home/liu/ring_first_3d_workspace')
WT = Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace')
OLD = WT / 'TASK-V6-R1-FULL-B-001/experiments/TASK-V6-R1-STORAGE-REAUDIT-001'
T = Path(__file__).resolve().parent
BASE002 = WT / 'TASK-V6-R1-BODY-INIT-002/experiments/TASK-V6-R1-DXY-HERO-BODY-INIT-002'
BASE003 = WT / 'TASK-V6-R1-BASE-FIRST-003/experiments/TASK-V6-R1-BASE-FIRST-HERO-ALIGNMENT-003'
M4 = WT / 'TASK-V6-R1-M4-002/experiments/TASK-V6-R1-M4-REGISTRATION-MAINLINE-002'


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()


def protected():
    with open(BASE002 / 'evidence/PRESERVE_DEPENDENCIES.csv', newline='') as f:
        paths = {r['path'] for r in csv.DictReader(f)}
    def visit(x):
        if isinstance(x, dict):
            if isinstance(x.get('path'), str):
                paths.add(x['path'])
            for v in x.values():
                visit(v)
        elif isinstance(x, list):
            for v in x:
                visit(v)
    with open(M4 / 'evidence/RETAIN_DEPENDENCIES.json') as f:
        visit(json.load(f))
    return paths


def rows():
    with gzip.open(OLD / 'MESH_METRICS.csv.gz', 'rt', newline='') as f:
        metrics = {r['path']: r for r in csv.DictReader(f)}
    result = []
    with gzip.open(OLD / 'PROPOSED_FILES.csv.gz', 'rt', newline='') as f:
        for r in csv.DictReader(f):
            if r['disposition'] != 'PROPOSE_MESH_AFTER_METRICS' or r['metric_status'] != 'RECORDED':
                continue
            try:
                Path(r['path']).relative_to(ROOT / 'runs')
            except ValueError:
                continue
            m = metrics[r['path']]
            assert m['sha256'] == r['sha256'] and m['status'] == 'RECORDED'
            assert m['vertices'] and m['faces'] and m['bounds'] and m['surface_area']
            result.append(r)
    assert len(result) == 5850
    return result


def check(r, guards):
    p = Path(r['path'])
    assert r['path'] not in guards
    assert p.resolve(strict=True) == p
    assert p.suffix.lower() in ('.ply', '.obj', '.stl')
    p.relative_to(ROOT / 'runs')
    st = p.lstat()
    assert stat.S_ISREG(st.st_mode) and st.st_nlink == 1
    assert st.st_size == int(r['size_bytes'])
    assert st.st_blocks * 512 == int(r['allocated_bytes'])
    assert sha(p) == r['sha256']
    return st


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--execute', action='store_true')
    execute = ap.parse_args().execute
    with open(ROOT / 'runs/v6_r1_split_handoff_001/maintenance.lock', 'a') as f:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        items = rows()
        guards = protected()
        paths = T / 'RECORDED_MESH_TARGET_PATHS.txt'
        paths.write_text(''.join(r['path'] + '\n' for r in items))
        cmd = ['rg', '-q', '-F', '-f', str(paths), '--glob', '*.py', '--glob', '*.json',
               '--glob', '*.csv', '--glob', '*.md', '--glob', '*.html', '--glob', '*.log',
               str(BASE003), str(BASE002)]
        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        assert res.returncode == 1, ('CURRENT_CONSUMER_REFERENCE_OR_SCAN_ERROR', res.returncode, res.stderr.decode()[:500])
        for r in items:
            check(r, guards)
        before = os.statvfs(ROOT).f_bavail * os.statvfs(ROOT).f_frsize
        release = {'batch_id': 'A007_recorded_old_mesh_20261129', 'status': 'PREFLIGHT_VALIDATED',
                   'targets': len(items), 'allocated_target_bytes': sum(int(r['allocated_bytes']) for r in items),
                   'metric_archive_sha256': sha(OLD / 'MESH_METRICS.csv.gz'),
                   'audit_proposal_sha256': sha(OLD / 'PROPOSED_FILES.csv.gz'),
                   'target_paths_sha256': sha(paths),
                   'current_consumer_reference_scan': 'NO_EXACT_TARGET_PATH_MATCH_IN_002_OR_003_TEXT',
                   'space_before_available_bytes': before}
        (T / 'MESH_RELEASE.json').write_text(json.dumps(release, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps(release, ensure_ascii=False))
        if not execute:
            return
        progress = T / 'MESH_DELETION_PROGRESS.ndjson'
        assert not progress.exists(), 'PROGRESS_EXISTS'
        with open(progress, 'w') as out:
            for i, r in enumerate(items):
                st = check(r, guards)
                Path(r['path']).unlink()
                out.write(json.dumps({'path': r['path'], 'sha256': r['sha256'], 'size_bytes': st.st_size,
                                      'allocated_bytes': st.st_blocks * 512, 'device': st.st_dev,
                                      'inode': st.st_ino, 'status': 'DELETED',
                                      'deleted_at': datetime.now(timezone.utc).isoformat()}, ensure_ascii=False) + '\n')
                if i % 100 == 0:
                    out.flush()
                    os.fsync(out.fileno())
            out.flush()
            os.fsync(out.fileno())
        assert all(not Path(r['path']).exists() for r in items)
        after = os.statvfs(ROOT).f_bavail * os.statvfs(ROOT).f_frsize
        receipt = {'batch_id': release['batch_id'], 'status': 'COMPLETE', 'deleted_files': len(items),
                   'allocated_deleted_estimate_bytes': release['allocated_target_bytes'],
                   'space_before_available_bytes': before, 'space_after_available_bytes': after,
                   'df_available_delta_bytes': after - before, 'progress_sha256': sha(progress),
                   'completed_at': datetime.now(timezone.utc).isoformat()}
        (T / 'MESH_RECEIPT.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps(receipt, ensure_ascii=False))


if __name__ == '__main__':
    main()
