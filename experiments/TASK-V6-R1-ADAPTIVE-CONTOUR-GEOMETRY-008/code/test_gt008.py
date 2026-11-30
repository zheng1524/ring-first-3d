"""Synthetic-only evaluator wrapper contracts; no real GT access."""
import unittest,tempfile,json,hashlib
from unittest.mock import patch
from pathlib import Path
import numpy as np
try:import gt008
except ImportError:gt008=None

class GTBoundary(unittest.TestCase):
 def test_comparison_group_worker_does_not_write_shared_aggregation(self):
  with tempfile.TemporaryDirectory()as p:
   root=Path(p);old=root/'reference';old.mkdir();(root/'evidence').mkdir()
   for task in (root,old):gt008.save(task/'PREDICTION_FREEZE.json',dict(GT_accessed=False,files=[]))
   gt008.save(root/'evidence/GT_MANIFEST.json',dict(prediction_freeze_sha256=gt008.sha(root/'PREDICTION_FREEZE.json'),entries=[]));gt008.save(root/'config.json',dict(GT_registration=dict(surface_samples=6000,iterations=60,initial_rotations=24)))
   table=root/'evidence/COMPARE007_GT.csv';table.write_text('parent-owned sentinel\n')
   with patch.object(gt008,'_runtime',return_value=(None,None,None)):gt008.compare007(group_filter='disjoint_group',task=root,reference=old)
   self.assertEqual(table.read_text(),'parent-owned sentinel\n');self.assertFalse((root/'evidence/COMPARE007_GT.json').exists());self.assertTrue((root/'evidence/compare007_groups/disjoint_group.json').exists())
 def test_group_worker_does_not_write_shared_aggregation(self):
  with tempfile.TemporaryDirectory()as p:
   root=Path(p);(root/'evidence').mkdir();gt008.save(root/'PREDICTION_FREEZE.json',dict(GT_accessed=False,files=[]));gt008.save(root/'evidence/GT_MANIFEST.json',dict(prediction_freeze_sha256=gt008.sha(root/'PREDICTION_FREEZE.json'),entries=[]));gt008.save(root/'config.json',dict(GT_registration=dict(surface_samples=6000,iterations=60,initial_rotations=24)))
   table=root/'evidence/GT_SHAPE008.csv';table.write_text('parent-owned sentinel\n')
   with patch.object(gt008,'_runtime',return_value=(None,None,None)):gt008.evaluate(group_filter='disjoint_group',task=root)
   self.assertEqual(table.read_text(),'parent-owned sentinel\n');self.assertFalse((root/'evidence/GT_EVALUATION_RECEIPT008.json').exists())
 def test_import_does_not_require_freeze_or_gt(self):self.assertIsNotNone(gt008)
 def test_absent_freeze_blocks_before_gt_manifest(self):
  self.assertIsNotNone(gt008)
  with tempfile.TemporaryDirectory() as p:
   with self.assertRaises(FileNotFoundError):gt008.verify_freeze(Path(p))
 def test_frozen_prediction_mutation_rejected(self):
  self.assertIsNotNone(gt008)
  with tempfile.TemporaryDirectory() as p:
   root=Path(p);f=root/'prediction.npz';f.write_bytes(b'first');manifest=dict(GT_accessed=False,files=[dict(path=str(f),sha256=hashlib.sha256(f.read_bytes()).hexdigest())]);(root/'PREDICTION_FREEZE.json').write_text(json.dumps(manifest));gt008.verify_freeze(root);f.write_bytes(b'changed')
   with self.assertRaises(AssertionError):gt008.verify_freeze(root)
 def test_cross_ring_same_name_is_one_identity(self):
  self.assertIsNotNone(gt008)
  self.assertEqual(gt008.physical_identity('GP_IIa_9.5mm_closed_R5_double_refY'),gt008.physical_identity('GP_IIa_9.5mm_closed_R10_single_refY'))
 def test_actual_cube_sections_and_fixed_native_height(self):
  self.assertIsNotNone(gt008)
  import trimesh
  m=trimesh.creation.box(extents=[2,3,4]);body=dict(V=np.asarray(m.vertices),F=np.asarray(m.faces));r=gt008.local_geometry(body,body,np.eye(4))
  self.assertAlmostEqual(r['prediction_height_GT_native_Z_mm'],4.);self.assertGreater(r['sections']['XZ']['prediction_segment_N'],0)
  segments=np.asarray(r['sections']['XZ']['prediction_segments_mm']);self.assertTrue(np.allclose(segments[:,:,1],0))

 def test_same_p0_checks_shape_topology_and_bias(self):
  self.assertTrue(hasattr(gt008,'same_p0'),'shared-start comparator missing')
  p=dict(V=np.array([[0.,0.,0.]]),F=np.array([[0,0,0]]),F_solid=np.array([[0,0,0]]),b=np.array([.01]))
  q={k:v.copy()for k,v in p.items()};self.assertTrue(gt008.same_p0(p,q)['identical'])
  q['b'][0]+=.01;r=gt008.same_p0(p,q);self.assertFalse(r['identical']);self.assertIn('b',r['mismatched_fields'])
 def test_compare007_blocks_on_current_freeze_before_old_assets(self):
  self.assertTrue(hasattr(gt008,'compare007'),'postfreeze historical evaluator missing')
  with tempfile.TemporaryDirectory()as p:
   with self.assertRaises(FileNotFoundError):gt008.compare007(task=Path(p),reference=Path(p)/'unopened_old')

if __name__=='__main__':unittest.main()
