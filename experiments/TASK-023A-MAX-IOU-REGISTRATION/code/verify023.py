"""Independent historical Blender EXACT union check, frozen inputs, and figure/metric parity."""
from register023 import *
sys.path.insert(0,str(SOURCE/'code'))
from common022 import verify_prediction,exact_union,scene,o3d
def main():
 verify_prediction(SOURCE/'connected_prior/run');rows=[]
 for case in CASES:
  pred,gt,audit=inputs(case);out=TASK/'run'/case;r=read(out/'RESULT.json');T=np.array(r['T_prediction_to_original_GT']);v=apply_transform(pred.vertices,T);pair=SolidPair(pred,gt)
  np.testing.assert_allclose(pair.iou(T),r['IoU'],atol=1e-12,rtol=0)
  candidates=read(out/'CANDIDATES.json');assert r['IoU']==max(x['IoU'] for x in candidates)
  for candidate in candidates:apply_transform(pred.vertices[:1],np.array(candidate['T']))
  for state,V,F in [('GT',gt.vertices,gt.faces),('prediction',v,pred.faces)]:
   d=dimensions(V,F)
   for k in ['Dxy_mm','height_mm','volume_mm3']:np.testing.assert_allclose(d[k],r[state][k],atol=1e-9)
  f=read(out/'FIGURE_RECEIPT.json');np.testing.assert_array_equal(f['T_used'],T);assert f['RESULT_sha256']==sha(out/'RESULT.json');assert f['sha256']==sha(TASK/f['figure'])
  # Historical Blender EXACT union independently checks the new intersection kernel.
  folder=out/'independent_boolean';cache=folder/'UNION.npz'
  if not cache.exists():
   body=dict(V=v,F=pred.faces,F_solid=pred.faces,inferred_base_faces=np.zeros(len(pred.faces),bool));other=dict(V=gt.vertices,F=gt.faces,F_solid=gt.faces);exact_union(body,other,folder)
  u=np.load(cache);uv=abs(trimesh.Trimesh(u['V'],u['F'],process=False).volume);inter=pred.volume+gt.volume-uv;iou=inter/uv;delta=abs(iou-r['IoU']);assert delta<2e-5,(case,delta)
  # Native GT topology: quantify the two removed near-degenerate triangles, without overwriting GT.
  gm=pair.gt.to_mesh64();mv=np.asarray(gm.vert_properties)[:,:3];mf=np.asarray(gm.tri_verts);gscene=scene(mv,mf);samples=np.concatenate([gt.vertices,gt.triangles_center]);dist=gscene.compute_distance(o3d.core.Tensor(samples.astype(np.float32)),nthreads=2).numpy();raw_distance_max=float(dist.max());flagged=np.flatnonzero(dist>1e-4)
  for i in flagged:
   closest=trimesh.triangles.closest_point(mv[mf],np.repeat(samples[i][None],len(mf),axis=0));dist[i]=np.linalg.norm(closest-samples[i],axis=1).min()
  gt_distance_max=float(dist.max());assert gt_distance_max<1e-4
  cap=np.load(SOURCE/'connected_prior/run'/case/'HEAD.npz');head=trimesh.Trimesh(cap['V'],cap['F_solid'],process=False).center_mass;tube=np.load(SOURCE/'connected_prior/run'/case/'prediction/APPROVED_PART/TUBE.npz');line=tube['centerline'];tip=line[np.argmax(np.linalg.norm(line-head,axis=1))];axis=(tip-head)/np.linalg.norm(tip-head);alt=r['alternative'];A=np.array(alt['T']);axisangle=float(np.degrees(np.arccos(np.clip((T[:3,:3]@axis)@(A[:3,:3]@axis),-1,1))))
  rows.append(dict(case=case,Manifold_IoU=r['IoU'],Blender_EXACT_union_volume_mm3=uv,Blender_EXACT_derived_IoU=iou,IoU_absolute_delta=delta,GT_original_surface_to_manifold_max_probe_distance_mm=gt_distance_max,Open3D_float32_raw_max_mm=raw_distance_max,float64_triangle_rechecks_N=len(flagged),GT_volume_delta_mm3=pair.vg-gt.volume,alternative_stalk_axis_angle_deg=axisangle,prediction_file_unchanged=True,figure_same_T=True))
 save(TASK/'VERIFICATION.json',dict(status='PASS',checks=rows,model_refits=0,cases=2,stage2_started=False,user_alignment_confirmed=read(TASK/'USER_CONFIRMATION.json')['alignment_approved'] if (TASK/'USER_CONFIRMATION.json').exists() else False,code_sha256={p.name:sha(p) for p in (TASK/'code').glob('*.py')}));verify_prediction(SOURCE/'connected_prior/run');print(json.dumps(rows,indent=2))
if __name__=='__main__':main()
