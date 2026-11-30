"""Type-blind direct starts and finite parameter repair for the existing sweep."""
from pathlib import Path
import sys
import numpy as np
import torch

T10 = Path(__file__).resolve().parents[1]
OLD = T10.parent / 'TASK-V6-R1-CONTOUR-SPARSE-HERO-GROWTH-007/code'
if str(OLD) not in sys.path:
    sys.path.insert(0, str(OLD))
from sweep007 import make_sweep


def initial_grid(seed):
    """Every root gets the same 3 length × 2 ellipse × 3 axis starts."""
    return [dict(length_factor=length, radius_factors=radius,
                 axis_angle_deg=angle)
            for length in (1., 1.5, 2.)
            for radius in ((1., 1.), (.8, 1.2))
            for angle in (0., 10., -10.)]


def initialize_model(body, seed, start):
    direction = np.asarray(seed['delta_mm'], float)
    direction /= max(np.linalg.norm(direction), 1e-12)
    angle = np.deg2rad(float(start['axis_angle_deg']))
    if angle:
        reference = np.eye(3)[np.argmin(abs(direction))]
        perpendicular = reference - direction*(reference @ direction)
        perpendicular /= max(np.linalg.norm(perpendicular), 1e-12)
        direction = np.cos(angle)*direction + np.sin(angle)*perpendicular
    length = min(6., float(seed['length_mm'])*float(start['length_factor']))
    model = make_sweep(body, seed['patch'], direction, length)
    with torch.no_grad():
        radius = torch.nn.functional.softplus(model.radii[0]).mean()
        factors = torch.tensor(start['radius_factors'], dtype=model.radii.dtype)
        axes = (radius*factors).clamp_min(.05)
        model.radii[:] = torch.log(torch.expm1(axes))[None, :]
    return model


def describe(model, template):
    with torch.no_grad():
        vertices, info = model.generate(torch.as_tensor(template['V'], dtype=torch.float64))
    centerline = info['centerline'].detach().numpy()
    axes = info['axes'].detach().numpy()
    return dict(centerline_length_mm=float(np.linalg.norm(np.diff(centerline, axis=0), axis=1).sum()),
                semiaxis_min_mm=axes.min(0).tolist(),
                semiaxis_max_mm=axes.max(0).tolist(),
                control_mm=model.control.detach().numpy().tolist(),
                radii_logits=model.radii.detach().numpy().tolist()), \
           model.body(vertices.detach().numpy(), template), info


def optimize_parameters(model, template, domain, contacts, evidence, support_views,
                        out, steps=16, learning_rate=.008):
    """Reuse the historical differentiable sweep and PyTorch Adam on all FIT.

    CAD SDF contacts are linearized at a fixed four-step cadence. Physical gates
    are still rerun on the resulting triangle mesh; this loss cannot accept it.
    """
    import json
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    ref = torch.as_tensor(template['V'], dtype=torch.float64)
    opt = torch.optim.Adam(model.parameters(), lr=learning_rate)
    best = None
    history = []
    constraint = None
    for step in range(steps + 1):
        q, info = model.generate(ref)
        if step % 4 == 0:
            domain.refresh(q.detach().numpy())
            c = contacts(q.detach().numpy())
            ids = np.asarray(c.get('vertex_ids', []), int)
            constraint = dict(ids=ids, normal=torch.as_tensor(
                np.asarray(c.get('normals', np.empty((0, 3))), float), dtype=torch.float64),
                lower=torch.as_tensor(np.asarray(c.get('lower_mm', []), float) + .0005,
                                      dtype=torch.float64),
                origin=q.detach().clone())
        data_loss = domain.loss(q)
        bend, radius, attach = model.penalties(q, info)
        regularizer = .01*(bend + radius + attach)
        if len(constraint['ids']):
            ids = constraint['ids']
            displacement = q[ids]-constraint['origin'][ids]
            signed = (displacement*constraint['normal']).sum(1)
            contact = torch.relu(constraint['lower']-signed).square().mean()
        else:
            contact = q.sum()*0
        loss = data_loss + regularizer + 10.*contact
        if not torch.isfinite(loss):
            raise ValueError('NONFINITE_010_PARAMETER_LOSS')
        centerline = info['centerline'].detach().numpy()
        axes = info['axes'].detach().numpy()
        length = float(np.linalg.norm(np.diff(centerline, axis=0), axis=1).sum())
        safe = .05 <= float(axes.min()) and float(axes.max()) <= 3. and length <= 6.
        receipt = dict(step=step, loss=float(loss.detach()),
                       all_FIT_loss=float(data_loss.detach()),
                       contact_loss=float(contact.detach()),
                       centerline_length_mm=length,
                       semiaxis_min_mm=axes.min(0).tolist(),
                       semiaxis_max_mm=axes.max(0).tolist(),
                       active_CAD_contacts_N=len(constraint['ids']),
                       geometric_safety=safe)
        if step % 4 == 0 or step == steps:
            body = model.body(q.detach().numpy(), template)
            ids = np.arange(len(template['F'])-len(model.patch), len(body['F']))
            risk = evidence.evaluate(body, ids, support_views)
            receipt['direction_status'] = risk['status']
            receipt['direction_net'] = risk['video_balanced_net_fraction']
            receipt['direction_worst'] = risk['worst_direction_net_fraction']
            if safe and not risk['status'].startswith('HARD_'):
                score = float(data_loss.detach()) - .1*risk['video_balanced_net_fraction']
                if best is None or score < best['score']:
                    best = dict(score=score, step=step,
                                control=model.control.detach().clone(),
                                radii=model.radii.detach().clone(), risk=risk)
        history.append(receipt)
        if step == steps:
            break
        opt.zero_grad()
        loss.backward()
        if any(p.grad is not None and not torch.isfinite(p.grad).all()
               for p in model.parameters()):
            raise ValueError('NONFINITE_010_PARAMETER_GRADIENT')
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
        opt.step()
    if best is None:
        raise ValueError('NO_SAFE_PARAMETER_STATE')
    with torch.no_grad():
        model.control.copy_(best['control'])
        model.radii.copy_(best['radii'])
    summary, body, info = describe(model, template)
    summary.update(actual_Adam_steps=steps, selected_step=best['step'],
                   selected_score=best['score'], direction=best['risk'],
                   status='PROVISIONAL_PARAMETER_CANDIDATE')
    (out / 'PARAMETER_HISTORY.json').write_text(json.dumps(history, indent=2)+'\n')
    (out / 'PARAMETER_RESULT.json').write_text(json.dumps(summary, indent=2)+'\n')
    np.savez_compressed(out / 'PARAMETER_BODY.npz', **body)
    np.savez_compressed(out / 'SWEEP_PARAMETERS.npz',
                        control=model.control.detach().numpy(),
                        radii_logits=model.radii.detach().numpy(),
                        root_loop=model.loop, removed_faces=model.patch,
                        **{k: v.detach().numpy() for k, v in info.items()})
    return body, summary, info
