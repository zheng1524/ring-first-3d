import unittest,importlib.util
from pathlib import Path
import numpy as np
CODE=Path(__file__).resolve().parents[1]/'code/geometry018.py'
class Contracts(unittest.TestCase):
 def setUp(self):
  self.assertTrue(CODE.exists(),'real geometry adapter missing')
  spec=importlib.util.spec_from_file_location('geometry018',CODE);self.m=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.m)
 def test_compact_preserves_original_identity(self):
  V=np.array([[8,8,8],[0,0,5],[1,0,5],[0,1,5.]])
  out=self.m.compact(V,np.array([[1,2,3]]),np.array([27]))
  np.testing.assert_array_equal(out['V'],V[1:]);np.testing.assert_array_equal(out['F'],[[0,1,2]])
  np.testing.assert_array_equal(out['original_vertex_id'],[1,2,3]);np.testing.assert_array_equal(out['original_face_id'],[27])
 def test_increment_counts_prior_once(self):
  self.assertAlmostEqual(self.m.bounded_increment(.39,.2,.15,.4),.01)
  self.assertAlmostEqual(self.m.bounded_increment(-.39,-.2,.15,.4),-.01)
 def test_stable_support_is_rotation_invariant(self):
  import trimesh
  mesh=trimesh.creation.icosphere(subdivisions=2,radius=3)
  a=dict(V=np.asarray(mesh.vertices),F=np.asarray(mesh.faces))
  R=np.array([[0.,0,1],[1,0,0],[0,1,0]])
  b=dict(V=a['V']@R.T+np.array([3,7,-2]),F=a['F'])
  cfg={'boundary_distance_mm':.15,'smooth_dot_min':.95,'normal_dot_min':.7}
  np.testing.assert_array_equal(self.m.stable_faces(a,a,cfg),self.m.stable_faces(b,b,cfg))
 def test_ply_roundtrip_removes_orphans(self):
  import tempfile,trimesh
  m=dict(V=np.array([[0,0,5],[1,0,5],[0,1,5],[90,90,90.]]),F=np.array([[0,1,2]]))
  with tempfile.TemporaryDirectory() as td:
   info=self.m.export_ply(Path(td)/'a.ply',m,np.array([0]))
   out=trimesh.load(Path(td)/'a.ply',process=False)
   self.assertEqual(len(out.vertices),3);self.assertEqual(info['faces_N'],1)
 def test_shared_ownership_never_counts_conflict_as_new(self):
  self.assertTrue(hasattr(self.m,'ownership'),'real ownership missing')
  # Three separated tiny triangles: matching, contradictory layer, no A footprint.
  A=dict(V=np.array([[0,0,5],[1,0,5],[0,1,5.]]),F=np.array([[0,1,2]]),K=np.eye(3),C=np.eye(4))
  B=dict(V=np.array([[.1,.1,5],[.2,.1,5],[.1,.2,5],[.1,.1,5.5],[.2,.1,5.5],[.1,.2,5.5],[2,2,5],[2.1,2,5],[2,2.1,5.]]),F=np.arange(9).reshape(3,3),K=np.eye(3),C=np.eye(4))
  o=self.m.ownership(A,B,dict(overlap_gate_mm=.8,dedup_distance_mm=.15))
  np.testing.assert_array_equal(o['unique'],[False,False,True])
  self.assertTrue(o['conflict'][1]);self.assertFalse(o['keep'][0]);self.assertTrue(o['keep'][1])
