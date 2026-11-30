"""One-line in-memory adapter for frozen002's inactive-vertex graph fallback.

The historical source remains byte-for-byte unchanged.  Its fallback slices
rows, although NumPy's argsort result must be sliced by neighbor columns.
"""
from functools import lru_cache
from pathlib import Path
import hashlib
import types

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / 'src/ring_first_3d/mainline/lineage/experiments/TASK-E4-STRUCTURED-BODY-UPDATE-002/code/deformation_graph.py'
EXPECTED_SHA256 = '511e83ba522c025a5da5ef8b9aa939c70733f307a9f292d2d635890800748e41'
BEFORE = 'ids[bad]=np.argsort(eu,axis=1)[:neighbors]'
AFTER = 'ids[bad]=np.argsort(eu,axis=1)[:,:neighbors]'


@lru_cache(maxsize=1)
def corrected_graph_class():
    raw = SOURCE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != EXPECTED_SHA256:
        raise ValueError('FROZEN_002_GRAPH_SOURCE_CHANGED')
    source = raw.decode('utf-8')
    if source.count(BEFORE) != 1:
        raise ValueError('FROZEN_002_GRAPH_PATCH_SITE_CHANGED')
    module = types.ModuleType('task009_corrected_historical002_deformation_graph')
    module.__file__ = str(SOURCE)
    exec(compile(source.replace(BEFORE, AFTER), str(SOURCE), 'exec'), module.__dict__)
    return module.DeformationGraph
