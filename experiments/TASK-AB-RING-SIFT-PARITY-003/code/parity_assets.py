"""Shared mainline source adapter, with independent SIFT depth and trusted faces."""
from functools import lru_cache
import copy
import numpy as np
import trimesh
from parity_common import TASK,OLD,read,sha,save,prior_modules
from contract import cad_to_A

common,old_assets,_=prior_modules()
old_assets.TASK=TASK  # only newly generated background interface files

class Assets(old_assets.Assets):
    def __init__(self):
        old_assets.TASK=OLD
        try:super().__init__()
        finally:old_assets.TASK=TASK
        self.sources={k:self.all_sources[k] for k in self.sources}  # no old-case axial override
        self.jobs={r['job_id']:r for r in read(TASK/'provenance/HERO_JOBS.json')}
        self.video_transforms={s['case']:np.asarray(s['T_local_to_common']) for s in self.all_sources.values()}

    @lru_cache(maxsize=100)
    def source(self,key):
        if not key.startswith('hero_'):return super().source(key)
        job=self.jobs[key];result=read(TASK/'local_results/hero'/key/'RESULT.json')
        if result['status']!='SUCCESS':raise ValueError(result.get('reason') or 'SIFT_HERO_FAILED')
        for p,h in result['output_hashes'].items():assert sha(p)==h,p
        assert __import__('pathlib').Path(result['native_path']).is_relative_to(TASK/'local_results/hero'), 'SIFT_DEPTH_MUST_BE_OWN_NEW_OUTPUT'
        evidence=np.load(result['evidence_path']);native=np.load(result['native_path'])
        C=np.asarray(native['c2w'])[int(native['reference'])]
        np.testing.assert_allclose(C,np.asarray(job['c2w_mm'])[job['reference']],atol=1e-10,rtol=0)
        F=evidence['F'][evidence['state']==0];ids,faces=np.unique(F,return_inverse=True)
        mesh=trimesh.load(result['mesh_path'],process=False)
        a=copy.deepcopy(super().source(job['source']['source_id']))
        a.update(V=(evidence['V'][ids]-C[:3,3])@C[:3,:3],F=faces.reshape(-1,3),
                 C=np.asarray(mesh.visual.vertex_colors)[ids,:3]/255.,pose=np.eye(4),source_id=key,original_vertex_ids=ids)
        meta=a['record']['meta']['source'];meta.update(native_depth=result['native_path'],native_sha256=sha(result['native_path']),
            raw_mesh=result['mesh_path'],raw_mesh_sha256=sha(result['mesh_path']),T_local_to_common=np.linalg.inv(C).tolist(),
            selection=result['evidence_path'],selection_sha256=sha(result['evidence_path']),selection_rule='own FACE_EVIDENCE state==0',source_id=key)
        a['lineage']=dict(method='SIFT',job_id=key,native_sha256=meta['native_sha256'],evidence_sha256=sha(result['evidence_path']),
                          original_source_id=job['source']['source_id'],Ring_depth_reused=False,trusted_faces=len(F))
        return a

    @lru_cache(maxsize=2800)
    def fixed_cad(self,pair_id):
        pair=self.pairs[pair_id];g=self.graphs[pair['graph_id']]
        A=g['frames'][pair['A_index']];B=g['frames'][pair['B_index']]
        if pair['cross_video']:
            CA=np.asarray(A['ring_common_c2w']);TB=self.video_transforms[pair['B_video']]
            np.testing.assert_allclose(TB@np.asarray(B['ring_local_c2w']),np.asarray(B['ring_common_c2w']),atol=1e-8,rtol=0)
        else:CA=np.asarray(A['ring_local_c2w']);TB=np.eye(4)
        if CA.shape!=(4,4) or TB.shape!=(4,4):raise ValueError('COMMON_CAD_FRAME_NOT_AVAILABLE')
        kind='R5' if '_R5_' in pair['group'] else 'R10'
        p=__import__('pathlib').Path('/home/liu/ring_first_3d_workspace/runs/m2f5_unified/cad')/(kind+'.npz')
        cad=np.load(p);V=cad_to_A(cad['V'],CA,TB)
        # Numerical placement depends only on frozen common geometry, never on method B pose.
        identity=common.array_sha(V);dest=TASK/'local_results/fixed_cad'/(identity+'.npz');dest.parent.mkdir(parents=True,exist_ok=True)
        if not dest.exists():np.savez_compressed(dest,V=V,F=cad['F'])
        return str(dest),dict(source=str(p),source_sha256=sha(p),A_common_pose=CA,target_local_to_common=TB,
            fixed_vertices_sha256=identity,method_dependent=False,B_pose_estimate_used=False,
            role='COMMON_FROZEN_GEOMETRIC_PRIOR; ORIGINAL_MAINLINE_VISIBILITY',file_sha256=sha(dest))

    def bind_pairs(self,pairs):self.pairs={p['pair_id']:p for p in pairs}
