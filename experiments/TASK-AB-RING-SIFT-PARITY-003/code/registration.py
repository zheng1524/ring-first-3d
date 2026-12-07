"""Independent-HERO registration under one group scale and one anchor gauge."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,sys,traceback
import numpy as np
from parity_common import TASK,OLD,read,save,sha,array_sha,clean
from contract import required_parent_indices

def transform_cad(vertices,anchor_local_to_common,source_local_to_common):
    T=np.linalg.inv(anchor_local_to_common)@source_local_to_common
    return np.asarray(vertices)@T[:3,:3].T+T[:3,3]

def ledger_cameras(video,ledger,mapping,global_cameras):
    out=np.full((len(ledger),4,4),np.nan)
    for i,f in enumerate(ledger):
        key=(video,int(f['raw_frame']))
        if key in mapping:out[i]=global_cameras[mapping[key]]
    return out

def freeze():
    destination=TASK/'provenance/REGISTRATION_FREEZE.json'
    if destination.exists():
        r=read(destination)
        context_path=TASK/'provenance/REGISTRATION_CONTEXTS.json'
        assert sha(context_path)==r['hashes'][str(context_path)]
        # Regenerate only deterministic small CAD adapters after a fresh checkout.
        for context in read(context_path):
            for record in context['cad'].values():
                p=Path(record['path'])
                if not p.exists():
                    assert sha(record['original_path'])==record['original_sha256']
                    original=np.load(record['original_path']);T=np.asarray(record['local_to_anchor'])
                    V=original['V']@T[:3,:3].T+T[:3,3];p.parent.mkdir(parents=True,exist_ok=True);np.savez_compressed(p,V=V,F=original['F'])
        for p,h in r['hashes'].items():assert sha(p)==h,('REGISTRATION_FREEZE_DRIFT',p)
        print('REGISTRATION_FREEZE_VERIFIED',flush=True);return
    rankpath=TASK/'metrics/GROUP_RANKING.json';ranked=read(rankpath)
    selected=[r for r in ranked if r.get('selected_for_registration')]
    if not selected:selected=[r for r in ranked if r['cross_joint_render_pairs']>0][:3]
    from parity_assets import Assets
    from parity_common import prior_modules
    _,_,solver=prior_modules();kernel=solver.load_frozen();assets=Assets()
    pairs={p['pair_id']:p for p in read(TASK/'provenance/PAIRS.json')};mainjobs={j['job_id']:j for j in read(TASK/'provenance/HERO_JOBS.json')}
    jobs=[];contexts=[];hashes={str(rankpath):sha(rankpath)}
    for rank in selected:
        pair=pairs[rank['representative_pair_id']];base=mainjobs[pair['hero_job_id']];graph=assets.graphs[pair['graph_id']];frames=graph['frames']
        mapping={(f['video'],int(f['raw_frame'])):i for i,f in enumerate(frames)};folder=OLD/'local_results/graphs'/pair['graph_id']
        result=read(folder/'RESULT.json')
        for n in ['RAW_UNSCALED.npz','FRAME_CHECKS.json']:
            hashes[str(folder/n)]=sha(folder/n);assert hashes[str(folder/n)]==result['output_hashes'][n]
        raw=np.load(folder/'RAW_UNSCALED.npz')['c2w'];checks=read(folder/'FRAME_CHECKS.json');po=pair['pose']
        C_A,scale=kernel.metric_scale(raw,pair['A_index'],po['scale_anchor_indices'],po['scale_baseline_mm'])
        np.testing.assert_allclose(scale,po['scale_mm_per_unit'],rtol=0,atol=1e-12)
        anchor=base['source'];native=np.load(anchor['native_depth']);C_anchor=native['c2w'][int(native['reference'])]
        C_global=C_anchor@C_A;T_anchor=np.asarray(anchor['T_local_to_common'])
        videos=[pair['A_video'],pair['B_video']];audit=[];cad_files={}
        for source in sorted([s for s in assets.all_sources.values() if s['group']==pair['group'] and s['case'] in videos],key=lambda s:s['source_id']):
            row=dict(source_id=source['source_id'],video=source['case'],status='NOT_EVALUABLE',reason=None,job_id=None)
            if not source.get('usable'):row['reason']='FROZEN_SOURCE_NOT_USABLE';audit.append(row);continue
            for key,digest in [('native_depth','native_sha256'),('raw_mesh','raw_mesh_sha256'),('selection','selection_sha256')]:
                assert sha(source[key])==source[digest];hashes[source[key]]=source[digest]
            oldnative=np.load(source['native_depth']);reference=int(oldnative['reference']);supports=oldnative['sources'].astype(int).tolist()
            run=Path(source['native_depth']).parents[1];ledger=read(run/'inputs/ledger005.json');raw_frames=[int(ledger[i]['raw_frame']) for i in [reference]+supports]
            assert raw_frames[0]==int(source['target']) and sorted(raw_frames[1:])==sorted(source['support']),'SOURCE_PARENT_IDENTITY_DRIFT'
            _,reason=required_parent_indices(source['case'],raw_frames,mapping,[c['valid'] for c in checks])
            if reason:row['reason']=reason;audit.append(row);continue
            common=frames[mapping[source['case'],int(source['target'])]].get('ring_common_c2w')
            if common is None:row['reason']='HISTORICAL_COMMON_CAMERA_MISSING';audit.append(row);continue
            np.testing.assert_allclose(np.asarray(source['T_local_to_common'])@oldnative['c2w'][reference],common,atol=1e-8,rtol=0)
            # Use canonical shared CAD only after its exact video->anchor frame transform.
            if source['case'] not in cad_files:
                kind='R5' if '_R5_' in source['case'] else 'R10';cadpath=Path('/home/liu/ring_first_3d_workspace/runs/m2f5_unified/cad')/(kind+'.npz');cad=np.load(cadpath)
                V=transform_cad(cad['V'],T_anchor,np.asarray(source['T_local_to_common']));cadout=TASK/'local_results/registration_cad'/pair['group']/(source['case']+'.npz');cadout.parent.mkdir(parents=True,exist_ok=True);np.savez_compressed(cadout,V=V,F=cad['F'])
                cad_files[source['case']]=dict(path=str(cadout),sha256=sha(cadout),original_path=str(cadpath),original_sha256=sha(cadpath),local_to_anchor=np.linalg.inv(T_anchor)@np.asarray(source['T_local_to_common']))
            if source['source_id']==anchor['source_id']:
                jid=base['job_id'];row.update(status='EXISTING_ANCHOR_JOB',job_id=jid)
            else:
                C=ledger_cameras(source['case'],ledger,mapping,C_global);identity=(pair['pair_id'],source['source_id'])
                jid='reg_'+hashlib.sha256(repr(identity).encode()).hexdigest()[:16]
                original_tuple=next(c for c in read(run/'PLAN_FROZEN.json')['legal'] if c['tag']==source['tag'])
                frame_hashes=[dict(raw_frame=int(ledger[i]['raw_frame']),ledger_index=i,**{k:sha(ledger[i][k]) for k in ['RGB_path','Mask_path']}) for i in [reference]+supports]
                jobs.append(dict(job_id=jid,source=source,ledger=ledger,c2w_mm=C,c2w_ring_original=oldnative['c2w'],reference=reference,sources=supports,original_tuple=original_tuple,frame_input_hashes=frame_hashes,graph_id=pair['graph_id'],anchor_source_id=anchor['source_id'],scale_mm_per_unit=scale,scale_anchor_indices=po['scale_anchor_indices'],scale_baseline_mm=po['scale_baseline_mm'],representative_pair_id=pair['pair_id'],camera_gauge='ONE_REPRESENTATIVE_A_RING_LOCAL_FRAME_FOR_ENTIRE_GROUP',ring_depth_allowed_as_sift_input=False,cleaning_CAD_path=cad_files[source['case']]['path'],cleaning_CAD_sha256=cad_files[source['case']]['sha256']))
                row.update(status='READY_FOR_OWN_HERO',job_id=jid)
            audit.append(row)
        A=assets.source(anchor['source_id']);section_y=float(np.median(A['V'][:,1]))
        contexts.append(dict(rank=rank,pair_id=pair['pair_id'],group=pair['group'],videos=videos,anchor_source_id=anchor['source_id'],anchor_ring_local_pose=C_anchor,anchor_common_pose=T_anchor@C_anchor,scaled_sift_A_local=C_A,source_audit=audit,cad=cad_files,section_y_mm=section_y,section_rule='median Y of frozen mainline A vertices, before independent placements',scale_mm_per_unit=scale))
    save(TASK/'provenance/REGISTRATION_JOBS.json',jobs);save(TASK/'provenance/REGISTRATION_CONTEXTS.json',contexts)
    for p in [TASK/'provenance/REGISTRATION_JOBS.json',TASK/'provenance/REGISTRATION_CONTEXTS.json']:hashes[str(p)]=sha(p)
    for context in contexts:
        for cad in context['cad'].values():hashes[cad['path']]=cad['sha256']
    save(destination,dict(selected_groups=[c['group'] for c in contexts],new_jobs=len(jobs),hashes=hashes,frozen_before_registration_inference=True))
    print('REGISTRATION_FROZEN',len(contexts),'GROUPS',len(jobs),'NEW_HERO_JOBS',flush=True)

def infer():
    # Invoke in a fresh process: the official loader owns the module name common.
    from hero_worker import FrozenWorker
    jobs=read(TASK/'provenance/REGISTRATION_JOBS.json');worker=FrozenWorker();rows=[]
    for job in jobs:
        rows.append(worker.run(job,resume=True));save(TASK/'metrics/REGISTRATION_HERO_RESULTS.json',rows)
    if not jobs:save(TASK/'metrics/REGISTRATION_HERO_RESULTS.json',[])
    print('REGISTRATION_HERO_COMPLETE',len(rows),sum(r['status']=='SUCCESS' for r in rows),flush=True)

def draw():
    from parity_assets import Assets
    import trimesh
    assets=Assets();contexts=read(TASK/'provenance/REGISTRATION_CONTEXTS.json');pairs={p['pair_id']:p for p in read(TASK/'provenance/PAIRS.json')}
    spec=importlib.util.spec_from_file_location('old_registration',OLD/'code/registration.py');legacy=importlib.util.module_from_spec(spec);spec.loader.exec_module(legacy)
    from matplotlib.figure import Figure
    outputs=[]
    for ctx in contexts:
        pair=pairs[ctx['pair_id']];graph=assets.graphs[pair['graph_id']];mapping={(f['video'],int(f['raw_frame'])):i for i,f in enumerate(graph['frames'])};HA=np.linalg.inv(np.asarray(ctx['anchor_common_pose']));Hnative=np.linalg.inv(np.asarray(ctx['anchor_ring_local_pose']));methods=['Ring_first','SIFT'];clouds={m:[] for m in methods};sections={m:[] for m in methods};audit=[];bounds=[]
        for planned in ctx['source_audit']:
            row=dict(planned);source=assets.all_sources[row['source_id']]
            if row['job_id'] is None:audit.append(row);continue
            result=read(TASK/'local_results/hero'/row['job_id']/'RESULT.json')
            if result['status']!='SUCCESS':row.update(status='NOT_EVALUABLE',reason=result['reason']);audit.append(row);continue
            assert Path(result['native_path']).is_relative_to(TASK/'local_results/hero')
            assert result['native_path']!=source['native_depth'] and not result['ring_depth_used_for_sift']
            for p,h in result['output_hashes'].items():assert sha(p)==h,p
            ring=assets.source(row['source_id']);Ccommon=np.asarray(graph['frames'][mapping[source['case'],int(source['target'])]]['ring_common_c2w']);Vr=legacy.place(ring['V'],HA@Ccommon);Fr=ring['F']
            evidence=np.load(result['evidence_path']);trusted=evidence['F'][evidence['state']==0];sids,inverse=np.unique(trusted,return_inverse=True)
            Vs=legacy.place(evidence['V'][sids],Hnative);Fs=inverse.reshape(-1,3)
            vi=ctx['videos'].index(row['video']);details={}
            for m,V,F in [('Ring_first',Vr,Fr),('SIFT',Vs,Fs)]:
                ids=np.unique(np.linspace(0,len(V)-1,min(2000,len(V)),dtype=int));clouds[m].append((vi,V[ids]));cut=legacy.section_segments(V,F,ctx['section_y_mm']);sections[m].append((vi,cut));bounds.extend([V.min(0)[None],V.max(0)[None]])
                details[m]=dict(vertices=len(V),faces=len(F),vertices_sha256=array_sha(V),faces_sha256=array_sha(F),section_segments=len(cut))
            row.update(status='PAIRED_SOURCE_INDEPENDENT_GEOMETRIES',reason=None,geometry=details,SIFT_native_path=result['native_path'],SIFT_native_sha256=sha(result['native_path']),Ring_native_path=source['native_depth'],Ring_native_sha256=source['native_sha256']);audit.append(row)
        cameras={'Ring_first':np.array([HA@np.asarray(graph['frames'][i]['ring_common_c2w']) for i in [pair['A_index'],pair['B_index']]]),'SIFT':np.asarray(ctx['scaled_sift_A_local'])[[pair['A_index'],pair['B_index']]]};rings={m:[] for m in methods}
        for label,video in zip(['A','B'],ctx['videos']):
            V=legacy.place(np.load(ctx['cad'][video]['path'])['V'],Hnative)
            for m in methods:rings[m].append((label,V))
            bounds.extend([V.min(0)[None],V.max(0)[None]])
        for cams in cameras.values():bounds.append(cams[:,:3,3])
        lo,hi=legacy.cubic_bounds(bounds);counts={v:dict(total=sum(s['video']==v for s in audit),eligible=sum(s['video']==v and s['status']=='PAIRED_SOURCE_INDEPENDENT_GEOMETRIES' for s in audit)) for v in ctx['videos']};status='COMPLETE_INDEPENDENT_TWO_VIDEO_SURFACES' if all(c['eligible'] for c in counts.values()) else 'NOT_EVALUABLE_TWO_VIDEO_SURFACES'
        bundle=dict(clouds=clouds,sections=sections,cameras=cameras,rings=rings,bounds_low_mm=lo,bounds_high_mm=hi,section_y_mm=ctx['section_y_mm'],videos=ctx['videos'],source_counts=counts,scale_mm_per_unit=ctx['scale_mm_per_unit'],status='COMPLETE_SHARED_TWO_VIDEO_SURFACES' if status.startswith('COMPLETE') else status)
        original=Figure.savefig
        def savefig(fig,*args,**kwargs):
            fig.axes[0].set_title('Ring-first | frozen mainline HERO',fontsize=12);fig.axes[2].set_title('SIFT | independently inferred HERO',fontsize=12)
            fig.texts[-2].set_text('Same source identities, independently inferred geometries; one group scale and gauge; no ICP. Black Rings: shared fixed geometry prior.')
            fig.texts[-1].set_text('3D: up to 2,000 uniformly indexed vertices/source; sections: ALL trusted triangles. Consistency only; independent annotation / true pose: NA.')
            return original(fig,*args,**kwargs)
        Figure.savefig=savefig;path=TASK/'figures/registration'/(ctx['group']+'.png')
        try:display=legacy.figure(ctx['rank'],pair,bundle,path)
        finally:Figure.savefig=original
        outputs.append(dict(group=ctx['group'],rank=ctx['rank']['rank'],representative_pair_id=pair['pair_id'],status=status,source_counts=counts,source_audit=audit,section_y_mm=ctx['section_y_mm'],section_rule=ctx['section_rule'],scale_mm_per_unit=ctx['scale_mm_per_unit'],independent_geometry=True,same_source_identity_subset=True,independent_3D_accuracy='NOT_EVALUABLE',CAD_shared_fixed=True,figure=str(path.relative_to(TASK)),figure_sha256=sha(path),display=display,registration_code_sha256=sha(__file__),group_ranking_sha256=sha(TASK/'metrics/GROUP_RANKING.json')))
        save(TASK/'metrics/REGISTRATION_FIGURES.json',outputs);print('REGISTRATION_FIGURE',ctx['group'],counts,flush=True)
    if not outputs:save(TASK/'metrics/REGISTRATION_FIGURES.json',[])

def main():
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['freeze','infer','draw']);args=p.parse_args();globals()[args.stage]()

if __name__=='__main__':main()
