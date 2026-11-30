import numpy as np

def test_full_mesh_axial_field_preserves_pixels_and_faces():
 from posthero007 import apply_mesh_field
 from context005 import project
 C=np.eye(4);C[:3,3]=[1.,2.,3.]
 K=np.array([[490.,0.,319.5],[0.,479.11111111,175.5],[0.,0.,1.]])
 V=np.array([[0.,0.,5.],[1.,0.,5.],[0.,1.,5.],[9.,9.,9.]])+C[:3,3];F=np.array([[0,1,2]])
 uv,z=project(V[:3],K,C)
 pars=dict(center=uv.mean(0).tolist(),scale=[300.,300.],centers=[[0.,0.]],scalar_mm=.05,coefficients_mm=[.1],status='REGULARIZED_PATCH')
 out,info=apply_mesh_field(V,F,C,K,pars)
 uv1,z1=project(out[:3],K,C)
 assert np.max(abs(uv1-uv))<1e-10
 assert np.allclose(z1-z,.15)
 assert np.array_equal(out[3],V[3])
 assert info['used_vertex_N']==3 and info['normal_flip_N']==0
 assert info['max_axial_shift_mm']<=.2

def test_insufficient_field_is_exact_identity():
 from posthero007 import apply_mesh_field
 V=np.array([[0.,0.,4.],[1.,0.,4.],[0.,1.,4.]]);F=np.array([[0,1,2]])
 out,info=apply_mesh_field(V,F,np.eye(4),np.eye(3),dict(status='INSUFFICIENT'))
 assert np.array_equal(out,V)
 assert info['moved_vertex_N']==0
