import tempfile
import unittest
from pathlib import Path
import numpy as np
import torch
try:
    import search008
except ImportError:
    search008 = None

class Quadratic:
    def __init__(self, target, name='neutral'):
        self.target = torch.tensor(target, dtype=torch.float64)
        self.name = name
    def loss(self, V):
        return ((V-self.target)**2).mean(), {'term':'real_quadratic'}
    def per_view_gradients(self, V):
        return {'gradient': (2*(V.detach().numpy()-self.target.numpy())/V.numel())[None]}

def fixture():
    return {'V':np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.],[0.,0.,1.]]),
            'F':np.array([[0,2,1],[0,1,3],[1,2,3],[2,0,3]])}

def cfg(**kw):
    c=dict(stages=['free'], steps_per_stage=2, lr=.1, trust_mm=.04,
           trust_min_mm=.0001, backtracks=9, local_directions=True)
    c.update(kw)
    return c

class SearchTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(search008, 'search008 adapter not implemented')
    def test_real_gradient_moves_and_writes_perview(self):
        body=fixture(); d=Quadratic(body['V']+[0,0,.2])
        with tempfile.TemporaryDirectory() as p:
            result,h,c=search008.optimize(body,d,lambda *x:{'reasons':[]},cfg(),p)
            self.assertGreater(sum(r['accepted'] for r in h),0)
            self.assertLess(float(d.loss(torch.tensor(result['V']))[0]),float(d.loss(torch.tensor(body['V']))[0]))
            self.assertTrue(all(r['actual_step_mm'] <= .040000001 for r in h))
            self.assertTrue(list(Path(p).glob('gradients_*.npz')))
    def test_rejection_rolls_back_adam_and_changes_retry(self):
        body=fixture()
        with tempfile.TemporaryDirectory() as p:
            result,h,c=search008.optimize(body,Quadratic(body['V']+.2),lambda *x:{'reasons':['PHYSICAL_REJECT']},cfg(local_directions=False),p)
            np.testing.assert_array_equal(result['V'],body['V'])
            self.assertTrue(all(r['rollback_exact'] for r in h))
            self.assertLess(h[1]['lr_before'],h[0]['lr_before'])
            self.assertLess(h[1]['trust_before_mm'],h[0]['trust_before_mm'])
            self.assertNotEqual(h[0]['proposal_hash'],h[1]['proposal_hash'])
            self.assertIn(8,[x['backtrack'] for x in c])
    def test_names_cannot_affect_predictions(self):
        body=fixture(); results=[]
        for name in ['Ip10.3_R5','IIa5.2_R10','arbitrary']:
            with tempfile.TemporaryDirectory() as p:
                results.append(search008.optimize(body,Quadratic(body['V']+.2,name),lambda *x:{'reasons':[]},cfg(),p)[0]['V'])
        for V in results[1:]:np.testing.assert_array_equal(V,results[0])
    def test_contact_projection_respects_constraint(self):
        body=fixture();d=Quadratic(body['V']+[0,0,-.2])
        d.contact_constraints=lambda V:dict(vertex_ids=np.arange(4),normals=np.tile([0.,0.,1.],(4,1)),lower_mm=np.zeros(4))
        with tempfile.TemporaryDirectory() as p:
            result,h,c=search008.optimize(body,d,lambda V,old,ctx:{'reasons':['RING'] if np.any(V[:,2]<old[:,2]-1e-12) else []},cfg(steps_per_stage=1),p)
            self.assertTrue(any(x.get('contact',{}).get('status')=='PROJECTED' for x in c))
            np.testing.assert_array_equal(result['V'],body['V'])


class AdditionalSearchTests(unittest.TestCase):
    def test_stages_and_pinned_vertices(self):
        body=fixture(); d=Quadratic(body['V']+[.02,.02,.02]);d.pin_mask=np.array([True,False,False,False])
        with tempfile.TemporaryDirectory() as p:
            result,h,c=search008.optimize(body,d,lambda *x:{'reasons':[]},cfg(stages=['graph','normal','tangent','free'],steps_per_stage=1),p)
            self.assertEqual([x['stage'] for x in h],['graph','normal','tangent','free'])
            np.testing.assert_array_equal(result['V'][0],body['V'][0])
    def test_exact_historical_callable_hashes(self):
        import ast,hashlib,json
        p=Path(search008.__file__).parent/'vendor_search'
        src=(p/'historical.py').read_text();lines=src.splitlines(keepends=True)
        hashes={n.name:hashlib.sha256(''.join(lines[n.lineno-1:n.end_lineno]).encode()).hexdigest() for n in ast.parse(src).body if isinstance(n,ast.FunctionDef)}
        for row in json.loads((p/'SOURCE_MANIFEST.json').read_text()):self.assertEqual(hashes[row['function']],row['function_sha256'])
    def test_initialized_adam_rollback_is_exact(self):
        body=fixture()
        def gate(V,old,context):return {'reasons':[] if context['iteration']==1 else ['PHYSICAL_REJECT']}
        with tempfile.TemporaryDirectory() as p:
            result,h,c=search008.optimize(body,Quadratic(body['V']+.2),gate,cfg(local_directions=False),p)
            self.assertTrue(h[0]['accepted'])
            self.assertFalse(h[1]['accepted'])
            self.assertTrue(h[1]['rollback_exact'])
            self.assertTrue(h[1]['adam_state_initialized_before'])
            saved=np.load(Path(p)/'accepted_0001.npz')['V']
            np.testing.assert_array_equal(result['V'],saved)
    def test_consensus_filters_direction_not_acceptance_domain(self):
        body=fixture(); d=Quadratic(body['V']+.2)
        d.per_view_gradients=lambda V:dict(consensus_mask=np.array([True,False,False,False]))
        with tempfile.TemporaryDirectory() as p:
            result,h,c=search008.optimize(body,d,lambda *x:{'reasons':[]},cfg(local_directions=False),p)
            np.testing.assert_array_equal(result['V'][1:],body['V'][1:])
            self.assertGreater(np.linalg.norm(result['V'][0]-body['V'][0]),0)
    def test_fresh_evaluate_controls_acceptance(self):
        body=fixture(); d=Quadratic(body['V']+.2)
        d.evaluate=lambda V,native=False:{'objective':float(np.sum((V-body['V'])**2))}
        with tempfile.TemporaryDirectory() as p:
            result,h,c=search008.optimize(body,d,lambda *x:{'reasons':[]},cfg(local_directions=False,loss_tolerance=0),p)
            np.testing.assert_array_equal(result['V'],body['V'])
            self.assertTrue(all(not r['accepted'] for r in h))
    def test_accepted_hook_only_called_on_commit(self):
        body=fixture();d=Quadratic(body['V']+.2);commits=[]
        d.on_accept=lambda V,context:commits.append((V.copy(),context))
        with tempfile.TemporaryDirectory() as p:
            result,h,c=search008.optimize(body,d,lambda V,old,ctx:{'reasons':[] if ctx['iteration']==1 else ['REJECT']},cfg(local_directions=False),p)
            self.assertEqual(len(commits),1)
            np.testing.assert_array_equal(commits[0][0],result['V'])

    def test_objective_reject_does_not_invoke_expensive_gate(self):
        body=fixture();d=Quadratic(body['V']+.2);called=[]
        d.evaluate=lambda V,native=False:{'objective':float(np.sum((V-body['V'])**2))}
        with tempfile.TemporaryDirectory() as p:
            result,h,c=search008.optimize(body,d,lambda *x:called.append(1) or {'reasons':[]},cfg(local_directions=False,loss_tolerance=0),p)
            self.assertEqual(called,[])

    def test_frozen_prefilter_restores_correspondence_snapshot(self):
        body=fixture()
        class MutableDomain(Quadratic):
            def __init__(self):super().__init__(body['V']+.2);self.restored=0
            def snapshot_correspondences(self):return self.target
            def restore_correspondences(self,state):self.target=state;self.restored+=1
            def evaluate(self,V,native=False):
                if np.any(V!=body['V']):self.target=torch.zeros_like(self.target)
                return {'objective':float(np.sum((V-body['V'])**2))}
        d=MutableDomain()
        with tempfile.TemporaryDirectory() as p:
            result,h,c=search008.optimize(body,d,lambda *x:{'reasons':[]},cfg(steps_per_stage=1,local_directions=False,loss_tolerance=0,frozen_prefilter=True),p)
            self.assertGreater(d.restored,0)
            for row in c:
                if row.get('surrogate_candidate') is not None:
                    V=np.load(Path(p)/row['mesh'])['V']
                    self.assertAlmostEqual(row['surrogate_candidate'],float(np.mean((V-body['V']-.2)**2)))

    def test_pre_filtered_gradient_does_not_unlock_other_terms(self):
        body=fixture();d=Quadratic(body['V']+.2)
        def receipt(V):
            g=2*(V.detach().numpy()-d.target.numpy())/V.numel();g[1:]=0
            return dict(consensus_mask=np.ones(4,bool),filtered_vertex_gradient=g)
        d.per_view_gradients=receipt
        with tempfile.TemporaryDirectory() as p:
            result,h,c=search008.optimize(body,d,lambda *x:{'reasons':[]},cfg(local_directions=False),p)
            np.testing.assert_array_equal(result['V'][1:],body['V'][1:])
            self.assertGreater(np.linalg.norm(result['V'][0]-body['V'][0]),0)

if __name__=='__main__':unittest.main()
