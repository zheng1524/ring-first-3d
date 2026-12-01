import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'code'))
from connect_prior022 import extend_to_head
from common022 import *
class ConnectionPrior(unittest.TestCase):
 def test_extension_preserves_observed_tube_and_closes_gap(self):
  sphere=trimesh.creation.icosphere(subdivisions=2);body=dict(V=np.array(sphere.vertices),F=np.array(sphere.faces),F_solid=np.array(sphere.faces));tube=sweep_mesh(np.c_[np.zeros(5),np.zeros(5),np.linspace(3,5,5)],np.full((5,2),.3));new,kind,r=extend_to_head(body,tube,np.full(len(tube['F_solid']),2));np.testing.assert_array_equal(new['V'][:len(tube['V'])],tube['V']);self.assertTrue(mesh_checks(new)['watertight']);self.assertEqual(intersection_audit(new)['intersections'],0);self.assertAlmostEqual(r['centerline_ray_hit_mm'],2.,places=4);self.assertTrue((kind[-32:]==3).all());self.assertLess(signed_distance(body,new['centerline'][:1])[0],0)
if __name__=='__main__':unittest.main()
