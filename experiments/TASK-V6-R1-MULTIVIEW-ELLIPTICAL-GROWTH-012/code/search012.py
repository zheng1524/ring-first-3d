"""A/B candidate adapters around 011 P1 evidence and 002 actual sweep meshes."""
from pathlib import Path
import sys

import numpy as np

T12=Path(__file__).resolve().parents[1]
for directory in (T12.parent/'TASK-V6-R1-FAST-BROAD-ROOT-GROWTH-011/code',
                  T12.parent/'TASK-V6-R1-CONTOUR-SPARSE-HERO-GROWTH-007/code'):
    if str(directory) not in sys.path:sys.path.insert(0,str(directory))
from evidence011 import assess_growth,measure_exposure
from run011 import cheap_check
from sweep007 import mapping_for,boundary_loop
from model012 import generate_candidate
from hero012 import candidate_overlap


def starting_parameters(parent,root,width,factor):
    loop=boundary_loop(np.asarray(parent['F']),np.asarray(root['patch'],int))
    rim=np.asarray(parent['V'])[loop]
    radius=float(np.mean(np.linalg.norm(rim-rim.mean(0),axis=1)))
    measured=width.get('axes_mm')
    if measured is None:
        estimate=width.get('semiaxis_estimate_mm')
        measured=[estimate if estimate is not None else radius]*2
    axes=np.clip(np.maximum(np.asarray(measured,float),max(.18,.65*radius))*factor,.05,2.2)
    return dict(length_mm=2.5,yaw_deg=0.,pitch_deg=0.,bend_mm=0.,
                axes_mm=[(.85*axes).tolist(),axes.tolist(),(.8*axes).tolist()])


def candidate(parent,root,parameters,evidence,cad_scenes,env,data_fit,arm='B1',anchors=None):
    body,generator,model=generate_candidate(parent,root,parameters)
    mapping=mapping_for(model,parent,body)
    risk=evidence.evaluate(body,mapping['new_material_face_ids'],root['support_views'])
    decision=assess_growth(risk)
    exposure=measure_exposure(model.control.detach().numpy(),parent)
    cheap=cheap_check(body,parent,mapping,cad_scenes,env)
    hero=(candidate_overlap(data_fit,body,mapping,model.control.detach().numpy(),anchors)
          if arm=='B2' and anchors is not None else
          dict(status='NOT_IN_ARM',penalty=None,effective_source_N=0))
    raw=float(decision['P1_video_balanced_net_fraction'])
    penalty=hero.get('penalty') if arm=='B2' else None
    score=raw-(float(penalty) if penalty is not None else 0.)-.001*min(10,cheap['self_intersection_pairs_N'])
    row=dict(parameters=parameters,root=int(root['index']),width=root['width'],
             length_mm=float(parameters['length_mm']),
             radii=[round(x,3) for x in generator['section_semiaxes_mm']['middle']],
             net=raw,score=score,status=decision['status'],decision=decision,
             exposure=exposure,cheap_physical=cheap,severe_CAD=cheap['severe_CAD'],
             generator=generator,HERO=hero,risk=risk,
             GT_read=False,HOLDOUT_used_for_selection=False)
    return row,body,mapping,model
