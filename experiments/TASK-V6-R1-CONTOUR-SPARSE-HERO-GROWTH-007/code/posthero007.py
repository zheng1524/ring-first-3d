"""Materialize compact full-triangle HERO examples after immutable Body freeze.

No fitting or candidate selection. One source/video is chosen by maximum mean
absolute already-frozen field, never by GT or final Body residual. Raw is shown
both native (uncorrected) and b003-corrected; only trusted-face vertices move.
"""
from bootstrap007 import *
from objective005 import Domain
from alignment003 import source_mesh
from alignment006 import apply_field
import argparse


def expected_outputs(group=None):
 rows=[]
 for item in items():
  if group and group not in item['group']:continue
  rows.append(T7/'runs/results'/item['group']/item['configuration'])
  if any(s in item['group']for s in ['Ip_10.3','Ip_12.0']):rows.append(T7/'runs/results'/item['group']/(item['configuration']+'_CONTOUR_ONLY'))
 if group:rows=[p for p in rows if(p/'COMPLETE.json').exists()]
 assert rows,'NO_COMPLETED_CONFIGURATIONS'
 for p in rows:assert(p/'COMPLETE.json').exists(),'MISSING_EXPECTED_CONFIGURATION:'+str(p)
 return rows


def verify_prediction(out):
 freeze=read(out/'BODY_FROZEN.json');asset(freeze['mesh']['path'],freeze['mesh']['sha256'])
 receipt=read(out/'COMPLETE.json')
 for a in receipt['files']:asset(a['path'],a['sha256'])
 return freeze


def apply_mesh_field(V,F,C,K,pars):
 before=np.asarray(V);after=before.copy();used=np.unique(F);uv,z=project(before[used],K,C);dz=apply_field(uv,pars)
 assert np.all(z>0),'NONPOSITIVE_RAW_TRUSTED_VERTEX'
 after[used]=C[:3,3]+(before[used]-C[:3,3])*(1+dz/z)[:,None]
 uv1,z1=project(after[used],K,C);pixel_error=float(np.max(abs(uv1-uv)))if len(used)else 0.
 normal=lambda q:np.cross(q[F[:,1]]-q[F[:,0]],q[F[:,2]]-q[F[:,0]])
 n0,n1=normal(before),normal(after)
 info=dict(used_vertex_N=len(used),trusted_face_N=len(F),moved_vertex_N=int((abs(dz)>1e-10).sum()),max_axial_shift_mm=float(np.max(abs(dz)))if len(dz)else 0.,max_pixel_projection_difference_px=pixel_error,field_vs_vertex_axial_max_error_mm=float(np.max(abs(z1-z-dz)))if len(dz)else 0.,nonpositive_vertex_N=int((z1<=0).sum()),normal_flip_N=int(((n0*n1).sum(1)<=0).sum()),degenerate_face_N=int((np.linalg.norm(n1,axis=1)<2e-10).sum()))
 assert pixel_error<1e-7 and info['field_vs_vertex_axial_max_error_mm']<1e-8,'AXIAL_FIELD_CONTRACT'
 assert info['max_axial_shift_mm']<=.2+1e-10,'FIELD_BOUND'
 return after,info


def materialize(out):
 frozen=verify_prediction(out);r=read(out/'RESULT.json');d=load(r['input']);dm=Domain(d);alignment=read(out/'HERO_ALIGNMENT.json');output=out/'HERO_MATERIALIZATION.json'
 if(T7/'PREDICTION_FREEZE.json').exists():
  assert output.exists(),'Cannot add prediction interface after global freeze'
  result=read(output)
  for a in result.get('representatives',[]):asset(a['file']['path'],a['file']['sha256'])
  return result
 allsources=[];representatives=[]
 if(out/'HERO_FIELDS.npz').exists():
  fields=dict(np.load(out/'HERO_FIELDS.npz'));pars=alignment['parameters'];assert len(pars)==len(dm.sources)
  for i,s in enumerate(dm.sources):
   a=apply_field(s['uv'],pars[i]);assert np.allclose(a,fields[str(i)],rtol=0,atol=1e-8)
   if not dm.source_fit[i]:assert np.array_equal(a,np.zeros_like(a))
   src=s['meta']['source'];allsources.append(dict(source_index=i,source_id=s['meta']['source_id'],case=s['meta']['case'],role='FIT'if dm.source_fit[i]else'HOLDOUT',raw_mesh=dict(path=src['raw_mesh'],sha256=src['raw_mesh_sha256']),raw_native_depth=dict(path=src['native_depth'],sha256=src['native_sha256']),selection=dict(path=src['selection'],sha256=src['selection_sha256']),b003_mm=float(dm.b0[i]),axial_field_parameters=pars[i],mean_abs_frozen_sample_field_mm=float(np.mean(abs(a))),max_frozen_sample_field_mm=float(np.max(abs(a)))if len(a)else 0.,baseline='D_raw-b003; raw native D remains unchanged',transform=src['T_local_to_common']))
  for case in sorted({a['case']for a in allsources}):
   a=max((x for x in allsources if x['case']==case),key=lambda x:(x['mean_abs_frozen_sample_field_mm'],-x['source_index']));i=a['source_index'];s=dm.sources[i];m=source_mesh(s,dm.b0[i]);aligned,info=apply_mesh_field(m['V'],m['F'],s['C'],s['K'],pars[i]);used=np.unique(m['F']);uv,z=project(m['V'][used],s['K'],s['C']);_,z1=project(aligned[used],s['K'],s['C']);cz=cast(dm.cadscenes[case],rays(uv,s['K'],s['C']))[0]
   info.update(new_vertex_Ring_front_crossing_N=int(((z<cz-.05)&(z1>=cz-.05)).sum()),scope='All trusted faces of selected source, vertex Ring check; not continuous triangle collision certification')
   name='RAW_ALIGNED_HERO_'+str(i)+'.npz';path=out/name
   np.savez_compressed(path,V_native=m['raw'],V_raw_b003=m['V'],V_aligned=aligned,F=m['F'],original_face_id=m['ids'],used_vertex_id=used,C=s['C'],K=s['K'],b003_mm=dm.b0[i])
   representatives.append(dict(source_index=i,source_id=a['source_id'],case=case,file=asset(path),diagnostics=info,selection_rule='max mean absolute frozen sample field within video, tie lower source index; no GT',raw_semantics='V_native uncorrected; V_raw_b003 applies frozen003 bias only on used trusted vertices; unused vertices unchanged',body_fixed=True))
 result=dict(GT_read=False,Body_frozen=frozen,body_sha256_after=sha(out/'P2.npz'),raw_observations_unchanged=True,full_source_reconstruction='alignment003.source_mesh(source,b003) then alignment006.apply_field at native projected vertices; only used trusted vertex IDs move',all_sources=allsources,representatives=representatives,status='MATERIALIZED'if representatives else'NO_HERO_OR_SEVERE_CAD_FAILURE',code=asset(Path(__file__)))
 assert result['body_sha256_after']==frozen['mesh']['sha256'];save(output,result);return result


def main():
 p=argparse.ArgumentParser();p.add_argument('--group');a=p.parse_args()
 for out in expected_outputs(a.group):
  result=materialize(out);print('POST_HERO',out.parent.name,out.name,len(result['representatives']),flush=True)

if __name__=='__main__':main()
