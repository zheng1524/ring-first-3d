"""Path-only orchestration of the frozen R1 HERO, mesh and cleaning kernels."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import os
import sys
import traceback
import numpy as np

TASK=Path(__file__).resolve().parents[1]
WS=Path('/home/liu/ring_first_3d_workspace')
SNAPSHOT=WS/'runs/v6_r1_full_b_001/snapshots/29874fe61f59c429fb83d2377ab707c847992ef8'
EXPERIMENTS=Path('/home/liu/polyp_research/ring_anchor_3d/experiments')
V6=EXPERIMENTS/'ring_first_v6_local_reconstruction'
F1=EXPERIMENTS/'surface_fusion_v1'

def read(path):return json.loads(Path(path).read_text())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def save(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False)+'\n')

def camera_input(job,smoke=False):
    indices=[int(job['reference']),*[int(i) for i in job['sources']]]
    if len(indices)!=4 or len(set(indices))!=4:raise ValueError('FOUR_DISTINCT_FRAMES_REQUIRED')
    cameras=np.asarray(job['c2w_ring_original'] if smoke else job['c2w_mm'],float)
    if cameras.shape!=(len(job['ledger']),4,4):raise ValueError('FOUR_FRAME_CAMERA_SHAPE')
    selected=cameras[indices]
    if not np.isfinite(selected).all():raise ValueError('FOUR_FRAME_CAMERA_NONFINITE')
    if not np.allclose(selected[:,3,:],[0,0,0,1],atol=1e-10,rtol=0):raise ValueError('FOUR_FRAME_CAMERA_HOMOGENEOUS')
    if not np.allclose(np.linalg.det(selected[:,:3,:3]),1,atol=1e-6,rtol=0):raise ValueError('FOUR_FRAME_CAMERA_ROTATION')
    return cameras

def cleaning_cad(job,default):
    if 'cleaning_CAD_path' not in job:return Path(default)
    path=Path(job['cleaning_CAD_path'])
    if sha(path)!=job['cleaning_CAD_sha256']:raise ValueError('CLEANING_CAD_HASH_DRIFT')
    return path

def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    value=importlib.util.module_from_spec(spec);sys.modules[name]=value;spec.loader.exec_module(value)
    return value

class FrozenWorker:
    def __init__(self):
        sys.dont_write_bytecode=True
        for name in ['HF_HOME','HF_MODULES_CACHE','TORCH_HOME','MPLCONFIGDIR','XDG_CACHE_HOME']:
            os.environ[name]=str(TASK/'local_results/runtime'/name)
        os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
        sys.path[:0]=[str(SNAPSHOT/'src'),str(V6/'scripts'),str(F1/'scripts')]
        # The historical loader imports a module literally named "common".
        # Bind that name to its own frozen file before importing its main.
        module('common',F1/'scripts/common.py')
        from ring_first_3d.v6_raw.frontend_kernels import bootstrap_common
        bootstrap_common(EXPERIMENTS,np.asarray(read(V6/'config.json')['K']))
        self.mvs=module('run_mvs005_supported',V6/'scripts/run_mvs005_supported.py')
        import v6_common
        self.v6=v6_common
        from ring_first_3d.v6_raw import route,surface_clean
        from ring_first_3d.mainline.native.cleaning import classify_native
        assert Path(surface_clean.__file__).resolve().is_relative_to(SNAPSHOT)
        assert sha(SNAPSHOT/'src/ring_first_3d/mainline/native/cleaning.py')=='a5fd471ad85767399c9013d3668863eb4a2950fcdf712267dd154a128db2e4e7'
        # mapped_input_for_source only needs the already loaded depth_mesh.
        # Avoid legacy.environment resetting cache destinations into old runs.
        route.legacy=lambda:None
        route.bind=lambda m,r,meta:dict(v6=self.v6)
        self.mapped=surface_clean.mapped_input_for_source
        self.classify=classify_native
        original_loader=self.mvs.adapter.load_official
        self.loaded={}
        def cached_loader(size):
            key=tuple(size)
            if key not in self.loaded:self.loaded[key]=original_loader(size)
            return self.loaded[key]
        self.mvs.adapter.load_official=cached_loader
        self.kernel_hashes={str(p):sha(p) for p in [V6/'scripts/run_mvs005_supported.py',V6/'scripts/v6_common.py',F1/'scripts/run_mvs_adapter3.py',SNAPSHOT/'src/ring_first_3d/v6_raw/surface_clean.py',SNAPSHOT/'src/ring_first_3d/mainline/native/cleaning.py',SNAPSHOT/'src/ring_first_3d/mainline/native/_clean_kernels.py',SNAPSHOT/'src/ring_first_3d/mainline/native/cleaning_protocol.json']}

    def run(self,job,smoke=False,resume=False):
        destination=TASK/'local_results'/('hero_smoke' if smoke else 'hero')/job['job_id']
        receipt=destination/'RESULT.json'
        identity=hashlib.sha256(json.dumps(job,sort_keys=True).encode()).hexdigest()
        if resume and receipt.exists():
            prior=read(receipt)
            assert prior['job_sha256']==identity and prior['kernel_hashes']==self.kernel_hashes,'RESUME_INPUT_DRIFT'
            for p,h in prior.get('output_hashes',{}).items():assert sha(p)==h,'RESUME_OUTPUT_DRIFT'
            return prior
        if (destination/'raw').exists():raise RuntimeError('OUTPUT_EXISTS_USE_RESUME '+str(destination))
        cameras=camera_input(job,smoke)
        source=job['source'];tag=source['tag'];ledger=job['ledger'];reference=int(job['reference']);supports=list(map(int,job['sources']))
        for i in [reference,*supports]:
            for pathkey,hashkey in [('RGB_path','RGB_SHA256'),('Mask_path','Mask_SHA256')]:
                assert sha(ledger[i][pathkey])==ledger[i][hashkey],('FRAME_INPUT_DRIFT',i,pathkey)
            np.testing.assert_array_equal(np.asarray(ledger[i]['K']),self.v6.K)
        for name in ['inputs','predictions','raw','meshes','metrics','clean']:(destination/name).mkdir(parents=True,exist_ok=True)
        (destination/'scripts').symlink_to(V6/'scripts',target_is_directory=True)
        config=read(Path(source['native_depth']).parents[1]/'config.json')
        save(destination/'config.json',config);save(destination/'inputs/ledger005.json',ledger)
        save(destination/'inputs/INPUT_IDENTITY.json',dict(ring_inner_mm=5 if '_R5_' in source['case'] else 10,frames=ledger))
        case=dict(job['original_tuple'])
        assert case['reference']==reference and case['sources']==supports and case['tag']==tag,'FROZEN_TUPLE_DRIFT'
        save(destination/'inputs/MVS_supported_cases.json',[case])
        save(destination/'predictions/local005_primary.json',dict(primary_version=0))
        np.savez_compressed(destination/'predictions/local005_camera_0.npz',c2w=cameras,K=self.v6.K)
        self.v6.R=destination;self.mvs.R=destination
        self.v6.freeze('supported_view_selection',[destination/'inputs/MVS_supported_cases.json',destination/'predictions/local005_camera_0.npz'])
        result=dict(job_id=job['job_id'],job_sha256=identity,source_id=source['source_id'],status='FAILED',reason=None,native_path=None,mesh_path=None,evidence_path=None,trusted_faces=0,output_hashes={},smoke_only=smoke,ring_depth_used_for_sift=False,kernel_hashes=self.kernel_hashes)
        try:
            # Unchanged original main: loader, mm-to-m, K+.5, fp16, refine1,
            # native tensor extraction and NPZ schema are all its original code.
            self.mvs.main()
            inference=read(destination/'metrics/MVS005_supported_runs.json')[0]
            if not inference['success']:raise RuntimeError(inference.get('failure','HERO_FAILED'))
            nativepath=destination/'raw'/(tag+'.npz');native=np.load(nativepath)
            import cv2
            # Exact original package_surfaces contract calls the original
            # v6_common.depth_mesh after its documented 352->360 resize.
            depth=cv2.resize(native['depth_mm'].astype(float),(640,360),interpolation=cv2.INTER_LINEAR)
            labels=self.v6.labels(ledger[reference]);rgb=self.v6.image(ledger[reference])
            mesh=self.v6.depth_mesh(depth,labels==1,cameras[reference],rgb)
            meshpath=destination/'meshes'/(tag+'_Polyp.ply');mesh.export(meshpath)
            mapped=self.mapped(dict(run=str(destination),tag=tag,case=source['case'],mesh_sha256=sha(meshpath),native_sha256=sha(nativepath)))
            actual_cad=cleaning_cad(job,mapped['cadpath'])
            cleaning=self.classify(destination/'clean',actual_cad,mapped_input=mapped['payload'])
            evidencepath=destination/'clean/FACE_EVIDENCE.npz';evidence=np.load(evidencepath)
            np.testing.assert_array_equal(evidence['F'],np.asarray(mesh.faces))
            result.update(status='SUCCESS' if (evidence['state']==0).any() else 'FAILED',reason=None if (evidence['state']==0).any() else 'TRUSTED_EMPTY',native_path=str(nativepath),mesh_path=str(meshpath),evidence_path=str(evidencepath),reference=reference,sources=supports,raw_faces=len(mesh.faces),trusted_faces=int((evidence['state']==0).sum()),cleaning=cleaning,inference=inference,CAD_path=str(actual_cad),CAD_sha256=sha(actual_cad),geometry_frame='A_VIDEO_FROZEN_LOCAL_GAUGE; single A baseline only')
            # Remove only newly generated redundant exports. Exact V/F/states
            # and original mesh remain retained; no old artifact is touched.
            for name in ['Conservative_cleaned_mesh.ply','Uncertain.ply','Rejected.ply','Unknown.ply']:
                path=destination/'clean'/name
                if path.exists():path.unlink()
            paths=[nativepath,meshpath,evidencepath,destination/'clean/CLEANING.json']
            result['output_hashes']={str(p):sha(p) for p in paths}
            if smoke:
                old=np.load(source['native_depth']);delta=np.abs(old['depth_mm']-native['depth_mm'])
                import trimesh
                oldmesh=trimesh.load(source['raw_mesh'],process=False);selection=np.load(source['selection'])['trusted_original_face_id']
                actual_ids=np.flatnonzero(evidence['state']==0)
                result['replay']=dict(native_exact=bool(np.array_equal(old['depth_mm'],native['depth_mm'])),native_abs_max_mm=float(delta.max()),native_abs_mean_mm=float(delta.mean()),mesh_faces_exact=bool(np.array_equal(oldmesh.faces,mesh.faces)),mesh_vertices_float32_exact=bool(np.array_equal(np.asarray(oldmesh.vertices,dtype=np.float32),np.asarray(mesh.vertices,dtype=np.float32))),trusted_ids_exact=bool(np.array_equal(selection,actual_ids)),historical_trusted_faces=len(selection),actual_trusted_faces=len(actual_ids))
        except Exception as error:
            result.update(reason=repr(error),traceback=traceback.format_exc())
        save(receipt,result)
        print('HERO_JOB',job['job_id'],result['status'],result.get('trusted_faces'),flush=True)
        return result

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--jobs',type=Path,default=TASK/'provenance/HERO_JOBS.json');parser.add_argument('--limit',type=int);parser.add_argument('--resume',action='store_true');parser.add_argument('--smoke',metavar='JOB_ID')
    args=parser.parse_args();jobs=read(args.jobs)
    if isinstance(jobs,dict):jobs=jobs['jobs']
    if args.smoke:jobs=[j for j in jobs if j['job_id']==args.smoke];assert len(jobs)==1,'SMOKE_JOB_NOT_FOUND'
    if args.limit is not None:jobs=jobs[:args.limit]
    worker=FrozenWorker();results=[]
    for job in jobs:
        results.append(worker.run(job,smoke=bool(args.smoke),resume=args.resume))
        save(TASK/'metrics'/('HERO_SMOKE.json' if args.smoke else 'HERO_RESULTS.json'),results)
    print('HERO_DONE',len(results),sum(r['status']=='SUCCESS' for r in results),flush=True)
    if any(r['status']=='FAILED' for r in results):raise SystemExit(1)

if __name__=='__main__':main()
