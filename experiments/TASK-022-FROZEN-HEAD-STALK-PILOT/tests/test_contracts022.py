import unittest,sys,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT/'experiments/TASK-019-FROZEN-HERO-SOLID-FIT/code'),str(Path(__file__).resolve().parents[1]/'code')]

class Geometry(unittest.TestCase):
 def test_full_surface_mask_keeps_embedded_wall(self):
  import solid019 as s,connections019 as c
  P=np.c_[np.linspace(-.4,.4,20),np.sin(np.arange(20))*.01,np.zeros(20)];features=dict(P=P,head=np.ones(20,bool),area_weight=np.ones(20)*.1);body=s.ellipsoid_mesh(np.r_[np.zeros(6),np.zeros(3)],np.eye(3),None);cfg=dict(contain_tolerance_mm=.15,tube_min_area_mm2=.3,tube_min_aspect=1.5)
  self.assertEqual(len(c.wall_clusters(features,body,cfg)[0]),0)
  groups,_=c.wall_clusters(features,body,cfg,candidate_mask=np.ones(20,bool));self.assertEqual(len(groups),1);self.assertEqual(len(groups[0]['ids']),20)
 def test_ellipse_frame_axis_is_preserved_in_sweep(self):
  import solid019 as s
  controls=np.c_[np.zeros((5,2)),np.linspace(0,3,5)];m=s.sweep_mesh(controls,np.tile([.5,1.],(5,1)),initial_axis=np.array([0.,1.,0.]));ring=m['V'][:32];self.assertAlmostEqual(np.ptp(ring[:,1]),1.,places=6);self.assertAlmostEqual(np.ptp(ring[:,0]),2.,places=6);self.assertEqual(s.self_intersections(m),0)
 def test_half_visible_ellipse_center_and_width_from_normals(self):
  import connections019 as c
  a=np.array([1.4,.7]);center=np.array([.3,-.2]);t=np.linspace(.1,np.pi-.1,60);xy=center+np.c_[np.cos(t),np.sin(t)]*a;n=(xy-center)/(a*a);n/=np.linalg.norm(n,axis=1,keepdims=True);r=c.fit_wall_section(xy,n)
  np.testing.assert_allclose(r['center'],center,atol=.03);np.testing.assert_allclose(sorted(r['axes']),sorted(a),atol=.03)
 def test_embedded_straight_sweep_union_is_not_two_shells(self):
  import solid019 as s
  body=s.ellipsoid_mesh(np.r_[np.zeros(6),np.zeros(3)],np.eye(3),None);controls=np.c_[np.zeros((5,2)),np.linspace(.4,2.,5)];tube=s.sweep_mesh(controls,np.tile([.3,.2],(5,1)),initial_axis=np.array([1.,0.,0.]))
  with tempfile.TemporaryDirectory() as td:result=s.exact_union(body,tube,Path(td)/'union')
  checks=s.mesh_checks(result);self.assertTrue(checks['watertight']);self.assertEqual(checks['components_N'],1);self.assertEqual(s.intersection_audit(result)['intersections'],0)
 def test_intersection_adjudicator_still_detects_crossing_and_coplanar_overlap(self):
  import solid019 as s
  A=np.array([[0.,0,0],[2.,0,0],[0.,2,0]]);B=np.array([[.5,.5,-1],[.5,.5,1],[1.5,.5,0]]);F=np.array([[0,1,2],[3,4,5]])
  self.assertGreater(s.intersection_audit(dict(V=np.r_[A,B],F=F))['intersections'],0)
  B=np.array([[.3,.3,0],[.7,.3,0],[.3,.7,0]]);self.assertGreater(s.intersection_audit(dict(V=np.r_[A,B],F=F))['intersections'],0)

class Visibility(unittest.TestCase):
 def test_ray_accounting_is_mutually_exclusive(self):
  from evidence022 import visibility_partition
  t=np.ones((1,6))*2;b=np.array([[1,3,np.inf,np.inf,np.inf,np.inf]]);r=np.array([[np.inf,np.inf,np.inf,np.inf,1,np.inf]]);labels=np.array([[1,1,1,0,1,2]]);unknown=labels==2
  m=visibility_partition(t,b,r,labels,unknown);total=sum(v.astype(int) for v in m.values());np.testing.assert_array_equal(total,np.ones((1,6)));self.assertEqual(m['new_foreground'].sum(),1);self.assertEqual(m['existing_head_occluded'].sum(),1);self.assertEqual(m['background'].sum(),1)
