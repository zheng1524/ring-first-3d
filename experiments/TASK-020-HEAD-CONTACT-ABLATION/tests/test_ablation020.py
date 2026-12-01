import unittest,sys,ast,subprocess
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[3];P=ROOT/'experiments/TASK-019-FROZEN-HERO-SOLID-FIT/code/fit019.py'
sys.path.insert(0,str(P.parent))
import solid019 as g
class Ablation(unittest.TestCase):
 def contact(self,h,e):
  tree=ast.parse(P.read_text());fit=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='fit_body');res=next(n for n in fit.body if isinstance(n,ast.FunctionDef) and n.name=='residual');a=next(n for n in res.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='contact' for t in n.targets))
  return eval(compile(ast.Expression(a.value),'contact','eval'),dict(np=np,height=h,extent=e))
 def test_floating_head_has_no_downward_contact_force(self):
  np.testing.assert_array_equal(self.contact(20.,3.),[0.,0.])
 def test_buried_head_still_penalized(self):
  self.assertGreater(self.contact(-20.,3.)[1],80)
 def test_intersecting_head_no_added_contact_force(self):
  np.testing.assert_array_equal(self.contact(0.,3.),[0.,0.])
 def test_only_approved_predictor_change(self):
  old=subprocess.check_output(['git','show','9faf5a7c12ab4e9780acc1de0e07b2fcbbe3975c:'+str(P.relative_to(ROOT))],cwd=ROOT,text=True)
  self.assertEqual(P.read_text(),old.replace('max(0,height-extent+.05)','0.0'))
 def test_original_clip_keeps_floating_closed_head(self):
  p=np.r_[0.,0.,5.,0.,0.,0.,np.log([1.,2.,1.])];m=g.ellipsoid_mesh(p,np.eye(3),np.array([0.,0.,1.,0.]));check=g.mesh_checks(m)
  self.assertTrue(check['watertight']);self.assertEqual(check['cap_faces_N'],0);self.assertGreater(m['V'][:,2].min(),3.9)
 def test_original_clip_caps_intersecting_head(self):
  p=np.r_[0.,0.,0.,0.,0.,0.,np.log([1.,2.,1.])];m=g.ellipsoid_mesh(p,np.eye(3),np.array([0.,0.,1.,0.]));check=g.mesh_checks(m)
  self.assertTrue(check['watertight']);self.assertGreater(check['cap_faces_N'],0);self.assertLess(check['cap_plane_max_mm'],1e-9)
