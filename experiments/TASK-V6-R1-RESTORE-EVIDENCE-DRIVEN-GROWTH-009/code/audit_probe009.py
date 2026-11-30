"""Post-decision numeric audit of fixed-probe CAD rejection, in millimetres."""
from pathlib import Path
import argparse
import csv
import json
import sys

import numpy as np

T9 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(T9 / 'code'))
from run009 import INDEXES, RUNS, b8, r8


def worst_probe(parent, initial, candidate, parent_body, initial_body, candidate_body):
    records = []
    for video in candidate['per_video']:
        cp = np.asarray(candidate['per_video'][video]['material_ring']['probe_penetration_mm'])
        op = np.asarray(parent['per_video'][video]['material_ring']['probe_penetration_mm'])
        ip = np.asarray(initial['per_video'][video]['material_ring']['probe_penetration_mm'])
        eps = max(1e-5, candidate['per_video'][video]['material_ring']['epsilon_mm'],
                  parent['per_video'][video]['material_ring']['epsilon_mm'],
                  initial['per_video'][video]['material_ring']['epsilon_mm'])
        old = {tuple(face): j for j, face in enumerate(parent_body['F'])}
        first = {tuple(face): j for j, face in enumerate(initial_body['F'])}
        maxima = None
        for j, face in enumerate(candidate_body['F']):
            key = tuple(face)
            a = op[old[key]] if key in old else np.zeros(cp.shape[1:])
            b = ip[first[key]] if key in first else np.zeros(cp.shape[1:])
            allowed = np.minimum(a, b) + eps
            excess = cp[j] - allowed
            k = np.unravel_index(int(np.argmax(excess)), excess.shape)
            value = float(excess[k])
            if maxima is None or value > maxima['excess_mm']:
                maxima = dict(video=video, face_id=j, probe_index=[int(x) for x in k],
                              candidate_penetration_mm=float(cp[(j,) + k]),
                              allowed_penetration_mm=float(allowed[k]),
                              excess_mm=value, epsilon_mm=eps,
                              old_face_retained=key in old, P0_face_retained=key in first)
        records.append(maxima)
    return records


def audit(indexes=INDEXES):
    rows = []
    for index in indexes:
        item = b8.items()[index]
        folder = RUNS / item['group'] / item['configuration']
        if not (folder / 'GROWTH.json').exists():
            continue
        growth = json.loads((folder / 'GROWTH.json').read_text())
        relevant = [a for a in growth.get('attempts', [])
                    if any('MAPPED_FIXED_PROBE_NEW_OR_WORSENING_PENETRATION' in r
                           for r in a.get('reasons', []))]
        if not relevant:
            continue
        data = b8.load(item)
        initial_body = dict(np.load(folder / 'P0.npz'))
        parent_body = dict(np.load(folder / 'P1.npz'))
        first = r8.geometry(dict(data, body=initial_body), initial_body['V'], initial_body['V'])
        old = r8.geometry(dict(data, body=parent_body), parent_body['V'], initial_body['V'])
        for attempt in relevant:
            base = folder / 'growth' / ('CANDIDATE_' + str(attempt['candidate']))
            if attempt['method'] == 'EMBEDDED_EXACT_BOOLEAN':
                base = base / 'EMBEDDED_BOOLEAN'
            path = base / 'AFTER_REOPT.npz'
            if not path.exists():
                continue
            body = dict(np.load(path))
            measured = r8.geometry(dict(data, body=body), body['V'], initial_body['V'])
            for probe in worst_probe(old, first, measured,
                                     parent_body, initial_body, body):
                rows.append(dict(index=index, group=item['group'],
                                 configuration=item['configuration'],
                                 candidate=attempt['candidate'], method=attempt['method'],
                                 actual_post_steps=attempt.get('post_topology_attempted_steps', 0),
                                 **probe))
    path = T9 / 'evidence/PROBE_FAILURES.csv'
    path.parent.mkdir(parents=True, exist_ok=True)
    keys = list(dict.fromkeys(k for row in rows for k in row)) or ['status']
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=keys, lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k: json.dumps(v) if isinstance(v, list) else v for k, v in row.items()})
    print('PROBE_AUDIT009', len(rows), flush=True)
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--index', type=int)
    args = parser.parse_args()
    audit(INDEXES if args.index is None else (args.index,))
