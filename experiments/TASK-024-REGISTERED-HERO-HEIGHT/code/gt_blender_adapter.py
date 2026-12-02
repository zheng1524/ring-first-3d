"""Reuse previous original-world exporter adapter without copying its logic."""
from pathlib import Path
import runpy
runpy.run_path(str(Path(__file__).resolve().parents[2]/'TASK-023B-FAST-STAGED-UPDATE/code/gt_blender_adapter.py'),run_name='__main__')
