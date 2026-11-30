"""Report-only checks: paired Body budget and common metric recombination."""
import unittest,tempfile,json
from pathlib import Path
from unittest.mock import patch
import numpy as np
import summarize008 as report

class ReportComparison(unittest.TestCase):
 def test_empty_boundary_is_not_measured_or_dropped(self):
  r=report.view_summary(dict(frames=[dict(role='FIT',Boundary_MAE_px=640.,native_shape=[360,640]),dict(role='FIT',Boundary_MAE_px=2.,native_shape=[360,640])]),'FIT')
  self.assertEqual(r['FIT_N'],2);self.assertEqual(r['FIT_Boundary_MAE_px_N_evaluable'],1);self.assertIsNone(r['FIT_Boundary_MAE_px_mean']);self.assertEqual(r['FIT_Boundary_penalized_mean_px'],321.)
 def make(self,T,steps=8):
  main=T/'runs/results/specimen/JOINT';arm=main.with_name('JOINT__NO_ANCHORS')
  (T/'config.json').write_text(json.dumps(dict(objective008=dict(contour_weight=.05,anchor_weight=.12))))
  native=dict(objective=.51,frames=[dict(id='view',role='FIT',IoU=.9)],anchors=dict(missing_N=0),parts=dict(per_view=[dict(weight=1.,region=.5,contour=.2)],anchor_loss=3.))
  for p,n in [(main,8),(arm,steps)]:
   p.mkdir(parents=True);V=np.array([[0.,0,0],[1,0,0],[0,1,0]]);F=np.array([[0,1,2]])
   for state in ['P0','P1']:np.savez(p/(state+'.npz'),V=V,F=F,F_solid=F,b=np.array([0.]))
   (p/'STAGES.json').write_text(json.dumps([dict(accepted=False)]*n))
   (p/'EVALUATION.json').write_text(json.dumps(dict(P1_NATIVE=native,P2_NATIVE=dict(objective=-9999))))
  return arm
 def test_only_p1_common_weights(self):
  with tempfile.TemporaryDirectory()as tmp:
   T=Path(tmp);arm=self.make(T)
   with patch.object(report,'T',T):row=report.ablation_row(arm)
   self.assertEqual(row['Body_stage'],'P1');self.assertFalse(row['growth_included']);self.assertEqual(row['status'],'SAME_P0_EQUAL_8_STEP_BODY_COMPARISON');self.assertAlmostEqual(row['MAIN_common_native_objective'],.87);self.assertEqual(row['ABLATION_minus_MAIN_common_objective'],0.)
 def test_unequal_budget_not_compared(self):
  with tempfile.TemporaryDirectory()as tmp:
   T=Path(tmp);arm=self.make(T,7)
   with patch.object(report,'T',T):row=report.ablation_row(arm)
   self.assertEqual(row['status'],'NOT_COMPARABLE_P0_OR_STEP_BUDGET');self.assertNotIn('ABLATION_minus_MAIN_common_objective',row)

if __name__=='__main__':unittest.main()
