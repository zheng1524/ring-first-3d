import numpy as np
import pytest
import trimesh

from model012 import generate_candidate
from sweep007 import one_ring_patch


def sphere():
    mesh=trimesh.creation.icosphere(subdivisions=1,radius=2.)
    return dict(V=np.asarray(mesh.vertices),F=np.asarray(mesh.faces),
                F_solid=np.asarray(mesh.faces),inferred_base_faces=np.zeros(len(mesh.faces),bool),
                boundary_vertex=np.zeros(len(mesh.vertices),bool))


def test_real_bspline_mesh_changes_when_middle_axes_and_bend_change():
    parent=sphere();patch=one_ring_patch(parent,int(np.argmax(parent['V'][:,2])))
    root=dict(patch=patch,direction=[0.,0.,1.])
    base=dict(length_mm=2.,yaw_deg=0.,pitch_deg=0.,bend_mm=0.,
              axes_mm=[[.5,.6],[.5,.6],[.4,.5]])
    first,receipt,model=generate_candidate(parent,root,base)
    changed=dict(base,bend_mm=.25,axes_mm=[[.5,.6],[.9,.7],[.4,.5]])
    second,other,_=generate_candidate(parent,root,changed)
    assert model.__class__.__name__=='BSplineSweep'
    assert model.radii.shape==(5,2)
    assert len(first['V'])>len(parent['V'])
    assert np.array_equal(first['V'][:len(parent['V'])],parent['V'])
    assert not np.allclose(first['V'][len(parent['V']):],second['V'][len(parent['V']):])
    assert other['section_semiaxes_mm']['middle'][0]>receipt['section_semiaxes_mm']['middle'][0]
    assert receipt['shared_original_rim_ids_N']>=3


def test_inferred_base_patch_is_rejected_before_generation():
    parent=sphere();patch=one_ring_patch(parent,int(np.argmax(parent['V'][:,2])))
    parent['inferred_base_faces'][patch[0]]=True
    with pytest.raises(ValueError,match='INFERRED_BASE_PATCH'):
        generate_candidate(parent,dict(patch=patch,direction=[0,0,1]),
                           dict(length_mm=2.,yaw_deg=0.,pitch_deg=0.,bend_mm=0.,
                                axes_mm=[[.5,.5],[.5,.5],[.5,.5]]))
