"""Postfreeze reporting audit of legacy empty-boundary penalty, no metric or prediction mutation."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'code'))
from context014 import *
from post014 import require_freeze
from projection_gate import target_boundary
from scipy.ndimage import binary_dilation
from ring_first_3d.synthetic.raster import ray_map
import cv2
require_freeze();rows=list(csv.DictReader((T/'evidence/COMMON_FRAME_COMPARISON.csv').open()));cache={};audit=[]
for r in rows:
    status='EVALUATED';count=None;pred_counts={}
    # Verify the empty observed boundary directly, instead of guessing from the penalty alone.
    if float(r['P1_boundary_px'])>=100:
        i=int(r['index'])
        if i not in cache:cache[i]=source(i)[0][1]
        frame=next(f for f in cache[i]['frames'] if f['case']+'/'+f['id']==r['id'])
        labels=cv2.imread(frame['Mask'],0);known=~binary_dilation(labels==2,iterations=3)
        boundary,_,_=target_boundary(np.where(labels==1,1,0),100000)
        count=int(known[boundary[:,1].astype(int),boundary[:,0].astype(int)].sum())
        if count==0:
            status='NOT_EVALUABLE_NO_KNOWN_TARGET_BOUNDARY'
            for key in ('P1_boundary_px','013_P2_boundary_px','P2_boundary_px'):assert float(r[key])==max(labels.shape)
        else:
            src=read(folder(i)/'SOURCE.json');bodies={'P1':dict(np.load(Path(src['source_folder'])/'P1.npz')),'P13':dict(np.load(oldfolder(i)/'P2.npz')),'P14':dict(np.load(folder(i)/'P2.npz'))}
            cad=cache[i]['video_cads'][frame['case']];cz=ray_map(cad['V'],cad['F'],frame['K'],frame['C'],labels.shape)['z']
            for name,body in bodies.items():
                rm=ray_map(body['V'],body['F_solid'],frame['K'],frame['C'],labels.shape);pred=rm['valid']&(rm['z']>0)&(rm['z']<cz-.05)
                boundary,_,_=target_boundary(np.where(pred,1,0),100000);pred_counts[name]=int(known[boundary[:,1].astype(int),boundary[:,0].astype(int)].sum())
            if min(pred_counts.values())==0:status='NOT_EVALUABLE_PREDICTED_KNOWN_BOUNDARY_MISSING'

    audit.append(dict(index=r['index'],id=r['id'],role=r['role'],boundary_status=status,known_observed_boundary_N=count,known_predicted_boundary_counts=pred_counts,
        P1_legacy_boundary_cost_px=float(r['P1_boundary_px']),P13_legacy_boundary_cost_px=float(r['013_P2_boundary_px']),P14_legacy_boundary_cost_px=float(r['P2_boundary_px']),
        P1_observed_boundary_error_px=float(r['P1_boundary_px']) if status=='EVALUATED' else float('nan'),
        P13_observed_boundary_error_px=float(r['013_P2_boundary_px']) if status=='EVALUATED' else float('nan'),
        P14_observed_boundary_error_px=float(r['P2_boundary_px']) if status=='EVALUATED' else float('nan')))
table(T/'evidence/NATIVE_BOUNDARY_STATUS.csv',audit);summary=[]
for role in ('FIT','HOLDOUT'):
    allrows=[r for r in audit if r['role']==role];usable=[r for r in allrows if r['boundary_status']=='EVALUATED']
    summary.append(dict(role=role,total_original_N=len(allrows),common_observable_boundary_N=len(usable),NOT_EVALUABLE_N=len(allrows)-len(usable),
        P1_mean_px=float(np.mean([r['P1_observed_boundary_error_px'] for r in usable])),P13_mean_px=float(np.mean([r['P13_observed_boundary_error_px'] for r in usable])),P14_mean_px=float(np.mean([r['P14_observed_boundary_error_px'] for r in usable]))))
save(T/'evidence/NATIVE_BOUNDARY_AUDIT.json',dict(status='PASS',rows=summary,legacy_rule='projection_gate.stats returns max(image.shape) when either known boundary set is empty',
    common_subset_rule='empty observed or predicted known boundary, common original identity intersection for P1/013/014; legacy 640px penalties remain in full150 compatibility table; all150 rows retained with NOT_EVALUABLE and NaN in status table',prediction_changed=False))
print(summary)
