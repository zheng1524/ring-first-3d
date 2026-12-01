"""Preserve original triangle identity: no automatic FCL Convex conversion."""
import trimesh
_BASE_MANAGER=trimesh.collision.CollisionManager
class TriangleContactManager(_BASE_MANAGER):
    def _get_fcl_obj(self,mesh):
        return trimesh.collision.mesh_to_BVH(mesh)

def checked_fcl(fit,p1,body,mapping,arm):
    from audit012 import fcl_candidate,contacts,compare
    if arm!='BODY':
        # Existing 012 gate unchanged; its manager factory is scoped to triangle BVH.
        old=trimesh.collision.CollisionManager
        try:
            trimesh.collision.CollisionManager=TriangleContactManager
            result=fcl_candidate(fit,p1,body,mapping)
        finally:trimesh.collision.CollisionManager=old
    else:
        mapping=dict(mapping,candidate_material_to_original_face=list(range(len(p1['F']))));rows=[]
        for video,cad in fit['video_cads'].items():
            manager=TriangleContactManager();manager.add_object('CAD',trimesh.Trimesh(cad['V'],cad['F'],process=False))
            _,before=contacts(manager,p1);_,after=contacts(manager,body);r=compare(p1,body,mapping,before,after);r['video']=video;rows.append(r)
        result=dict(status='PASS' if all(r['status'].startswith('PASS') for r in rows) else 'HARD_FCL_CONTACT_CHANGE',per_video=rows)
    result['representation']='EXACT_ORIGINAL_TRIANGLE_BVH_BOTH_P1_AND_CANDIDATE'
    return result
