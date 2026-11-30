"""Identity / execution-contract checks; no scientific scene or GT is loaded."""
import unittest
import numpy as np
from topology008 import canonicalize,trigger,validate_callback,consume_budget

class TopologyContract(unittest.TestCase):
 def test_boolean_reindex_preserves_exact_triangle_geometry_and_caps(self):
  old=np.array([[0.,0,0],[1.,0,0],[0.,1,0],[0,0,1],[8,8,8]])
  F=np.array([[0,2,1],[0,1,3],[1,2,3],[2,0,3]])
  order=np.array([3,1,0,2]);inverse=np.argsort(order)
  Q=old[order].copy();Q[1,0]+=3e-6
  merged=dict(V=Q,F=inverse[F[:3]],F_solid=inverse[F],inferred_base_faces=np.array([False,False,False,True]))
  result=canonicalize(dict(V=old),merged)
  np.testing.assert_array_equal(result['V'][result['F_solid']],Q[merged['F_solid']])
  np.testing.assert_array_equal(result['inferred_base_faces'],merged['inferred_base_faces'])
  np.testing.assert_array_equal(result['inactive_old_vertex_ids'],[4])
  self.assertEqual(len(result['V']),len(old));self.assertEqual(result['V'][1,0],1+3e-6)
 def test_near_distinct_boolean_vertices_never_merged(self):
  old=np.array([[0.,0,0],[1.,0,0],[0.,1,0],[0,0,1]])
  Q=np.r_[old,[[1e-7,0,0]]];F=np.array([[0,1,2],[4,3,1]])
  result=canonicalize(dict(V=old),dict(V=Q,F=F,F_solid=F,inferred_base_faces=np.zeros(2,bool)))
  np.testing.assert_array_equal(result['V'][result['F_solid']],Q[F]);self.assertEqual(len(result['V']),5)
 def test_no_metadata_permission(self):
  context=dict(same_topology_completed=True,attempted_steps=8,accepted_relative_improvement=0.,minimum_sufficient_improvement=.01)
  for label in ['ANY_A','ANY_B','R5','R10']:
   self.assertTrue(trigger(dict(topology_context=context,group=label))[0])
  self.assertFalse(trigger({})[0]);self.assertFalse(trigger(dict(topology_context=dict(context,severe_initial_CAD=True)))[0])
  self.assertFalse(trigger(dict(topology_context=dict(context,accepted_relative_improvement=.02)))[0])
 def test_fixed_budget_keeps_seed_identity_only(self):
  counts={}
  self.assertTrue(consume_budget(counts,'seed0',1))
  self.assertFalse(consume_budget(counts,'seed0',1))
  self.assertTrue(consume_budget(counts,'seed1',1))
  self.assertFalse(consume_budget(counts,'seed1',1))
  self.assertEqual(counts,{'seed0':1,'seed1':1})
 def test_boolean_needs_real_full_optimization(self):
  result=dict(body={},history=[],reasons=[],metrics={},attempted_steps=7,stages_N=4)
  self.assertIn('INSUFFICIENT_ACTUAL_POST_TOPOLOGY_OPTIMIZATION',validate_callback(result))
  result['attempted_steps']=8;self.assertEqual(validate_callback(result),[])
  result['stages_N']=3;self.assertTrue(validate_callback(result))

if __name__=='__main__':unittest.main()
