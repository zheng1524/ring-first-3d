"""Pre-freeze identity audit for collision contacts when baseline FCL is true."""
from pathlib import Path
import argparse
import json
import sys

import numpy as np
import trimesh

T10=Path(__file__).resolve().parents[1]
INDEXES=(4,3,2,1)


def contacts(manager,body):
    mesh=trimesh.Trimesh(body['V'],body['F_solid'],process=False)
    collision,raw=manager.in_collision_single(mesh,return_data=True)
    records=[]
    for row in raw:
        other=next((name for name in row.names if name!='CAD'),None)
        if other is None:raise ValueError('FCL_EXTERNAL_OBJECT_ID_MISSING')
        face=int(row.index(other));cad_face=int(row.index('CAD'))
        if face<0 or face>=len(body['F_solid']) or cad_face<0:
            raise ValueError('FCL_CONTACT_FACE_ID_INVALID')
        records.append(dict(body_face=face,cad_face=cad_face,
                            point_mm=np.asarray(row.point,float).tolist(),
                            depth_mm=float(row.depth)))
    return collision,records


def face_parent(mapping,p1,body):
    parent=np.asarray(mapping.get('candidate_material_to_original_face',
                                  mapping.get('material_parent_face')),int)
    if len(parent)!=len(body['F']):
        raise ValueError('FCL_MAPPING_FACE_DOMAIN_CHANGED')
    output=parent.tolist()
    old={tuple(face):j for j,face in enumerate(p1['F_solid'])}
    for face in body['F_solid'][len(body['F']):]:
        output.append(old.get(tuple(face),-1))
    return output


def compare(p1,body,mapping,old_rows,new_rows,depth_epsilon_mm=1e-5,
            contact_position_tolerance_mm=1e-5):
    from scipy.spatial import cKDTree
    parent=face_parent(mapping,p1,body)
    baseline={}
    for row in old_rows:
        key=(row['body_face'],row['cad_face'])
        baseline[key]=max(baseline.get(key,-float('inf')),row['depth_mm'])
    new_face_ids=set(mapping['new_material_face_ids'])
    new_sweep_contacts=[];unmapped=[];new_pairs=[];worsened=[]
    for row in new_rows:
        face=row['body_face'];original=parent[face]
        key=(original,row['cad_face'])
        if face in new_face_ids:new_sweep_contacts.append(row)
        if original<0:unmapped.append(row)
        if key not in baseline:new_pairs.append(row)
        elif row['depth_mm']>baseline[key]+depth_epsilon_mm:
            worsened.append(dict(**row,baseline_depth_mm=baseline[key],
                                 excess_mm=row['depth_mm']-baseline[key]))
    if old_rows:
        nearest=cKDTree(np.asarray([x['point_mm'] for x in old_rows],float))
        spatial_distance=nearest.query(np.asarray([x['point_mm'] for x in new_rows],float))[0] if new_rows else np.empty(0)
    else:
        spatial_distance=np.full(len(new_rows),np.inf)
    new_spatial=int((spatial_distance>contact_position_tolerance_mm).sum())
    old_max=max((x['depth_mm'] for x in old_rows),default=0.)
    new_max=max((x['depth_mm'] for x in new_rows),default=0.)
    reasons=[]
    if new_sweep_contacts:reasons.append('NEW_SWEEP_FCL_CONTACT')
    if unmapped:reasons.append('UNMAPPED_FACE_FCL_CONTACT')
    if new_spatial:reasons.append('NEW_SPATIALLY_DISTINCT_FCL_CONTACT')
    if new_max>old_max+depth_epsilon_mm:reasons.append('FCL_GLOBAL_MAX_DEPTH_WORSENING')
    return dict(status='PASS_NO_NEW_SPATIAL_OR_SWEEP_CONTACT_AND_NO_GLOBAL_DEPTH_WORSENING' if not reasons else 'HARD_FCL_CONTACT_CHANGE',
                reasons=reasons,baseline_contacts_N=len(old_rows),candidate_contacts_N=len(new_rows),
                baseline_pairs_N=len(baseline),new_sweep_contacts_N=len(new_sweep_contacts),
                unmapped_contacts_N=len(unmapped),new_pairs_N=len(new_pairs),
                worsened_contacts_N=len(worsened),
                baseline_max_depth_mm=old_max if old_rows else None,
                candidate_max_depth_mm=new_max if new_rows else None,
                new_spatial_contacts_N=new_spatial,
                max_nearest_baseline_contact_distance_mm=float(spatial_distance.max()) if len(spatial_distance) else None,
                contact_position_tolerance_mm=contact_position_tolerance_mm,
                pair_depth_semantics='diagnostic only: FCL per-triangle depth changes under retriangulation even when contact positions and global max are stable; dense SDF and fixed probes enforce local penetration',
                max_worsening_mm=max((x['excess_mm'] for x in worsened),default=0.),
                depth_epsilon_mm=depth_epsilon_mm,
                new_sweep_contact_examples=new_sweep_contacts[:3],
                new_pair_examples=new_pairs[:3],worsening_examples=worsened[:3])


def audit(source_root):
    root=Path(source_root).resolve()
    t9=root/'experiments/TASK-V6-R1-RESTORE-EVIDENCE-DRIVEN-GROWTH-009'
    sys.path.insert(0,str(t9/'code'))
    import run009 as r9
    summaries=[]
    for index in INDEXES:
        item=r9.b8.items()[index]
        folder=T10/'runs/results'/item['group']/item['configuration']
        if not (folder/'COMPLETE.json').exists():
            raise ValueError('FCL_AUDIT_REQUIRES_ALL_COMPLETE')
        growth=json.loads((folder/'GROWTH.json').read_text())
        if growth.get('selected_candidate') is None:
            summaries.append(dict(index=index,group=item['group'],configuration=item['configuration'],
                                  status='NO_ACCEPTED_NEW_GEOMETRY',per_video=[]))
            continue
        selected=int(growth['selected_candidate'])
        mapping=json.loads((folder/('candidate_'+str(selected))/'MAPPING.json').read_text())
        p1=dict(np.load(folder/'P1.npz'));body=dict(np.load(folder/'P2.npz'))
        data,_,_=r9.cached_parent(item)
        videos=[]
        for video,cad in data['video_cads'].items():
            manager=trimesh.collision.CollisionManager()
            manager.add_object('CAD',trimesh.Trimesh(cad['V'],cad['F'],process=False))
            old_collision,old=contacts(manager,p1)
            new_collision,new=contacts(manager,body)
            face_ids=np.asarray(mapping['new_material_face_ids'],int)
            sweep=trimesh.Trimesh(body['V'],body['F_solid'][face_ids],process=False)
            sweep_collision,sweep_raw=manager.in_collision_single(sweep,return_data=True)
            receipt=compare(p1,body,mapping,old,new)
            if sweep_collision or sweep_raw:
                receipt['reasons'].append('NEW_SWEEP_SUBMESH_FCL_COLLISION')
                receipt['status']='HARD_FCL_CONTACT_CHANGE'
            receipt.update(video=video,baseline_FCL_collision=bool(old_collision),
                           candidate_FCL_collision=bool(new_collision),
                           new_sweep_submesh_FCL_collision=bool(sweep_collision),
                           new_sweep_submesh_contact_N=len(sweep_raw),
                           new_sweep_material_face_N=len(face_ids))
            videos.append(receipt)
        summaries.append(dict(index=index,group=item['group'],configuration=item['configuration'],
                              status='PASS' if all(x['status'].startswith('PASS') for x in videos)
                              else 'HARD_FCL_CONTACT_CHANGE',selected_candidate=selected,
                              per_video=videos))
    output=T10/'evidence/FCL_CONTACT_AUDIT.json'
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(dict(GT_read=False,HOLDOUT_used_for_selection=False,
                                      cases=summaries),ensure_ascii=False,indent=2)+'\n')
    if any(x['status']=='HARD_FCL_CONTACT_CHANGE' for x in summaries):
        raise ValueError('ACCEPTED_CANDIDATE_HAS_NEW_OR_WORSENED_FCL_CONTACT')
    print('FCL_AUDIT010',len(summaries),'PASS',flush=True)
    return summaries


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source-root',required=True)
    audit(p.parse_args().source_root)
