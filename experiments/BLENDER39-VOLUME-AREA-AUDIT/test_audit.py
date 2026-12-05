import math
import unittest
import numpy as np
import audit_math as m

class GeometryTest(unittest.TestCase):
    def setUp(self):
        self.v = np.array([[0,0,0],[1,0,0],[0,1,0],[0,0,1]], float)
        self.f = np.array([[0,2,1],[0,1,3],[0,3,2],[1,2,3]])
    def test_scaled_translated_tetrahedron(self):
        r=m.mesh_metrics(self.v*2+[123,456,789],self.f)
        self.assertAlmostEqual(r['V_GT_mm3'],8/6)
        self.assertAlmostEqual(r['S_GT_mm2'],2*(3+math.sqrt(3)))
        self.assertEqual(r['H_GT_mm'],2)
        self.assertEqual(r['volume_status'],'VALID_CLOSED_ORIENTED')
    def test_open_mesh_rejected_for_volume_area_kept(self):
        r=m.mesh_metrics(self.v,self.f[:-1])
        self.assertTrue(math.isnan(r['V_GT_mm3']))
        self.assertEqual(r['boundary_edges'],3)
        self.assertAlmostEqual(r['S_GT_mm2'],1.5)
    def test_reversed_orientation_recorded_not_silently_fixed(self):
        r=m.mesh_metrics(self.v,self.f[:,::-1])
        self.assertLess(r['signed_volume_mm3'],0)
        self.assertTrue(math.isnan(r['V_GT_mm3']))
    def test_zero_area_faces_do_not_change_closed_oriented_integral(self):
        # Split one tetrahedron face with an additional collinear boundary point.
        v=np.vstack([self.v,[.5,0,0]])
        f=np.array([[0,2,1],[0,1,4],[0,4,3],[4,1,3],[0,3,2],[1,2,3]])
        r=m.mesh_metrics(v,f)
        self.assertEqual(r['degenerate_faces'],1)
        self.assertEqual(r['volume_status'],'VALID_CLOSED_ORIENTED')
        self.assertAlmostEqual(r['V_GT_mm3'],1/6)

class StatisticsTest(unittest.TestCase):
    def rows(self):
        return [dict(group=str(i),design_id=str(i//2),D=2+i/3,H=1+i/4,S=(2+i/3)**2*math.exp(.4+.7*math.log((1+i/4)/(2+i/3)))) for i in range(8)]
    def test_leave_design_out_and_oracle_shared_coefficients(self):
        rows=self.rows(); a,b,ids=m.fit_fold(rows,'1')
        self.assertNotIn('1',ids)
        self.assertAlmostEqual(a,.4)
        self.assertAlmostEqual(b,.7)
        changed=[dict(r,S=1e12) if r['design_id']=='1' else r for r in rows]
        self.assertEqual(m.fit_fold(changed,'1'),(a,b,ids))
    def test_replication_does_not_reweight_design(self):
        rows=self.rows(); rep=rows+[dict(r) for r in rows if r['design_id']=='0']*7
        np.testing.assert_allclose(m.fit_fold(rows,'3')[:2],m.fit_fold(rep,'3')[:2],rtol=1e-10)
        self.assertAlmostEqual(m.fit_intercept(rows,'3'),m.fit_intercept(rep,'3'))
    def test_hierarchical_mae_and_median(self):
        r=m.summarize([1.,3.,10.],[10.,30.,50.],['a','a','b'])
        self.assertEqual(r['design_MAE'],6.)
        self.assertEqual(r['design_MedAPE_pct'],35.)
        self.assertAlmostEqual(r['group_MAE'],14/3)
        self.assertEqual(r['group_MedAPE_pct'],30.)

if __name__=='__main__': unittest.main()
