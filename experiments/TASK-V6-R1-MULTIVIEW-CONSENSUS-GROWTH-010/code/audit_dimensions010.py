"""Measure every accepted post-topology state without inventing spline controls."""
from pathlib import Path
import argparse
import json
import numpy as np

from calibrate010 import sha

T10=Path(__file__).resolve().parents[1]
INDEXES=(4,3,2,1)


def dimensions(V,ids,center,basis,sections):
    points=np.asarray(V)[ids]
    local=(points-center)@basis
    centers=[];axes=[]
    for members in sections:
        if len(members)<3:continue
        q=local[members]
        centers.append(points[members].mean(0))
        axes.append([float(np.ptp(q[:,1])/2),float(np.ptp(q[:,2])/2)])
    if len(centers)<2:
        return dict(status='NOT_EVALUABLE_INSUFFICIENT_NEW_FACE_STATIONS',
                    centerline_length_mm='NOT_EVALUABLE_POST_TOPOLOGY_NONPARAMETRIC')
    axes=np.asarray(axes)
    return dict(status='GEOMETRIC_PROXY_EVALUATED',
                centerline_length_mm='NOT_EVALUABLE_POST_TOPOLOGY_NONPARAMETRIC',
                centerline_proxy_length_mm=float(np.linalg.norm(np.diff(centers,axis=0),axis=1).sum()),
                axial_extent_mm=float(np.ptp(local[:,0])),
                semiaxis_proxy_min_mm=axes.min(0).tolist(),
                semiaxis_proxy_max_mm=axes.max(0).tolist(),
                stations_N=len(centers))


def audit_case(folder):
    count=0
    for candidate in sorted(folder.glob('candidate_*')):
        ledger=candidate/'reoptimize/history.json'
        mapping_path=candidate/'MAPPING.json'
        final_path=candidate/'reoptimize/FINAL.npz'
        if not (ledger.exists() and mapping_path.exists() and final_path.exists()):continue
        history=json.loads(ledger.read_text())
        mapping=json.loads(mapping_path.read_text())
        body=dict(np.load(final_path))
        faces=np.asarray(body['F'])[np.asarray(mapping['new_material_face_ids'],int)]
        ids=np.unique(faces)
        first=dict(np.load(candidate/'reoptimize/accepted_0001.npz'))
        initial=first['V']-first['delta']
        points=initial[ids]
        center=points.mean(0)
        covariance=(points-center).T@(points-center)/max(1,len(points))
        values,vectors=np.linalg.eigh(covariance)
        basis=vectors[:,np.argsort(values)[::-1]]
        t=(points-center)@basis[:,0]
        edges=np.linspace(float(t.min()),float(t.max()),6)
        sections=[np.flatnonzero((t>=lo)&(t<hi if j<4 else t<=hi))
                  for j,(lo,hi) in enumerate(zip(edges[:-1],edges[1:]))]
        rows=[]
        for index,step in enumerate(history,1):
            source=candidate/'reoptimize'/f'accepted_{index:04d}.npz'
            state=dict(np.load(source))
            if state['V'].shape!=body['V'].shape:
                raise ValueError('POST_TOPOLOGY_VERTEX_DOMAIN_CHANGED')
            row=dict(step=index,stage=step['stage'],accepted=step['accepted'],
                     accepted_state_sha256=sha(source),
                     **dimensions(state['V'],ids,center,basis,sections))
            rows.append(row)
        output=candidate/'POST_TOPOLOGY_DIMENSIONS.json'
        output.write_text(json.dumps(dict(method='fixed initial new-surface PCA axis; five fixed vertex stations; half transverse spans are geometry proxies, not original elliptical spline controls',
                                         mapping_sha256=sha(mapping_path),history_sha256=sha(ledger),
                                         initial=dimensions(initial,ids,center,basis,sections),
                                         new_material_face_N=len(faces),new_surface_vertex_N=len(ids),
                                         steps=rows),indent=2)+'\n')
        count+=1
    return count


def audit(source_root):
    import sys
    root=Path(source_root).resolve()
    sys.path.insert(0,str(root/'experiments/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008/code'))
    import bootstrap008 as b8
    total=0
    for index in INDEXES:
        item=b8.items()[index]
        folder=T10/'runs/results'/item['group']/item['configuration']
        if not (folder/'COMPLETE.json').exists():raise ValueError('DIMENSION_AUDIT_REQUIRES_ALL_COMPLETE')
        total+=audit_case(folder)
    print('POST_TOPOLOGY_DIMENSIONS010',total,flush=True)
    return total


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source-root',required=True)
    audit(p.parse_args().source_root)
