"""Post-topology probe-identity contract regression, no case data or GT.

A synthetic quadrature receipt keeps all aggregate penetration quantities and
per-face deepest signed distances identical while moving .04 mm penetration
between two equal-weight probes of the same preserved original face. This tests
actual gate code, not a full geometric scene or a scientific experiment.
"""
import copy
import json
from pathlib import Path
import unittest
import numpy as np
import bootstrap008
from gates008 import geometry_gate, dense_compare


def receipts(probes,topology):
    probes=np.asarray(probes,float)
    material=dict(epsilon_mm=1e-5,max_depth_mm=float(probes.max()),
                  area_mm2=float((probes>0).sum())*.5,
                  largest_component_area_mm2=.5,
                  energy_mm4=float((probes**2).sum())*.5,
                  face_penetration_mm=probes.max(1),probe_penetration_mm=probes,
                  subdivisions=8)
    reverse=dict(epsilon_mm=1e-5,sampled_CAD_sha256='fixed-cad-grid',subdivisions=8,
                 probe_penetration_mm=np.zeros((2,2)),area_mm2=0.,
                 largest_component_area_mm2=0.,energy_mm4=0.)
    g=dict(finite=True,degenerate_faces_N=0,normal_flip_N=0,area_ratio_min=1.,
           edge_stretch_max=1.,nonmanifold_edges_N=0,boundary_edges_N=0,
           components_N=1,winding_consistent=True,self_pair_keys=[],
           material_ring=material,material_topology_sha256=topology,
           reverse_CAD_inside_body=reverse,base_min_height_mm=None,base_max_abs_mm=None)
    return dict(g,per_video={'synthetic-video':g})


def reproduce():
    initial=receipts([[.04,0]],'original-topology')
    old=receipts([[.04,0],[0,0]],'post-boolean-topology')
    candidate=receipts([[0,.04],[0,0]],'post-boolean-topology')
    oldF=np.array([[0,1,2]])
    F=np.array([[0,1,2],[2,3,4]])
    body=dict(F=F,F_solid=F)
    accepted,reasons=geometry_gate(candidate,old,initial,body,body,removed=None,initialbody=dict(F=oldF,F_solid=oldF))
    dense_reasons=dense_compare(np.array([-.04,0.]),np.array([-.04,0.]),
                                np.array([-.04]),F,F,oldF,1e-5)
    # Without topology mismatch, the exact same probe migration is rejected.
    control_initial=copy.deepcopy(old)
    control_accepted,control_reasons=geometry_gate(candidate,old,control_initial,body,body,removed=None)
    return dict(post_topology_accepted=accepted,reasons=reasons,
                dense_per_face_reasons=dense_reasons,
                unchanged_topology_control_accepted=control_accepted,
                unchanged_topology_control_reasons=control_reasons,
                preserved_face=F[0].tolist(),probe_before=[.04,0.],probe_after=[0.,.04],
                new_probe_penetration_mm=.04,epsilon_mm=1e-5,
                aggregate_max_depth_unchanged=True,aggregate_area_unchanged=True,
                aggregate_energy_unchanged=True,per_face_deepest_unchanged=True,
                evidence_scope='Synthetic valid-domain quadrature receipt; actual005/007/008 gate functions, not a full mesh simulation',
                GT_read=False)


class ProbeMigrationContract(unittest.TestCase):
    def test_preserved_probe_cannot_gain_penetration_after_topology_change(self):
        r=reproduce()
        self.assertFalse(r['unchanged_topology_control_accepted'])
        self.assertTrue(any('MAPPED_FIXED_PROBE' in s for s in r['reasons']))
        self.assertFalse(r['post_topology_accepted'],
                         'Preserved original face gained .04 mm penetration at another fixed probe; topology mismatch bypassed probe guard')

if __name__=='__main__':
    result=reproduce()
    out=Path(__file__).resolve().parents[1]/'evidence/PROBE_MIGRATION_REPRO.json'
    out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
    unittest.main()
