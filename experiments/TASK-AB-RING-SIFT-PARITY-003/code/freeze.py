"""Freeze unchanged pairs and own-camera HERO tuples before new depth inference."""
import hashlib
import numpy as np
from parity_common import TASK,OLD,read,save,sha,prior_modules
from contract import to_ring_gauge,required_parent_indices

def main():
    destination=TASK/'provenance/INPUT_FREEZE.json'
    if destination.exists():
        receipt=read(destination)
        for p,h in receipt['input_hashes'].items():assert sha(p)==h,p
        for p,h in receipt['output_hashes'].items():assert sha(TASK/p)==h,p
        print('IMMUTABLE_FREEZE_VERIFIED');return
    _,_,solver=prior_modules();kernel=solver.load_frozen()
    files=[OLD/'provenance'/n for n in ['PAIRS.json','GRAPHS.json','SOURCES.json','GROUPS.json','VIDEOS.json','FROZEN_COMPLETE.json']]+[OLD/'metrics/PAIR_POSES.json']
    hashes={str(p):sha(p) for p in files}
    pairs=read(files[0]);graphs={g['graph_id']:g for g in read(files[1])};sources={s['source_id']:s for s in read(files[2])}
    poses={p['pair_id']:p for p in read(OLD/'metrics/PAIR_POSES.json')};cache={};jobs={};rows=[]
    for pair in pairs:
        po=poses[pair['pair_id']];row=dict(pair,pose=po,hero_job_id=None,hero_eligibility_reason=None)
        if not po['scale_valid']:
            row['hero_eligibility_reason']=po['reason'];rows.append(row);continue
        s=sources[pair['source_id']];gid=pair['graph_id'];g=graphs[gid]
        if gid not in cache:
            folder=OLD/'local_results/graphs'/gid;r=read(folder/'RESULT.json')
            for name,h in r['output_hashes'].items():assert sha(folder/name)==h;hashes[str(folder/name)]=h
            cache[gid]=(np.load(folder/'RAW_UNSCALED.npz')['c2w'],read(folder/'FRAME_CHECKS.json'))
        raw,checks=cache[gid];mapping={(f['video'],f['raw_frame']):i for i,f in enumerate(g['frames'])}
        native=np.load(s['native_depth']);original_cameras=native['c2w'];reference=int(native['reference']);supports=native['sources'].astype(int).tolist()
        run=__import__('pathlib').Path(s['native_depth']).parents[1];ledger=read(run/'inputs/ledger005.json')
        ordered_raw=[s['target']]+[int(ledger[i]['raw_frame']) for i in supports]
        assert sorted(ordered_raw[1:])==sorted(s['support'])
        indices,reason=required_parent_indices(s['case'],ordered_raw,mapping,[c['valid'] for c in checks])
        if reason:row['hero_eligibility_reason']=reason;rows.append(row);continue
        scaled,factor=kernel.metric_scale(raw,pair['A_index'],po['scale_anchor_indices'],po['scale_baseline_mm'])
        np.testing.assert_allclose(factor,po['scale_mm_per_unit'],atol=1e-12,rtol=0)
        global_C=to_ring_gauge(scaled,original_cameras[reference]);C=np.full(original_cameras.shape,np.nan)
        for i,frame in enumerate(ledger):
            k=(s['case'],int(frame['raw_frame']))
            if k in mapping:C[i]=global_C[mapping[k]]
        np.testing.assert_allclose(C[reference],original_cameras[reference],atol=1e-8,rtol=0)
        assert np.isfinite(C[[reference]+supports]).all()
        identity=(s['source_id'],gid,tuple(po['scale_anchor_indices']))
        jid='hero_'+hashlib.sha256(repr(identity).encode()).hexdigest()[:16];row['hero_job_id']=jid
        if jid not in jobs:
            plan=read(run/'PLAN_FROZEN.json');original_tuple=next(c for c in plan['legal'] if c['tag']==s['tag'])
            frame_hashes=[]
            for i in [reference]+supports:
                f=ledger[i];v={k:sha(f[k]) for k in ['RGB_path','Mask_path']};v.update(raw_frame=int(f['raw_frame']),ledger_index=i);frame_hashes.append(v)
            for key,digest in [('native_depth','native_sha256'),('raw_mesh','raw_mesh_sha256'),('selection','selection_sha256')]:assert sha(s[key])==s[digest];hashes[s[key]]=s[digest]
            for p in [run/'inputs/ledger005.json',run/'PLAN_FROZEN.json']:hashes[str(p)]=sha(p)
            jobs[jid]=dict(job_id=jid,source=s,ledger=ledger,c2w_mm=C,c2w_ring_original=original_cameras,reference=reference,sources=supports,
                original_tuple=original_tuple,frame_input_hashes=frame_hashes,graph_id=gid,anchor_source_id=s['source_id'],scale_mm_per_unit=factor,
                scale_anchor_indices=po['scale_anchor_indices'],scale_baseline_mm=po['scale_baseline_mm'],representative_pair_id=pair['pair_id'],
                camera_gauge='ONE_A_RING_LOCAL_FRAME_FOR_ENTIRE_SIFT_GRAPH',ring_depth_allowed_as_sift_input=False)
        rows.append(row)
    save(TASK/'provenance/HERO_JOBS.json',list(jobs.values()));save(TASK/'provenance/PAIRS.json',rows)
    outputs={str(p.relative_to(TASK)):sha(p) for p in [TASK/'provenance/HERO_JOBS.json',TASK/'provenance/PAIRS.json']}
    save(destination,dict(base_commit='19482fed2d489ebaa104447feffffcd5015ff345',input_hashes=hashes,output_hashes=outputs,
        pairs=len(rows),eligible_pairs=sum(r['hero_job_id'] is not None for r in rows),unique_HERO_jobs=len(jobs),
        frozen_before_new_HERO=True,Ring='frozen M4/R1 raw+trusted results; no oldcase axial correction',
        SIFT='own cameras → original HERO → original mesh → original trusted clean',
        main_visibility='original first-hit CAD rule, common frozen CAD in A camera coordinates',
        noCAD='separate sensitivity',GT='NOT_USED',support_reselection=False))
    print('FROZEN',len(rows),'PAIRS;',len(jobs),'HERO JOBS;',sum(r['hero_job_id'] is not None for r in rows),'ELIGIBLE',flush=True)

if __name__=='__main__':main()
