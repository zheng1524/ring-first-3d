"""Low-dimensional parameter adapter for the actual historical BSplineSweep."""
import hashlib
from pathlib import Path
import sys

import numpy as np
import torch

T12=Path(__file__).resolve().parents[1]
for directory in (T12.parent/'TASK-V6-R1-MULTIVIEW-CONSENSUS-GROWTH-010/code',
                  T12.parent/'TASK-V6-R1-CONTOUR-SPARSE-HERO-GROWTH-007/code'):
    if str(directory) not in sys.path:sys.path.insert(0,str(directory))
from search010 import initialize_model,describe


def unit(x):
    x=np.asarray(x,float)
    norm=float(np.linalg.norm(x))
    if not np.isfinite(norm) or norm<1e-9:
        raise ValueError('INVALID_SWEEP_DIRECTION')
    return x/norm


def generator_parameters(parent,root,parameters):
    patch=np.asarray(root['patch'],int)
    cap=np.asarray(parent['inferred_base_faces'],bool)
    if np.any(cap[patch]):
        raise ValueError('INFERRED_BASE_PATCH')
    d=unit(root['direction'])
    basis=np.eye(3)[int(np.argmin(abs(d)))]
    e1=unit(basis-(basis@d)*d);e2=unit(np.cross(d,e1))
    yaw=np.deg2rad(float(parameters['yaw_deg']))
    pitch=np.deg2rad(float(parameters['pitch_deg']))
    direction=unit(d+np.tan(yaw)*e1+np.tan(pitch)*e2)
    length=float(parameters['length_mm']);bend=float(parameters['bend_mm'])
    axes=np.asarray(parameters['axes_mm'],float)
    if not (.2<=length<=6. and np.isfinite(bend) and abs(bend)<=.8 and
            axes.shape==(3,2) and np.isfinite(axes).all() and
            np.all((axes>=.05)&(axes<=2.5))):
        raise ValueError('SWEEP_PARAMETER_BOUNDS')
    return patch,direction,e1,length,bend,axes


def generate_candidate(parent,root,parameters):
    patch,direction,e1,length,bend,axes=generator_parameters(parent,root,parameters)
    seed=dict(patch=patch,delta_mm=direction*length,length_mm=length)
    model=initialize_model(parent,seed,dict(length_factor=1.,radius_factors=(1.,1.),axis_angle_deg=0.))
    if model.__class__.__name__!='BSplineSweep' or model.control.shape!=(5,3) or model.radii.shape!=(5,2):
        raise ValueError('HISTORICAL_BSPLINE_GENERATOR_REQUIRED')
    t=np.linspace(0.,1.,5)
    root_position=model.control.detach().numpy()[0]
    target=root_position[None]+t[:,None]*length*direction[None]+np.sin(np.pi*t)[:,None]*bend*e1[None]
    sections=np.vstack([np.interp(t,[0.,.5,1.],axes[:,axis]) for axis in range(2)]).T
    with torch.no_grad():
        model.control[:]=torch.as_tensor(target,dtype=model.control.dtype)
        model.radii[:]=torch.log(torch.expm1(torch.as_tensor(sections,dtype=model.radii.dtype)))
    dimensions,body,info=describe(model,parent)
    if not np.array_equal(body['V'][:len(parent['V'])],parent['V']):
        raise ValueError('SHARED_RIM_OLD_VERTEX_PREFIX_CHANGED')
    actual=np.asarray(info['axes'].detach())
    receipt=dict(generator='bspline_sweep.BSplineSweep.generate/body',
                 generator_class=model.__class__.__name__,
                 generated_material_faces_sha256=hashlib.sha256(np.ascontiguousarray(body['F']).tobytes()).hexdigest(),
                 shared_original_rim_ids_N=len(model.loop),
                 control_mm=model.control.detach().numpy().tolist(),
                 five_control_semiaxes_mm=torch.nn.functional.softplus(model.radii).detach().numpy().tolist(),
                 section_semiaxes_mm=dict(root=actual[0].tolist(),middle=actual[len(actual)//2].tolist(),
                                          tip=actual[-1].tolist()),
                 centerline_length_mm=dimensions['centerline_length_mm'],
                 semiaxis_min_mm=dimensions['semiaxis_min_mm'],
                 semiaxis_max_mm=dimensions['semiaxis_max_mm'])
    return body,receipt,model
