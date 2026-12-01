import unittest,sys,importlib
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'code'))
class Contracts(unittest.TestCase):
 def api(self):return importlib.import_module('common021')
 def test_novel_area_must_be_unique_against_every_selected_source(self):
  a=dict(unique=np.array([1,1,0,1],bool),conflict=np.array([0,0,0,0],bool));b=dict(unique=np.array([1,0,1,1],bool),conflict=np.array([0,0,0,1],bool))
  np.testing.assert_array_equal(self.api().trusted_new_mask([a,b]),[1,0,0,0])
 def test_direction_uses_camera_center_to_shared_head_center(self):
  A=self.api().ray_angles(np.array([[1.,0,0],[0.,1,0],[-1.,0,0]]),np.zeros(3));self.assertAlmostEqual(A[0,1],90);self.assertAlmostEqual(A[0,2],180)
 def test_far_sidewall_not_head_due_to_source_component_size(self):
  rng=np.random.default_rng(21);anchor=rng.normal(size=(300,3));P=np.array([[0.,0,0],[0.,0,20.]])
  keep=self.api().extension_head_gate(P,np.full((2,2),-.1),np.ones(2,bool),anchor);np.testing.assert_array_equal(keep,[1,0])
 def test_reused_first_depth_matches_actual_sphere_ray_cast(self):
  import arcs021 as a
  c=self.api();p=np.r_[0.,0.,5.,0.,0.,0.,np.log([1.,1.,1.])];Q=np.eye(3);uv=np.array([[0.,0.],[.1,0.],[.5,0.]]);f=dict(C=np.eye(4),K=np.eye(3));r=a.rays(uv,f);z=a.first_depth(p,Q,'ellipsoid',r);m=c.ellipsoid_mesh(p,Q,None,subdivisions=4);actual=c.geo.cast(c.scene(m['V'],m['F']),uv,np.eye(3),np.eye(4))[0]
  np.testing.assert_allclose(z[:2],actual[:2],atol=.01);self.assertTrue(np.isinf(z[2]) and np.isinf(actual[2]))
 def test_three_source_original_face_lineage_survives_merge(self):
  c=self.api();meshes=[dict(V=np.array([[0.,0,i],[1.,0,i],[0.,1,i]]),F=np.array([[0,1,2]]),original_face_id=np.array([100+i]),original_vertex_id=np.arange(3)+10*i) for i in range(3)];m=c.geo.merge_sources(meshes,[np.ones(1,bool)]*3);np.testing.assert_array_equal(m['face_source'],[0,1,2]);np.testing.assert_array_equal(m['original_face_id'],[100,101,102]);np.testing.assert_allclose(m['V'][m['F'][2]],meshes[2]['V'])

class FitHook(unittest.TestCase):
 def test_default_residual_identical_and_optional_arc_hook_is_used(self):
  import common021 as c,fit019,ast,types
  from unittest.mock import patch
  old=c.subprocess.check_output(['git','show',c.BASE+':experiments/TASK-019-FROZEN-HERO-SOLID-FIT/code/fit019.py'],cwd=c.ROOT,text=True)
  node=next(n for n in ast.parse(old).body if isinstance(n,ast.FunctionDef) and n.name=='fit_body');node.name='old_fit';ns=dict(fit019.__dict__);exec(compile(ast.Module(body=[node],type_ignores=[]),'baseline','exec'),ns)
  source=c.T19/'run/Is48_R5';features=dict(np.load(source/'prediction/FEATURES.npz'));base=c.read(source/'prediction/BASE.json');cfg=c.read(c.T19/'config.json');cfg.update(body_starts=1,fit_samples=100)
  cad=dict(np.load(source/next(iter(c.read(source/'CAD_INDEX.json').values()))));rays=np.c_[np.tile([0.,0.,10.],(10,1)),np.c_[np.linspace(-.1,.1,10),np.zeros(10),-np.ones(10)]];fit=dict(known=np.ones(10,bool),target=np.ones(10,bool),rays=rays,ring_depth=np.full(10,np.inf),views=[dict(cad=cad)])
  seen=[]
  def fake(fun,p,**kw):seen.append((p.copy(),fun(p).copy()));return types.SimpleNamespace(x=p,nfev=1,success=True,message='contract fixture')
  ns['least_squares']=fake;ns['old_fit'](features,base,fit,cfg);old_res=seen[-1][1].copy()
  with patch.object(fit019,'least_squares',fake):
   fit019.fit_body(features,base,fit,cfg);np.testing.assert_array_equal(seen[-1][1],old_res)
   fit019.fit_body(features,base,fit,cfg,extra_residual=lambda p,Q:np.array([11.,12.]));np.testing.assert_array_equal(seen[-1][1][-2:],[11.,12.])

class EvaluationGate(unittest.TestCase):
 def test_sparse_real_arc_is_not_an_evaluable_head_edge_score(self):
  import evaluate021 as e
  from unittest.mock import patch
  labels=np.zeros((12,12),np.uint8);f=dict(case='fixture',id='raw_0',role='HOLDOUT',K=np.eye(3),C=np.eye(4));v=dict(frame=f,labels=labels,ring=dict(z=np.full((12,12),np.inf)));m=dict(V=np.zeros((3,3)),F_solid=np.array([[0,1,2]]));arc=dict(uv=np.array([[5.,5.],[6.,5.],[7.,5.]]));render=dict(valid=np.zeros((12,12),bool),z=np.full((12,12),np.inf))
  with patch.object(e,'real_arcs',return_value=(arc,dict(real_arc_N=3))),patch.object(e,'ray_map',return_value=render):
   r=e.edge_metrics(m,[v],dict(rows=[]))['groups']['HOLDOUT'];self.assertEqual(r['arc_pixels_N'],0);self.assertNotEqual(r['status'],'EVALUABLE');self.assertTrue(np.isnan(r['absolute_mean_px']))
