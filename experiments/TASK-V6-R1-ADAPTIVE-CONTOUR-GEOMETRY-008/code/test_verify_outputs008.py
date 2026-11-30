"""Fault injection for independent output verification."""
import unittest, tempfile, json
from pathlib import Path
import numpy as np
import verify_outputs008 as v

class VerifyOutputTests(unittest.TestCase):
 def mesh(self):
  return dict(V=np.array([[0.,0,0],[1,0,0],[0,1,0],[0,0,1]]),F=np.array([[0,2,1],[0,1,3],[0,3,2],[1,2,3]]),F_solid=np.array([[0,2,1],[0,1,3],[0,3,2],[1,2,3]]),b=np.array([.1]),inferred_base_faces=np.array([True,False,False,False]))
 def test_exact_identity_detects_bias_and_dtype(self):
  a=self.mesh();b=self.mesh();self.assertEqual(v.exact(a,b,['V','F','F_solid','b']),[])
  b['b'][0]+=.01;b['F']=b['F'].astype(np.int32)
  self.assertEqual(set(v.exact(a,b,['V','F','F_solid','b'])),{'F','b'})
 def test_disconnected_mesh_detected(self):
  a=self.mesh();m=v.mesh_metrics(a);self.assertEqual(m['components_N'],1);self.assertEqual(m['nonmanifold_edges_N'],0)
  a['V']=np.r_[a['V'],a['V']+10];a['F_solid']=np.r_[a['F_solid'],a['F_solid']+4]
  self.assertEqual(v.mesh_metrics(a)['components_N'],2)
 def test_invalid_and_nonfinite_fail(self):
  a=self.mesh();a['V'][0,0]=np.nan
  with self.assertRaises(ValueError):v.mesh_metrics(a)
  a=self.mesh();a['F_solid'][0,0]=99
  with self.assertRaises(ValueError):v.mesh_metrics(a)
 def test_rejected_stage_chart_roundoff_is_not_real_motion(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp);start=self.mesh();final=self.mesh();final['V']=final['V']+1e-15
   history=[dict(iteration=1,stage='graph',accepted=False,rollback_exact=True,actual_step_mm=0.,trust_before_mm=.08)]
   (p/'history.json').write_text(json.dumps(history));(p/'candidates.json').write_text('[]')
   np.savez(p/'accepted_0001.npz',V=final['V'],delta=np.zeros_like(final['V']))
   np.savez(p/'FINAL.npz',**final)
   cfg=dict(search008=dict(trust_mm=.08,loss_tolerance=1e-9))
   self.assertEqual(v.verify_search(p,start,final,cfg)['errors'],[])
   final['V'][0,0]+=.001;np.savez(p/'accepted_0001.npz',V=final['V'],delta=np.zeros_like(final['V']));np.savez(p/'FINAL.npz',**final)
   self.assertIn('1:REJECTED_GEOMETRY_CHANGED',v.verify_search(p,start,final,cfg)['errors'])
 def ev(self):
  r=dict(id='a',role='FIT',weight=1.,IoU=.9,Boundary_MAE_px=1.)
  return dict(objective=.4,summary=dict(FIT_N=1,FIT_weight_sum=1.),frames=[r],per_view=[dict(id='a',weight=1.)],anchors=dict(missing_N=0))
 def test_dropped_fit_and_worsening_rejected(self):
  cfg=dict(objective_tolerance=1e-8,worst_iou_drop=.03,worst_boundary_increase_px=3.,reliable_iou=.8,reliable_iou_drop=.01,reliable_boundary_increase_px=1.)
  a=self.ev();b=self.ev();self.assertEqual(v.evaluation_errors(b,a,a,cfg),[])
  b['frames']=[];b['per_view']=[];b['objective']=.5
  errors=v.evaluation_errors(b,a,a,cfg)
  self.assertIn('FRAME_DOMAIN_CHANGED',errors);self.assertIn('FIT_OBJECTIVE_WORSENED',errors);self.assertIn('PER_VIEW_FIT_DOMAIN_CHANGED',errors)
 def test_false_summary_cannot_hide_weight_denominator(self):
  cfg=dict(objective_tolerance=1e-8,worst_iou_drop=.03,worst_boundary_increase_px=3.,reliable_iou=.8,reliable_iou_drop=.01,reliable_boundary_increase_px=1.)
  a=self.ev();a['frames'][0]['weight']=.5;a['per_view'][0]['weight']=.5
  self.assertIn('ACTUAL_FIT_WEIGHTS_INVALID',v.evaluation_errors(a,a,a,cfg))
 def test_p0_floor_uses_initial_not_only_previous(self):
  cfg=dict(objective_tolerance=1e-8,worst_iou_drop=.03,worst_boundary_increase_px=3.,reliable_iou=.8,reliable_iou_drop=.01,reliable_boundary_increase_px=1.)
  a=self.ev();b=self.ev();b['frames'][0]['IoU']=.889
  self.assertIn('a:RELIABLE_P0_FLOOR',v.evaluation_errors(b,a,a,cfg))

if __name__=='__main__':unittest.main()
