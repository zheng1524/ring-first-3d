"""Verify protected cache; optionally materialize into a NEW recovery root.

python3 RECOVER.py                  # verify bundled bytes only
python3 RECOVER.py --output /tmp/007-recovered-inputs

Files are written under OUTPUT/home/liu/... (original absolute path without /).
Never writes to original frozen paths and never overwrites existing destinations.
After inspection, repository loader paths must be mapped to recovery root explicitly.
Large native HERO/RGB and frozen prior cache dependencies remain at retained paths.
"""
from pathlib import Path
import argparse,hashlib,json,shutil
p=argparse.ArgumentParser();p.add_argument('--output',type=Path);a=p.parse_args()
task=Path(__file__).resolve().parents[2]
rows=json.loads(Path(__file__).with_name('MANIFEST.json').read_text())['files']
for r in rows:
 src=task/r['protected_relative_path'];assert hashlib.sha256(src.read_bytes()).hexdigest()==r['sha256'],str(src)
 if a.output:
  dst=a.output/Path(r['path']).relative_to('/');assert not dst.exists(),f'Refuse overwrite: {dst}'
  dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
print(f'Verified {len(rows)} original paths; materialized={bool(a.output)}; original frozen paths untouched')
