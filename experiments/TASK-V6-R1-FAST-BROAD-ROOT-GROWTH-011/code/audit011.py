"""Reconstruct selected shared-rim identity and independently audit FCL contacts."""
from pathlib import Path
import argparse
import json
import sys

import numpy as np
import trimesh

from run011 import T11,init_source,source,model_for,select_for_b,save,sha
from search010 import describe
from sweep007 import mapping_for

T10_CODE=T11.parent/'TASK-V6-R1-MULTIVIEW-CONSENSUS-GROWTH-010/code'
if str(T10_CODE) not in sys.path:
    sys.path.insert(0,str(T10_CODE))
from audit_fcl010 import contacts,compare

INDEXES=(3,4,2,1)


def audit(source_root):
    env=init_source(source_root)
    rows=[]
    for index in INDEXES:
        item,data,_,_,p1,_,_=source(index,env)
        folder=T11/'runs/results'/item['group']/item['configuration']
        result=json.loads((folder/'RESULT.json').read_text())
        if sha(folder/'P2.npz')!=result['P2_sha256']:
            raise ValueError('011_RESULT_P2_HASH_CHANGED')
        if result['status']!='ACCEPTED_CONNECTED_GROWTH':
            rows.append(dict(index=index,status='NO_ACCEPTED_NEW_GEOMETRY',per_video=[]))
            continue
        roots=json.loads((folder/'ROOTS.json').read_text())['roots']
        a=json.loads((folder/'A_CANDIDATES.json').read_text())['candidates']
        b=json.loads((folder/'B_PROGRESS.json').read_text())['candidates']
        selected=select_for_b([x for x in a+b if x.get('score',-1e9)>-1e8])
        number=int(json.loads((folder/'GROWTH.json').read_text())['selected_candidate'])
        row=selected[number]
        final_receipt=json.loads((folder/('final_candidate_'+str(number))/'RESULT.json').read_text())
        if final_receipt['topology']['Boolean_calls_N']:
            raise ValueError('011_BOOLEAN_MAPPING_REQUIRES_EXPLICIT_RECONSTRUCTION')
        model=model_for(p1,roots[row['root']],row)
        _,body,_=describe(model,p1)
        p2=dict(np.load(folder/'P2.npz'))
        if any(not np.array_equal(body[key],p2[key]) for key in ('V','F','F_solid')):
            raise ValueError('011_SELECTED_MODEL_NOT_FROZEN_P2')
        mapping=mapping_for(model,p1,body)
        mapping_file=folder/('final_candidate_'+str(number))/'MAPPING.json'
        save(mapping_file,mapping)
        videos=[]
        for video,cad in data['video_cads'].items():
            manager=trimesh.collision.CollisionManager()
            manager.add_object('CAD',trimesh.Trimesh(cad['V'],cad['F'],process=False))
            old_collision,old=contacts(manager,p1)
            new_collision,new=contacts(manager,p2)
            assessment=compare(p1,p2,mapping,old,new)
            face_ids=np.asarray(mapping['new_material_face_ids'],int)
            sweep=trimesh.Trimesh(p2['V'],p2['F_solid'][face_ids],process=False)
            sweep_collision,raw=manager.in_collision_single(sweep,return_data=True)
            if sweep_collision or raw:
                assessment['status']='HARD_FCL_CONTACT_CHANGE'
                assessment['reasons'].append('NEW_SWEEP_SUBMESH_FCL_COLLISION')
            assessment.update(video=video,baseline_collision=bool(old_collision),
                              candidate_collision=bool(new_collision),
                              sweep_collision=bool(sweep_collision),
                              sweep_contacts_N=len(raw))
            videos.append(assessment)
        status='PASS' if all(v['status'].startswith('PASS') for v in videos) else 'HARD_FCL_CONTACT_CHANGE'
        rows.append(dict(index=index,status=status,selected_candidate=number,
                         selected_mapping_sha256=sha(mapping_file),per_video=videos))
    receipt=dict(status='PASS' if all(x['status']!='HARD_FCL_CONTACT_CHANGE' for x in rows)
                 else 'HARD_FCL_CONTACT_CHANGE',cases=rows,GT_read=False,
                 HOLDOUT_used_for_selection=False)
    save(T11/'evidence/FCL_CONTACT_AUDIT.json',receipt)
    if receipt['status']!='PASS':
        raise ValueError('011_ACCEPTED_FCL_AUDIT_FAILED')
    print('011_FCL_AUDIT_PASS',len(rows),flush=True)
    return receipt


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source-root',required=True)
    audit(p.parse_args().source_root)
