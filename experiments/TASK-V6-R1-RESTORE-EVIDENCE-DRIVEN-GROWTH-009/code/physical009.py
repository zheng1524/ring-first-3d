"""Read-only paired P0/P1/P2 Ring, base and independent dense mesh audit."""
from pathlib import Path
import argparse
import csv
import json
import sys

import numpy as np

T9 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(T9 / 'code'))
from run009 import T8, INDEXES, RUNS, b8, r8, save, digest
from gates008 import DenseGuard


def scalar_fields(value, prefix=''):
    return {prefix + key: field for key, field in value.items()
            if not isinstance(field, (dict, list))}


def evaluate(indexes=INDEXES):
    rows = []
    for index in indexes:
        item = b8.items()[index]
        folder = RUNS / item['group'] / item['configuration']
        source = T8 / 'runs/results' / item['group'] / item['configuration']
        if not (folder / 'COMPLETE.json').exists():
            raise ValueError('009_PREDICTION_INCOMPLETE:' + str(folder))
        data = b8.load(item)
        p0 = dict(np.load(folder / 'P0.npz'))
        p1 = dict(np.load(folder / 'P1.npz'))
        p2 = dict(np.load(folder / 'P2.npz'))
        source_geometry = {name: b8.read(source / ('GEOMETRY_' + name + '.json'))
                           for name in ('P0', 'P1')}
        final_geometry = r8.compact_all(r8.geometry(dict(data, body=p2), p2['V'], p0['V']))
        ring = r8.image_ring(p2['V'], p2['F_solid'], data['frames'], data['video_cads'])
        guard = DenseGuard(data, p0, b8.CFG['008']['CAD_epsilon_mm'])
        guard.accept(p1, guard.measure(p1))
        dense, _ = guard.inspect(p2)
        record = dict(group=item['group'], configuration=item['configuration'],
                      P0=source_geometry['P0'], P1=source_geometry['P1'], P2=final_geometry,
                      independent014_P2=dense, ring_images_P2=ring,
                      original_geometry_sha256={name: digest(source / ('GEOMETRY_' + name + '.json'))
                                                for name in ('P0', 'P1')},
                      GT_read=False, metric_unit='mm or mm2 as named',
                      same_P0=True)
        save(folder / 'PHYSICAL_PAIR.json', record)
        for name in ('P0', 'P1', 'P2'):
            g = record[name]
            for video, metrics in g.get('per_video', {}).items():
                row = dict(index=index, group=item['group'], configuration=item['configuration'],
                           state=name, video=video,
                           **scalar_fields(metrics),
                           **scalar_fields(metrics.get('material_ring', {}), 'CAD_'),
                           **scalar_fields(metrics.get('reverse_CAD_inside_body') or {}, 'reverse_CAD_'))
                rows.append(row)
        print('PHYSICAL009', index, dense['reasons'], flush=True)
    path = T9 / 'evidence/RING_BASE_TOPOLOGY.csv'
    path.parent.mkdir(parents=True, exist_ok=True)
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=keys, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--index', type=int)
    args = parser.parse_args()
    evaluate(INDEXES if args.index is None else (args.index,))
