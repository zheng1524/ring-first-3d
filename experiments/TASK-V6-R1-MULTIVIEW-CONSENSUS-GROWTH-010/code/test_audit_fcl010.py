import unittest
import numpy as np

from audit_fcl010 import compare


class FCLContactAudit010(unittest.TestCase):
    def setUp(self):
        self.p1=dict(V=np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.],[0.,0.,1.]]),
                     F=np.array([[0,1,2]]),F_solid=np.array([[0,1,2]]))
        self.body=dict(V=self.p1['V'],F=np.array([[0,1,2],[1,2,3]]),
                       F_solid=np.array([[0,1,2],[1,2,3]]))
        self.mapping=dict(candidate_material_to_original_face=[0,-1],
                          new_material_face_ids=[1])
        self.baseline=[dict(body_face=0,cad_face=4,point_mm=[0.,0.,0.],depth_mm=.1)]

    def test_retriangulation_pair_churn_at_same_location_is_diagnostic(self):
        changed=[dict(body_face=0,cad_face=5,point_mm=[1e-7,0.,0.],depth_mm=.100000001)]
        result=compare(self.p1,self.body,self.mapping,self.baseline,changed)
        self.assertEqual(result['status'],'PASS_NO_NEW_SPATIAL_OR_SWEEP_CONTACT_AND_NO_GLOBAL_DEPTH_WORSENING')
        self.assertEqual(result['new_pairs_N'],1)
        self.assertEqual(result['new_spatial_contacts_N'],0)

    def test_new_sweep_contact_is_hard_even_on_existing_spatial_region(self):
        changed=[dict(body_face=1,cad_face=4,point_mm=[0.,0.,0.],depth_mm=.1)]
        result=compare(self.p1,self.body,self.mapping,self.baseline,changed)
        self.assertEqual(result['status'],'HARD_FCL_CONTACT_CHANGE')
        self.assertIn('NEW_SWEEP_FCL_CONTACT',result['reasons'])

    def test_new_contact_location_is_hard(self):
        changed=[dict(body_face=0,cad_face=4,point_mm=[.01,0.,0.],depth_mm=.1)]
        result=compare(self.p1,self.body,self.mapping,self.baseline,changed)
        self.assertIn('NEW_SPATIALLY_DISTINCT_FCL_CONTACT',result['reasons'])


if __name__=='__main__':unittest.main()
