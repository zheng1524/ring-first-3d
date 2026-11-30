"""008 read-only historical / P0 observation audit; GT is never read."""
import sys,json
from pathlib import Path
import numpy as np
T=Path(__file__).resolve().parents[1];W=T.parents[1];S=W/'experiments/TASK-V6-R1-HERO-BODY-ALTERNATING-PILOT-005';sys.path.insert(0,str(S/'code'))
import context005 as c
from guards005 import measure_geometry
rows=[]
for item in [i for x in json.load(open(T/'CASES.json'))['cases']for i in x['configurations']]:
 d=c.load(item);b=d['body'];V=b['V'];F=b['F'];Fs=b['F_solid']
 for video,cad in d['video_cads'].items():
  ref=measure_geometry(V,F,Fs,cad['V'],cad['F'],subdivisions=8);rr=[]
  for tag,delta in [('IDENTITY',0.),('COMMON_PLUS',1e-6),('COMMON_MINUS',-1e-6)]:
   q=np.array([delta,delta,delta]);m=measure_geometry(V+q,F,Fs,cad['V']+q,cad['F'],subdivisions=8);parts={}
   for key in ['material_ring','reverse_CAD_inside_body']:
    if ref[key]is None or m[key]is None:parts[key]=dict(status='NOT_EVALUABLE');continue
    x,y=m[key],ref[key];parts[key]=dict(probe_max_abs_delta_mm=float(np.max(np.abs(x['probe_penetration_mm']-y['probe_penetration_mm']))),max_depth_delta_mm=float(x['max_depth_mm']-y['max_depth_mm']),area_delta_mm2=float(x['area_mm2']-y['area_mm2']),component_delta_mm2=float(x['largest_component_area_mm2']-y['largest_component_area_mm2']),energy_delta_mm4=float(x['energy_mm4']-y['energy_mm4']),epsilon_mm=max(x['epsilon_mm'],y['epsilon_mm']))
   rr.append(dict(condition=tag,common_translation_mm=q.tolist(),self_intersection_delta=m['self_intersection_pairs_N']-ref['self_intersection_pairs_N'],parts=parts))
  rows.append(dict(group=item['group'],configuration=item['configuration'],video=video,P0=item['body'],tests=rr));(T/'evidence/CAD_NUMERICAL_CALIBRATION.json').write_text(json.dumps(dict(GT_read=False,protocol='Pooled all 11 P0 configurations; identity reconstruction and +/-1e-6 mm common translation applied equally to Body and CAD. Geometric relationship unchanged.',subdivisions=8,predeclared_signed_depth_epsilon_mm=1e-5,rows=rows),indent=2));print(video,item['configuration'],[(r['condition'],r['parts']['material_ring']['probe_max_abs_delta_mm'])for r in rr],flush=True)
p=T/'evidence/CAD_NUMERICAL_CALIBRATION.json';a=json.loads(p.read_text());parts=[q for r in rows for t in r['tests']for q in t['parts'].values()if 'status'not in q];a['pooled_max_abs']={k:max(abs(q[k])for q in parts)for k in parts[0]};a['identity_max_abs_probe_delta_mm']=max(q['probe_max_abs_delta_mm']for r in rows for t in r['tests']if t['condition']=='IDENTITY'for q in t['parts'].values()if 'status'not in q);a['signed_depth_epsilon_passed']=a['pooled_max_abs']['probe_max_abs_delta_mm']<1e-5;a['recommended_uniform_gate_numeric_slacks']=dict(probe_depth_mm=1e-5,area_mm2=1e-7,energy_mm4=1e-6);a['note']='Common translations change representation only. Calibrates float32 SDF repeatability, not permissible physical penetration; actual new penetration remains probe-gated.';p.write_text(json.dumps(a,indent=2)+'\n')
