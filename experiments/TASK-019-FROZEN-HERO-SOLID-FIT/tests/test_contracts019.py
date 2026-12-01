import unittest,importlib.util,sys,tempfile
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'code'))
class Contracts(unittest.TestCase):
 def module(self):
  self.assertIsNotNone(importlib.util.find_spec('solid019'),'missing TASK019 geometry adapter')
  import solid019;return solid019
 def test_single_translation_inverse_and_mapping(self):
  q=self.module();v=np.array([[1.,2.,3.],[4.,5.,6.]]);t=np.array([.1,-.2,.3]);out=q.undo_translation(v+t,t)
  np.testing.assert_allclose(out,v,atol=1e-14)
  with self.assertRaises(ValueError):q.undo_translation(v,np.zeros(2))
 def test_exact_plane_cap_is_watertight_oriented(self):
  q=self.module();m=q.ellipsoid_mesh(np.r_[np.zeros(6),np.log([2.,1.,1.])],np.eye(3),np.array([0.,0.,1.,0.]))
  check=q.mesh_checks(m);self.assertTrue(check['watertight']);self.assertTrue(check['winding_consistent']);self.assertEqual(check['components_N'],1);self.assertLess(check['cap_plane_max_mm'],1e-8)
  self.assertAlmostEqual(check['volume_mm3'],4*np.pi/3,delta=.06)
  self.assertTrue(q.occupancy(m,np.array([[0,0,.3]]))[0]);self.assertFalse(q.occupancy(m,np.array([[0,0,-.3]]))[0])
 def test_true_union_not_stacked_shells(self):
  q=self.module();a=q.ellipsoid_mesh(np.r_[np.zeros(6),np.zeros(3)],np.eye(3),None);b=q.ellipsoid_mesh(np.r_[[.8,0,0],np.zeros(6)],np.eye(3),None)
  with tempfile.TemporaryDirectory() as td:
   u=q.exact_union(a,b,Path(td)/'union');c=q.mesh_checks(u)
  self.assertTrue(c['watertight']);self.assertEqual(c['components_N'],1);self.assertGreater(c['volume_mm3'],4.);self.assertLess(c['volume_mm3'],8.)
 def test_caps_excluded_from_material_denominator(self):
  q=self.module();m=q.ellipsoid_mesh(np.r_[np.zeros(6),np.zeros(3)],np.eye(3),np.array([0.,0.,1.,0.]))
  self.assertEqual(len(m['F'])+int(m['inferred_base_faces'].sum()),len(m['F_solid']))
  self.assertTrue((m['V'][m['F_solid'][m['inferred_base_faces']],2]==0).all())
if __name__=='__main__':unittest.main()

class FitContracts(unittest.TestCase):
 def test_camera_orients_convex_inward_independent_of_face_winding(self):
  self.assertIsNotNone(importlib.util.find_spec('fit019'),'missing TASK019 FIT-only fitter')
  import fit019,solid019
  ico=solid019.trimesh.creation.icosphere(subdivisions=3,radius=2.)
  keep=ico.triangles_center[:,2]>.5
  m=dict(V=np.asarray(ico.vertices),F=np.asarray(ico.faces)[keep,::-1],face_source=np.zeros(int(keep.sum()),int))
  C=np.eye(4)[None];C[0,:3,3]=[0,0,8]
  cfg=dict(surface_samples=1200,seed=19,curvature_neighbors=36,curvature_seed_min_per_mm=.025,probe_distance_mm=.25)
  sample=fit019.surface_features(m,C,cfg)
  ok=sample['reliable_inward'];self.assertGreater(ok.mean(),.5)
  self.assertGreater(np.mean(np.sum(sample['normal'][ok]*sample['P'][ok],axis=1)>0),.95)
 def test_heldout_and_old_body_reads_rejected(self):
  import capture019
  capture019.install_guard([dict(role='HOLDOUT',RGB='/tmp/task019-held.png')])
  for p in ['/tmp/task019-held.png','/tmp/old/P1.npz','/tmp/GT_SHAPE.json']:
   with self.assertRaisesRegex(PermissionError,'TASK019_PREDICTION_READ_FORBIDDEN'):open(p,'rb')

class MaskNormalization(unittest.TestCase):
 def test_empty_background_padding_does_not_weaken_false_positive_cost(self):
  import fit019
  self.assertTrue(hasattr(fit019,'mask_weights'),'missing foreground-normalized visibility weights')
  target=np.array([True,False]);known=np.ones(2,bool);prob=np.array([1.,1.])
  w=fit019.mask_weights(target,known,3.)
  target2=np.r_[target,np.zeros(100,bool)];known2=np.ones(102,bool);prob2=np.r_[prob,np.zeros(100)]
  w2=fit019.mask_weights(target2,known2,3.)
  self.assertAlmostEqual(float(np.sum(w*(prob-target)**2)),float(np.sum(w2*(prob2-target2)**2)))

class BooleanPrecision(unittest.TestCase):
 def test_quantized_oblique_bottom_is_restored_and_stays_excluded(self):
  import solid019 as q
  self.assertTrue(hasattr(q,'clip_boolean'),'missing bounded numerical cap adapter')
  plane=np.array([.2,-.3,1.,.15]);plane/=np.linalg.norm(plane[:3])
  m=q.ellipsoid_mesh(np.r_[np.zeros(6),np.zeros(3)],np.eye(3),plane)
  V=m['V'].astype(np.float32).astype(float);result=q.clip_boolean(V,m['F_solid'],plane)
  c=q.mesh_checks(result);self.assertTrue(c['watertight']);self.assertGreater(c['cap_faces_N'],0);self.assertLess(c['cap_plane_max_mm'],1e-8)
  self.assertLess(abs(c['volume_mm3']-q.mesh_checks(m)['volume_mm3']),1e-5)
