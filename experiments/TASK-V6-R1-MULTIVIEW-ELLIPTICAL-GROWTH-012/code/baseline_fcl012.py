"""Audit new B0 meshes with the exact 011 reconstruction and 010 FCL comparison."""
import argparse

import numpy as np

from cohort012 import T12, records, verified_case, sha
from run012 import folder_for, read, save, SOURCE_ROOT
from audit012 import fcl_candidate
import run011
from search010 import describe
from sweep007 import mapping_for


def audit(source_root=SOURCE_ROOT):
    env=run011.init_source(str(source_root));rows=[]
    frozen_011=read(T12.parent/'TASK-V6-R1-FAST-BROAD-ROOT-GROWTH-011/evidence/FCL_CONTACT_AUDIT.json')
    for record in records():
        index=record['index'];item=record['item']
        if index<4:
            original_index={0:4,1:3,2:2,3:1}[index]
            matching=[r for r in frozen_011['cases'] if r['index']==original_index]
            if len(matching)!=1:raise ValueError('FROZEN_011_FCL_CASE_MISSING')
            rows.append(dict(index=index,group=item['group'],configuration=item['configuration'],
                             status=matching[0]['status'],per_video=matching[0]['per_video'],
                             source='FROZEN_011_FCL_AUDIT'))
            continue
        source,_=verified_case(record,env)
        data=source[1];p1=source[4]
        folder=folder_for('B0',item)
        result=read(folder/'RESULT.json');growth=read(folder/'GROWTH.json')
        if sha(folder/'P2.npz')!=result['P2_sha256']:
            raise ValueError('B0_P2_HASH_CHANGED')
        if result['status']!='ACCEPTED_CONNECTED_GROWTH':
            rows.append(dict(index=index,group=item['group'],configuration=item['configuration'],
                             status='NO_ACCEPTED_NEW_GEOMETRY',per_video=[],source='012_REPLAY_011'))
            continue
        roots=read(folder/'ROOTS.json')['roots']
        a=read(folder/'A_CANDIDATES.json')['candidates']
        b=read(folder/'B_PROGRESS.json')['candidates']
        selected=run011.select_for_b([x for x in a+b if x.get('score',-1e9)>-1e8])
        number=growth['selected_candidate'];row=selected[number]
        attempt=growth['attempts'][number]
        if attempt['topology']['Boolean_calls_N']:
            rows.append(dict(index=index,group=item['group'],configuration=item['configuration'],
                             status='NOT_EVALUABLE_BOOLEAN_RECONSTRUCTION',per_video=[],
                             source='012_REPLAY_011'))
            continue
        model=run011.model_for(p1,roots[row['root']],row)
        _,body,_=describe(model,p1)
        p2=dict(np.load(folder/'P2.npz'))
        if any(not np.array_equal(body[key],p2[key]) for key in ('V','F','F_solid')):
            raise ValueError('B0_RECONSTRUCTION_DIFFERS_FROM_P2')
        mapping=mapping_for(model,p1,body)
        fcl=fcl_candidate(data,p1,p2,mapping)
        rows.append(dict(index=index,group=item['group'],configuration=item['configuration'],
                         status=fcl['status'],per_video=fcl['per_video'],source='012_REPLAY_011'))
        print('012_B0_FCL',index,fcl['status'],flush=True)
    receipt=dict(configurations_N=11,physical_groups_N=8,
                 frozen_011_audit_sha256=sha(T12.parent/'TASK-V6-R1-FAST-BROAD-ROOT-GROWTH-011/evidence/FCL_CONTACT_AUDIT.json'),
                 GT_read=False,HOLDOUT_used_for_selection=False,cases=rows)
    save(T12/'evidence/B0_FCL_AUDIT.json',receipt)
    return receipt


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--source-root',default=str(SOURCE_ROOT))
    audit(parser.parse_args().source_root)
