import math
import unittest
import numpy as np
from audit_math import mesh_metrics
from ellipsoid_visuals import ellipsoid_mesh, display_translation, select_height

class EllipsoidVisualizationTest(unittest.TestCase):
    def test_full_axis_lengths_volume_and_bottom(self):
        v,f=ellipsoid_mesh(10.,4.)
        np.testing.assert_allclose(np.ptp(v,axis=0),[10,10,4],atol=1e-12)
        self.assertAlmostEqual(v[:,2].min(),0.)
        result=mesh_metrics(v,f)
        self.assertEqual(result['volume_status'],'VALID_CLOSED_ORIENTED')
        self.assertLess(abs(result['V_GT_mm3']/(math.pi*100*4/6)-1),.003)

    def test_d_only_height_reproduces_frozen_volume(self):
        row=dict(D_mm='8',H_HERO_mm='3',H_GT_mm='2')
        self.assertEqual(select_height(row,'D_only'),4)
        self.assertEqual(select_height(row,'HERO'),3)
        self.assertEqual(select_height(row,'GT_height'),2)
        self.assertAlmostEqual(math.pi*8**2*select_height(row,'D_only')/6,math.pi*8**3/12)
        row['H_HERO_mm']='nan'
        self.assertTrue(math.isnan(select_height(row,'HERO')))

    def test_display_alignment_is_translation_only(self):
        v=np.array([[2,3,8],[7,3,8],[2,9,8],[2,3,12]],float);original=v.copy()
        shown,offset=display_translation(v)
        np.testing.assert_array_equal(v,original)
        np.testing.assert_allclose(shown+offset,v)
        np.testing.assert_allclose(np.ptp(shown,axis=0),[5,6,4])
        self.assertEqual(shown[:,2].min(),0)
        np.testing.assert_allclose((shown.min(axis=0)+shown.max(axis=0))[:2],[0,0])

if __name__=='__main__':unittest.main()
