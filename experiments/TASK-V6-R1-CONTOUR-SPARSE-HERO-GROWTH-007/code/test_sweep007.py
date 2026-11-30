import numpy as np
import torch
import trimesh


def sphere():
    m=trimesh.creation.icosphere(subdivisions=1,radius=2.)
    return dict(V=np.asarray(m.vertices),F=np.asarray(m.faces),F_solid=np.asarray(m.faces),inferred_base_faces=np.zeros(len(m.faces),bool),boundary_vertex=np.zeros(len(m.vertices),bool))


def test_historical_spline_adds_connected_multiface_patch():
    from sweep007 import make_sweep,one_ring_patch
    body=sphere();seed=int(np.argmax(body['V'][:,2]));patch=one_ring_patch(body,seed)
    assert len(patch)>1
    model=make_sweep(body,patch,np.array([0.,0.,1.]),1.3)
    q,info=model.generate(torch.tensor(body['V'],dtype=torch.float64));out=model.body(q.detach().numpy(),body)
    mesh=trimesh.Trimesh(out['V'],out['F_solid'],process=False)
    assert model.control.shape==(5,3) and model.radii.shape==(5,2)
    assert len(q)==len(body['V'])+241
    assert mesh.is_watertight and mesh.is_winding_consistent
    assert len(mesh.split(only_watertight=False))==1
    assert np.array_equal(q.detach().numpy()[:len(body['V'])],body['V'])
    assert float(torch.linalg.vector_norm(info['centerline'][-1]-info['centerline'][0]))>1.


def test_spline_centerline_and_two_axes_receive_gradients():
    from sweep007 import make_sweep,one_ring_patch
    body=sphere();seed=int(np.argmax(body['V'][:,2]));model=make_sweep(body,one_ring_patch(body,seed),np.array([0.,0.,1.]),1.)
    q,info=model.generate(torch.tensor(body['V'],dtype=torch.float64));loss=(q[len(body['V']):,0]**2+2*q[len(body['V']):,1]**2+.1*q[len(body['V']):,2]**2).sum();loss.backward()
    assert torch.isfinite(model.control.grad).all() and torch.linalg.vector_norm(model.control.grad)>0
    assert torch.isfinite(model.radii.grad).all() and (model.radii.grad.abs().sum(0)>0).all()


def test_mapping_retains_all_nonpatch_triangles():
    from sweep007 import make_sweep,one_ring_patch,mapping_for
    body=sphere();seed=int(np.argmax(body['V'][:,2]));patch=one_ring_patch(body,seed);model=make_sweep(body,patch,[0,0,1],1.)
    q,_=model.generate(torch.tensor(body['V'],dtype=torch.float64));out=model.body(q.detach().numpy(),body);mapping=mapping_for(model,body,out)
    p=mapping['material_parent_face'];kept=p>=0
    assert np.array_equal(out['F'][kept],body['F'][p[kept]])
    assert np.array_equal(np.sort(p[kept]),np.setdiff1d(np.arange(len(body['F'])),patch))
    assert (out['F'][~kept]>=len(body['V'])).any()


def test_attachment_refuses_base_root():
    from sweep007 import one_ring_patch
    import pytest
    body=sphere();body['boundary_vertex'][0]=True
    with pytest.raises(ValueError,match='BASE_ATTACHMENT'):
        one_ring_patch(body,0)


def test_multiview_seed_solver_recovers_metric_displacement_and_ignores_held():
    from sweep007 import fit_seed_displacement
    delta=np.array([.2,-.3,1.1]);Js=[np.array([[1.,0,0],[0,1,0]]),np.array([[1.,0,.4],[0,1,.2]]),np.array([[1.,0,-.4],[0,1,-.2]])]
    rows=[dict(J=J,residual=J@delta,view=str(i),role='FIT',direction=np.array([np.sin(i*.3),0,np.cos(i*.3)]))for i,J in enumerate(Js)]
    rows.append(dict(J=Js[0],residual=np.array([1000.,1000.]),view='held',role='HOLDOUT',direction=np.array([1.,0,0])))
    d,info=fit_seed_displacement(rows)
    assert np.allclose(d,delta,atol=1e-8)
    assert info['fit_views_N']==3 and info['max_direction_angle_deg']>10
    assert info['residual_inconsistency']<1e-8


def test_low_parallax_seed_is_rejected_honestly():
    from sweep007 import fit_seed_displacement
    import pytest
    J=np.array([[1.,0,0],[0,1,0]])
    rows=[dict(J=J,residual=np.array([1.,2.]),view=str(i),role='FIT',direction=np.array([0.,0,1.]))for i in range(3)]
    with pytest.raises(ValueError,match='UNDERCONSTRAINED'):
        fit_seed_displacement(rows)


def test_sweep_optimizer_really_changes_parameters_and_keeps_old_body(tmp_path):
    from sweep007 import optimize_sweep,one_ring_patch
    body=sphere();seed=int(np.argmax(body['V'][:,2]));record=dict(patch=one_ring_patch(body,seed),delta_mm=np.array([0.,0.,1.2]),length_mm=1.2)
    def loss(q):
        return ((q[len(body['V']):,2]-3.8)**2).mean()+.1*(q[len(body['V']):,0]**2).mean()
    proposals,info=optimize_sweep(body,record,loss,tmp_path)
    assert info['steps']==12
    assert info['parameter_max_change']>0
    assert len(proposals)==5
    for p in proposals:
        assert np.array_equal(p['body']['V'][:len(body['V'])],body['V'])
        assert p['sweep_info']['centerline'].shape==(16,3)
        assert p['sweep_info']['axes'].shape==(16,2)


def test_003_body_without_boundary_field_derives_it_from_cap():
    from sweep007 import one_ring_patch,normalize_body
    body=sphere();del body['boundary_vertex'];normalized=normalize_body(body)
    assert not normalized['boundary_vertex'].any()
    assert np.array_equal(normalized['V'],body['V'])
    assert len(one_ring_patch(body,0))>1
