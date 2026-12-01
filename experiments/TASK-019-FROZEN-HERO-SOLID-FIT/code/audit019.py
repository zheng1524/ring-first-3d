"""Postfreeze geometry diagnosis; never changes predictions."""
from evaluate019 import require_freeze,table
from solid019 import *
import argparse

def main(run):
 require_freeze(run);rows=[];diagnosis=[]
 for case in read(run/'CONFIG.json')['cases']:
  folder=run/case['id'];body=dict(np.load(folder/'prediction/FINAL.npz'));F=body['F_solid'];base=read(folder/'prediction/BASE.json');fit=read(folder/'prediction/BODY_FIT.json');plane=np.asarray(base['plane']);cads=read(folder/'CAD_INDEX.json')
  for video,name in cads.items():
   cad=dict(np.load(folder/name));V=np.r_[body['V'],cad['V']];faces=np.r_[F,cad['F']+len(body['V'])];o=o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(V),o3d.utility.Vector3iVector(faces));pairs=np.asarray(o.get_self_intersecting_triangles()).reshape(-1,2);cross=pairs[(pairs[:,0]<len(F))!=(pairs[:,1]<len(F))]
   ringpoints,_,_=sample_mesh(cad['V'],cad['F'],3000,1903);d=signed_distance(body,ringpoints)
   rows.append(dict(case=case['id'],video=video,cross_mesh_contact_pairs_N=len(cross),ring_samples_N=len(d),ring_samples_inside_more_than_005mm_N=int((d<-.05).sum()),ring_sample_penetration_max_mm=float(max(0,-d.min())),classification='CONTACT_OR_INTERSECTION' if len(cross) else 'NO_TRIANGLE_CONTACT_DETECTED',sample_scope='fixed area-uniform Ring mesh samples; depth signed relative to closed final body'))
  pp=[]
  for label,key in [('initial','initial_parameters'),('final','p')]:
   c,Q,a=decode(np.asarray(fit[key]),np.asarray(fit['Q0']));h=float(c@plane[:3]+plane[3]);extent=float(np.linalg.norm(a*(Q.T@plane[:3])));pp.append(dict(stage=label,center_height_mm=h,normal_semiextent_mm=extent,unclipped_bottom_gap_mm=h-extent,axes_mm=a,contact_residual_squared=float((max(0,h-extent+.05)/.2)**2+(max(0,-h-extent+.05)/.2)**2)))
  upper=np.maximum(np.exp(np.asarray(fit['initial_parameters'])[6:])*3,fit['scale_mm']*.6);actual=np.exp(np.asarray(fit['p'])[6:]);diagnosis.append(dict(case=case['id'],plane_status=base['status'],fits=pp,axis_upper_bound_mm=upper,axis_at_upper_bound=abs(actual-upper)<1e-3,interpretation='Surface-only initial head can lie above background plane; enforced body-only contact supplies downward expansion pressure. This diagnostic is not a causal ablation and cannot separate plane bias from weakly observed inward extent.'))
 save(run/'RING_COLLISION_AUDIT.json',rows);table(run/'RING_COLLISION_AUDIT.csv',rows);save(run/'FIT_DIAGNOSIS.json',diagnosis)
 save(run/'EXPANSION_DECISION.json',dict(status='STOP_AFTER_FOUR_PILOT',full_batch_started=False,physical_entities_attempted=4,configurations_attempted=4,prediction_available_N=4,GT_evaluable_shape_N=4,GT_volume_evaluable_N=0,reasons=['Three of four base planes remain weak; the original background support and foreground-side fallback are not equivalent evidence.','Ip20 retains major background overreach and missing surface area after the common normalization repair; aligned GT confirms a broad shape discrepancy.','No proposed connection passed geometric validity: self-intersecting tubes or nonadjacent intersections in exact-Boolean result.'],decision_scope='Coarse pilot completed; reliable solid-plus-stalk route not demonstrated. No full-cohort list silently filtered; no full batch initiated.'))
 require_freeze(run);print('POSTFREEZE DIAGNOSIS READY',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,default=TASK/'run');main(p.parse_args().run)
