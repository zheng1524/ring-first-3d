"""Compare strict replay input arrays and identity to original frozen capture."""
from pathlib import Path
import argparse,json,numpy as np
p=argparse.ArgumentParser();p.add_argument('--original',type=Path,required=True);p.add_argument('--replay',type=Path,required=True);a=p.parse_args()
for c in json.loads((a.original/'CONFIG.json').read_text())['cases']:
    old=a.original/c['id'];new=a.replay/c['id']
    for name in ['A.npz','B.npz','P1.npz',*json.loads((old/'CAD_INDEX.json').read_text()).values()]:
        x=np.load(old/name);y=np.load(new/name);assert x.files==y.files
        for key in x.files:np.testing.assert_array_equal(x[key],y[key])
    for name in ['SELECTION.json','AVAILABLE_SOURCES.json','A_SOURCE.json','B_SOURCE.json','FRAMES.json','INPUT_HASHES.json']:
        assert json.loads((old/name).read_text())==json.loads((new/name).read_text()),(c['id'],name)
    print(c['id'],'EXACT_NUMERICAL_INPUT_MATCH')
