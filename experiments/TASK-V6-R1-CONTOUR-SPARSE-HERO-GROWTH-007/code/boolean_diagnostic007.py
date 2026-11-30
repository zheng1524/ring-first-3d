"""Additive historical embedded-Sweep / exact-Boolean diagnostic; never adopt."""
from bootstrap007 import *
from objective007 import SparseDomain
from sweep007 import normalize_body
from run005 import geometry,compact_all,gate_all,image_ring
from gates007 import ring_image_gate
import argparse,traceback
RECOVERY=Path(__file__).resolve().parents[3]/'src/ring_first_3d/mainline/lineage/experiments/TASK-E4-G01-G03-GROWTH-RECOVERY-001/code'
sys.path.insert(0,str(RECOVERY))
from embedded_sweep import prepare,EmbeddedSweep
from union_mesh import union
from lengths import measure
from ring_gate import CurrentRingGate
# The R1 initializer already imports a different module named common. Resolve
# the historical geometry dependency in isolation, then restore the R1 binding.
import importlib.util
_previous_common=sys.modules.get('common')
_common_path=RECOVERY.parent.parent/'TASK-E4-STRUCTURED-BODY-UPDATE-002/code/common.py'
_spec=importlib.util.spec_from_file_location('historical_common007_boolean',_common_path)
_historical_common=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(_historical_common)
sys.modules['historical_common007_boolean']=_historical_common
try:
    sys.modules['common']=_historical_common
    from geometry_gate import namespace,check
finally:
    if _previous_common is not None:sys.modules['common']=_previous_common
    else:sys.modules.pop('common',None)
import torch


def one(item):
    ensure_unfrozen();folder=T7/'runs/results'/item['group']/item['configuration'];assert(folder/'P1.npz').exists()
    before={str(p):sha(p)for p in [folder/'P2.npz',folder/'BODY_FROZEN.json']if p.exists()};d=load(item);original=normalize_body(dict(np.load(folder/'P1.npz')));initial=normalize_body(dict(np.load(folder/'P0.npz')));b=np.asarray(original['b']);anchors=read(folder/'ANCHORS.json')
    dm=SparseDomain(dict(d,body=original),anchors,False);e0=dm.evaluate(original['V'],b);g0=geometry(dict(d,body=initial),initial['V']);g1=geometry(dict(d,body=original),original['V']);im1=image_ring(original['V'],original['F_solid'],d['frames'],d['video_cads']);ns=namespace();oldgates={v:CurrentRingGate(original,c)for v,c in d['video_cads'].items()};firstgates={v:CurrentRingGate(initial,c)for v,c in d['video_cads'].items()};rows=[]
    for seedfolder in sorted((folder/'sweep').glob('SWEEP_SEED_*')):
        source=seedfolder/'ALPHA_1p0_SWEEP.npz';out=folder/'BOOLEAN_DIAGNOSTIC'/seedfolder.name
        if(out/'RESULT.json').exists():rows.append(read(out/'RESULT.json'));continue
        out.mkdir(parents=True,exist_ok=True);record=dict(seed=seedfolder.name,source=asset(source),P1=asset(folder/'P1.npz'),P0=asset(folder/'P0.npz'),
            status='DIAGNOSTIC_PENDING',adopted_as_main_prediction=False,GT_read=False,optimizer_steps=0,method='bac3fc89 embedded cubic Sweep plus repaired exact Blender Boolean',reasons=[])
        try:
            info=dict(np.load(source));configuration=prepare(original,info['control'],info['radii_logits'],info);save(out/'EMBEDDING.json',configuration)
            model=EmbeddedSweep(configuration,device='cpu');q,generated=model.generate();tube=q.detach().numpy();np.savez_compressed(out/'EMBEDDED_SWEEP.npz',V=tube,F=model.F,**{k:v.detach().numpy()for k,v in generated.items()})
            merged=union(original,tube,model.F,out/'boolean');np.savez_compressed(out/'BODY.npz',**merged)
            td=SparseDomain(dict(d,body=merged),anchors,False);ev=td.evaluate(merged['V'],b);gg=geometry(dict(d,body=merged),merged['V']);images=image_ring(merged['V'],merged['F_solid'],d['frames'],d['video_cads']);_,why=td.gate(ev,e0);_,gewhy=gate_all(gg,g1,g0);why+=gewhy+ring_image_gate(images,im1)
            base={'selected_plane':d['base']['plane']}if d['base'].get('apply')else{}
            hw,hg=check(merged,tube,model.F,original,initial,configuration,base,{},ns);why+=hw;ring={}
            for video,gate in oldgates.items():
                ok,now,_=gate.check(merged);ok0,first,_=firstgates[video].check(merged);ring[video]=dict(current=now,initial=first)
                if not ok or not ok0:why.append(video+':HISTORICAL_LOCAL_RING_WORSENING')
                m=gg['per_video'][video]['material_ring'];new=np.asarray(merged['face_operand'])==1
                if np.any(np.asarray(m['probe_penetration_mm'])[new]>max(1e-5,m['epsilon_mm'])):why.append(video+':NEW_SURFACE_RING_PENETRATION')
            try:length=measure(generated['control'].detach().numpy(),original)
            except ValueError as e:length=dict(status='NOT_EVALUABLE',reason=str(e));why.append('EXPOSED_LENGTH_NOT_EVALUABLE')
            axes=generated['axes'].detach().numpy()
            if axes.min()<.05 or axes.max()>3:why.append('CROSS_SECTION_SAFETY_BOUND')
            record.update(status='DIAGNOSTIC_PASSED_NOT_ADOPTED'if not why else'DIAGNOSTIC_REJECTED',reasons=sorted(set(why)),summary=ev['summary'],anchor=ev['anchors'],
                geometry=compact_all(gg),historical_geometry=hg,historical_ring=ring,length=length,axes_min_mm=axes.min(0),axes_max_mm=axes.max(0),
                relative_to_P1=dict(objective_change=ev['summary']['objective']-e0['summary']['objective'],FIT_IoU_change=ev['summary']['FIT_IoU']-e0['summary']['FIT_IoU']))
            save(out/'EVALUATION.json',dict(P1=e0,union=ev));save(out/'RING_IMAGES.json',dict(P1=im1,union=images))
        except Exception as exc:
            record.update(status='DIAGNOSTIC_BACKEND_OR_EMBEDDING_REJECTED',reasons=[repr(exc)],traceback=traceback.format_exc())
        save(out/'RESULT.json',record);rows.append(record);print('BOOLEAN007',item['group'],item['configuration'],seedfolder.name,record['status'],record['reasons'][:6],flush=True)
    for p,h in before.items():asset(p,h)
    save(folder/'BOOLEAN_DIAGNOSTIC/SUMMARY.json',dict(group=item['group'],configuration=item['configuration'],trials=rows,main_predictions_unchanged=True,
        protected_main_files=before,GT_read=False,optimizer_steps=0,source='Actual rejected007 shared-rim spline parameters, never STEP024'))


def main():
    p=argparse.ArgumentParser();p.add_argument('--group',required=True);p.add_argument('--configuration');a=p.parse_args()
    for item in items():
        if a.group not in item['group']or(a.configuration and a.configuration!=item['configuration']):continue
        if not(T7/'runs/results'/item['group']/item['configuration']/'sweep').exists():continue
        one(item)

if __name__=='__main__':main()
