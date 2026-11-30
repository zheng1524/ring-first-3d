"""Independent 010 FCL contact comparison before accepting a 012 sweep."""
from pathlib import Path
import sys

import numpy as np
import trimesh

T12=Path(__file__).resolve().parents[1]
T10=T12.parent/'TASK-V6-R1-MULTIVIEW-CONSENSUS-GROWTH-010/code'
if str(T10) not in sys.path:sys.path.insert(0,str(T10))
from audit_fcl010 import contacts,compare


def fcl_candidate(data,p1,body,mapping):
    rows=[]
    face_ids=np.asarray(mapping['new_material_face_ids'],int)
    for video,cad in data['video_cads'].items():
        manager=trimesh.collision.CollisionManager()
        manager.add_object('CAD',trimesh.Trimesh(cad['V'],cad['F'],process=False))
        baseline_collision,old=contacts(manager,p1)
        candidate_collision,new=contacts(manager,body)
        assessment=compare(p1,body,mapping,old,new)
        sweep=trimesh.Trimesh(body['V'],body['F_solid'][face_ids],process=False)
        sweep_collision,raw=manager.in_collision_single(sweep,return_data=True)
        if sweep_collision or raw:
            assessment['status']='HARD_FCL_CONTACT_CHANGE'
            assessment['reasons'].append('NEW_SWEEP_SUBMESH_FCL_COLLISION')
        assessment.update(video=video,baseline_collision=bool(baseline_collision),
                          candidate_collision=bool(candidate_collision),
                          sweep_collision=bool(sweep_collision),sweep_contacts_N=len(raw))
        rows.append(assessment)
    return dict(status='PASS' if all(x['status'].startswith('PASS') for x in rows)
                else 'HARD_FCL_CONTACT_CHANGE',per_video=rows)
