"""Run the unchanged005 extraction kernel against audited008 original sources."""
import bpy, sys, json, hashlib
import numpy as np
from pathlib import Path
T = Path(__file__).resolve().parent.parent
expected = '0c6009efac9343d5d21f49eab5bf561d529f3c45f22779d7e2b8edada4b5196e'
assert hashlib.sha256((T/'PREDICTION_FREEZE.json').read_bytes()).hexdigest() == expected
sources = json.loads((T/'evidence/GT_SOURCES008.json').read_text())
kernel = T.parent/'TASK-V6-R1-HERO-BODY-ALTERNATING-PILOT-005/evidence/export_original_gt005.py'
assert hashlib.sha256(kernel.read_bytes()).hexdigest() == '44cc35f86715bf88ab271055283a7d8901e19003a006c9e7d18ea6ae8b99ac5b'
code = kernel.read_text().split('records = []', 1)[1]
code = 'records = []' + code.replace("'gt_original'", "'gt_original008'").replace("'BLENDER_EXPORTS.json'", "'BLENDER_EXPORTS008.json'")
exec(compile(code, str(kernel), 'exec'))
