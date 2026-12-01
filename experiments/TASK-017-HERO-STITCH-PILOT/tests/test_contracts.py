import unittest
import importlib.util
from pathlib import Path
import numpy as np

CODE=Path(__file__).resolve().parents[1]/'code/common017.py'
class Contracts(unittest.TestCase):
    def setUp(self):
        self.assertTrue(CODE.exists(), 'TASK017 adapter not implemented')
        spec=importlib.util.spec_from_file_location('common017',CODE)
        self.m=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.m)
    def test_axial_preserves_native_ray(self):
        m=self.m;K=np.array([[20,0,2],[0,20,2],[0,0,1.]])
        uv=np.array([[0,0],[4,4],[1,3.]])
        X=m.unproject(uv,np.full(3,10.),K,np.eye(4))
        Y=m.apply_axial(X,np.eye(4),.8)
        out,z=m.project(Y,K,np.eye(4))
        np.testing.assert_allclose(out,uv,atol=1e-12);np.testing.assert_allclose(z,9.2)
    def test_mesh_hole_and_jump_not_bridged(self):
        m=self.m;z=np.full((5,5),10.);mask=np.ones((5,5),bool);mask[2,2]=False
        mesh=m.patch(z,mask,np.eye(3),np.eye(4))
        self.assertEqual(len(mesh['V']),24)
        self.assertFalse(np.any(np.all(mesh['uv'][mesh['F']]==[2,2],axis=2)))
        z[:,3:]+=2
        mesh=m.patch(z,mask,np.eye(3),np.eye(4))
        self.assertTrue(np.all(np.ptp(z[mask][mesh['F']],axis=1)<=.75))
    def test_private_and_holdout_guard(self):
        m=self.m
        loader=m.guarded_numpy_loader(lambda p:'READ',['/tmp/held.npz'],['/tmp/private017'])
        for p in ['/tmp/held.npz','/tmp/private017/target.npz']:
            with self.assertRaises(ValueError):loader(p)
        with self.assertRaises(ValueError):m.require_fit_role({'role':'HOLDOUT','id':'test'})
        self.assertEqual(loader('/tmp/fit.npz'),'READ')
    def test_merge_keeps_unique_and_counts_once(self):
        m=self.m
        a=dict(V=np.array([[0,0,5],[1,0,5],[0,1,5.]]),F=np.array([[0,1,2]]),uv=np.array([[0,0],[1,0],[0,1]]))
        b=dict(V=np.r_[a['V'],a['V']+[2,0,0]],F=np.array([[0,1,2],[3,4,5]]),uv=np.zeros((6,2)))
        r=m.merge(a,b,np.array([False,True]))
        self.assertEqual(len(r['F']),2)
        np.testing.assert_array_equal(r['face_source'],[0,1])
        self.assertAlmostEqual(m.area(r),1.)
