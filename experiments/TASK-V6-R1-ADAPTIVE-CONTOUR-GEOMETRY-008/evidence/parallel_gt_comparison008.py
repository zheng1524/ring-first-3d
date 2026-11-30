"""Two disjoint-group comparison workers, then a single verified aggregation."""
import concurrent.futures
import csv
import subprocess
import sys
import time
from pathlib import Path

T = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(T/'code'))
import gt008

deadline = time.monotonic() + 1800
receipt = T/'evidence/GT_EVALUATION_RECEIPT008.json'
while not receipt.exists():
    assert time.monotonic() < deadline, '008 evaluation receipt wait timed out'
    time.sleep(2)
evaluation = gt008.read(receipt)
assert len(evaluation['files']) == 14
for item in evaluation['files']:
    gt008.asset(item['path'], item['sha256'])
groups = sorted({r['group'] for r in gt008.read(T/'CASES.json')['cases']})

def run(group):
    with (T/'evidence'/('COMPARE007_WORKER_'+group+'.log')).open('w') as log:
        proc = subprocess.run(['bash', str(T/'code/python008.sh'), str(T/'code/gt008.py'), '--compare007', '--group', group], stdout=log, stderr=subprocess.STDOUT)
    assert proc.returncode == 0, group
    print('COMPARE007_GROUP_COMPLETE', group, flush=True)

with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
    list(pool.map(run, groups))

parts = [T/'evidence/compare007_groups'/(g+'.json') for g in groups]
data = [gt008.read(p) for p in parts]
out = dict(data[0])
identity_keys = ('prediction_freeze_sha256', 'reference_freeze_sha256', 'reference_directory', 'GT_manifest', 'reference_modified')
assert all(all(d[k] == out[k] for k in identity_keys) for d in data)
out['records'] = [r for d in data for r in d['records']]
assert len(out['records']) == 11
assert len({(r['group'], r['configuration']) for r in out['records']}) == 11
out['configuration_denominator'] = len(out['records'])
out['same_start_configuration_N'] = sum(r.get('same_P0', {}).get('identical', False) for r in out['records'])
out['evaluated_configuration_N'] = sum(r['status'] == 'EVALUATED_SAME_P0_READONLY007' for r in out['records'])
out['aggregation'] = dict(workers=2, disjoint_groups=True, group_outputs=[gt008.asset(p) for p in parts])
gt008.verify_freeze(T)
gt008.verify_freeze(Path(out['reference_directory']))
gt008.save(T/'evidence/COMPARE007_GT.json', out)
rows = []
for p in parts:
    with p.with_suffix('.csv').open() as stream:
        rows.extend(csv.DictReader(stream))
assert len(rows) == 44
keys = sorted(set().union(*(r.keys() for r in rows)))
with (T/'evidence/COMPARE007_GT.csv').open('w') as stream:
    writer = csv.DictWriter(stream, keys)
    writer.writeheader()
    writer.writerows(rows)
print('COMPARE007_AGGREGATED', out['configuration_denominator'], out['same_start_configuration_N'], out['evaluated_configuration_N'], len(rows), flush=True)
