import numpy as np
import trimesh

def test_convex_mesh_contacts_keep_original_triangle_ids():
    from fcl014 import TriangleContactManager
    mesh=trimesh.creation.box(extents=[2,2,2]);cad=trimesh.creation.box(extents=[1,1,1]);cad.apply_translation([1,0,0])
    manager=TriangleContactManager();manager.add_object('CAD',cad)
    collided,contacts=manager.in_collision_single(mesh,return_data=True)
    assert collided and contacts
    for c in contacts:
        other=next(n for n in c.names if n!='CAD')
        assert 0<=c.index(other)<len(mesh.faces)
        assert 0<=c.index('CAD')<len(cad.faces)
