"""Post-freeze, fixed-domain diagnostic classes. Never alters predictions."""
from context005 import *
from gt005 import verify_freeze
from objective005 import Domain
from freeze005 import table

def main():
 verify_freeze();rows=[]
 for result in sorted((T5/'runs/results').glob('*/*/RESULT.json')):
  r=read(result);item=r['input'];d=load(item);dm=Domain(d);folder=result.parent;pair=dict(np.load(Path(item['result']['path']).parent/'OVERLAP.npz'));states={}
  for state in ['P0','P1','P2']:
   pred=dict(np.load(folder/(state+'.npz')));b=pred['b'];corr,_=dm.correspondences(pred['V'],b);sr=[]
   for i,(s,a)in enumerate(zip(dm.sources,corr)):
    z=a['axial_z'];fid=a['face_id'];finite=np.isfinite(z)&(z>0)&(fid>=0)&(fid<len(dm.F));cap=finite&dm.cap[np.clip(fid,0,len(dm.F)-1)];cad=finite&~cap&(z>=s['cad_z005']-.05);hit=finite&~cap&~cad
    assert np.array_equal(hit,a['valid']);assert int((~finite).sum()+cap.sum()+cad.sum()+hit.sum())==len(z)
    e=z[hit]+b[i]-s['D'][hit];signed=float(np.mean(e))if len(e)else None
    X=corrected_points(s['rays'],s['D'],b[i]);pl=np.asarray(d['base']['plane'])if d['base'].get('apply')else None
    row=dict(source_id=s['meta']['source_id'],case=s['meta']['case'],FIT_eligible=bool(dm.source_fit[i]),fixed_N=len(z),valid_N=int(hit.sum()),no_intersection_N=int((~finite).sum()),inferred_cap_N=int(cap.sum()),Ring_occluded_N=int(cad.sum()),different_layer_candidate_N=int((abs(e)>.5).sum()),different_layer_rule='abs same-camera axial residual >0.5mm; diagnostic only; not removed',signed_mean_residual_mm=signed,cut_side_observation_N=int((X@pl[:3]+pl[3]<0).sum())if pl is not None else None);sr.append(row)
   i=pair['source_i'];j=pair['source_j'];e=np.sum(pair['normal']*(pair['Xi']-b[i,None]*pair['ri']-pair['Xj']+b[j,None]*pair['rj']),axis=1);overlap=dict(fixed_N=len(e),median_abs_mm=float(np.median(abs(e)))if len(e)else None,P95_abs_mm=float(np.percentile(abs(e),95))if len(e)else None,weighted_RMSE_mm=float(np.sqrt(np.sum(pair['weight']*e*e)))if len(e)else None,domain='frozen003 real foreground pairs, full source set; actual accepted bias of this state, never proposed A1 bias')
   states[state]=dict(sources=sr,actual_source_overlap=overlap)
   rows.append(dict(group=r['group'],configuration=folder.name,state=state,**{k:sum(x[k]for x in sr)for k in ['fixed_N','valid_N','no_intersection_N','inferred_cap_N','Ring_occluded_N','different_layer_candidate_N']},overlap_fixed_N=len(e),overlap_median_abs_mm=overlap['median_abs_mm'],overlap_P95_abs_mm=overlap['P95_abs_mm']))
  save(folder/'OBSERVATION_CLASSES.json',dict(states=states,GT_used=False,postfreeze_diagnostic=True,invalid_categories_mutually_exclusive=True))
 table(T5/'evidence/OBSERVATION_CLASSES.csv',rows);verify_freeze();print('diagnostic rows',len(rows))
if __name__=='__main__':main()
