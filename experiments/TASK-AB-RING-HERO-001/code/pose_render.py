"""Pose-only projection and local-cache cross-video consistency visualization."""
import ast
import hashlib
import subprocess
import numpy as np
import trimesh
import run as r


def local_surfaces(case):
    folder,a,b,surface,frames,hashes=r.load_case(case)
    source=subprocess.check_output(['git','show','01561e9144447205ae9598b61733146006326ed6:experiments/TASK-V6-R1-BASE-FIRST-HERO-ALIGNMENT-003/code/alignment003.py'],cwd=r.ROOT,text=True)
    node=next(x for x in ast.parse(source).body if isinstance(x,ast.FunctionDef) and x.name=='apply_axial')
    ns={'np':np};exec(compile(ast.Module(body=[node],type_ignores=[]),'pinned_alignment003.apply_axial','exec'),ns)
    outputs=[];receipts=[]
    for j,s in enumerate((a,b)):
        V,F,ids=r.f.source_surface(surface,j)
        record=s['record'];meta=record['meta']['source']
        raw=trimesh.load(meta['raw_mesh'],process=False)
        assert r.f.sha(r.Path(meta['native_depth']))==meta['native_sha256']
        native=np.load(meta['native_depth']);C=native['c2w'][int(native['reference'])]
        local=ns['apply_axial'](raw.vertices[ids],C,record['old_bias_mm']+record['increment_mm'])
        T=np.asarray(meta['T_local_to_common'])
        np.testing.assert_allclose(T@C,s['pose'],atol=1e-10,rtol=0)
        error=float(np.max(abs(local@T[:3,:3].T+T[:3,3]-V)))
        assert error<1e-8
        camera=(local-C[:3,3])@C[:3,:3]
        outputs.append(dict(s,V=camera,pose=np.eye(4)))
        receipts.append(dict(source_id=record['source_id'],raw_local_path=meta['raw_mesh'],
                             raw_local_sha256=r.f.sha(r.Path(meta['raw_mesh'])),native_depth_sha256=meta['native_sha256'],
                             original_ids_sha256=r.array_sha(ids),total_frozen_axial_bias_mm=record['old_bias_mm']+record['increment_mm'],
                             local_to_common_used_only_for_validation=T,common_validation_max_error_mm=error,
                             method='local raw original vertices + unchanged pinned apply_axial; native LOCAL reference camera to camera-local',
                             alignment_code_sha256=hashlib.sha256(source.encode()).hexdigest()))
    r.save('provenance/IS48_LOCAL_SURFACES.json',receipts)
    return a,b,outputs


def cross_figure(pose_result):
    from matplotlib import pyplot as plt
    from matplotlib.collections import PolyCollection,LineCollection
    a,b,(local_a,local_b)=local_surfaces('Is48_R5')
    ring_C=np.linalg.inv(a['pose'])@b['pose']
    A=local_a['V'];B=local_b['V']@ring_C[:3,:3].T+ring_C[:3,3]
    candidates=[('Ring-first',A,B)]
    metric=pose_result.get('B_c2w_in_A_mm')
    if metric is not None:
        C=np.asarray(metric);candidates.append(('SIFT + borrowed A scale',A,local_b['V']@C[:3,:3].T+C[:3,3]))
    section_y=float(np.median(A[:,1]));points=np.concatenate([p for _,x,y in candidates for p in (x,y)])
    limits=[]
    for dim in range(3):
        lo,hi=points[:,dim].min(),points[:,dim].max();pad=max((hi-lo)*.08,.2);limits.append((lo-pad,hi+pad))
    fig,axes=plt.subplots(2,2,figsize=(14,10),squeeze=False)
    for col,(name,x,y) in enumerate(candidates):
        for V,F,color in [(x,local_a['F'],'#087fbc'),(y,local_b['F'],'#df721e')]:
            axes[0,col].add_collection(PolyCollection(V[F][:,:,:2],facecolors=color,alpha=.35,linewidths=0))
            mesh=trimesh.Trimesh(V,F,process=False)
            lines=trimesh.intersections.mesh_plane(mesh,[0,1,0],[0,section_y,0])
            if len(lines):axes[1,col].add_collection(LineCollection(lines[:,:,[0,2]],colors=color,linewidths=1.2))
        axes[0,col].axhline(section_y,color='black',lw=1,ls='--')
        axes[0,col].set_title(name+' | blue A / orange B')
        axes[1,col].set_title(f'Identical section: A-camera Y={section_y:.3f} mm')
    for col in range(2):
        axes[0,col].set(xlim=limits[0],ylim=limits[1],xlabel='A-camera X / mm',ylabel='A-camera Y / mm')
        axes[1,col].set(xlim=limits[0],ylim=limits[2],xlabel='A-camera X / mm',ylabel='A-camera Z / mm')
        for row in range(2):axes[row,col].set_aspect('equal');axes[row,col].grid(alpha=.2)
    if metric is None:
        for row in range(2):
            axes[row,1].text(.5,.5,'SIFT: NOT EVALUABLE\n'+str(pose_result.get('reason'))+
                            '\nNo joint placement or metric score',ha='center',va='center',transform=axes[row,1].transAxes,fontsize=10)
    fig.suptitle('Is48 | frozen LOCAL corrected trusted surfaces | consistency only, no GT\nSame camera-local shapes; no extra M4 transform in SIFT assembly',fontsize=13)
    fig.tight_layout(rect=[0,0,1,.94]);fig.savefig(r.TASK/'figures/Is48_R5/CROSS_VIDEO_SECTION.png',dpi=140);plt.close(fig)
    r.save('metrics/IS48_SECTION.json',dict(section_A_camera_y_mm=section_y,axis_limits_mm=limits,
           ring_relative_c2w=ring_C,SIFT_status=pose_result['status'],SIFT_joint_placement=metric is not None,
           source_count=2,metric_interpretation='frozen corrected shape consistency, not independent 3D accuracy',
           frozen_bias_note='historical axial corrections depend on Ring geometry; reused identically, never refit'))


def main():
    rows=[]
    for case in r.CONFIG['cases']:
        folder,a,b,surface,frames,hashes=r.load_case(case)
        result=r.f.read(r.TASK/'local_results/poses'/case/'RESULT.json')
        ring=r.project(a,b,cad=False)
        ring_row=r.measure(case,'1B_Ring_no_CAD',ring,b,'no CAD; same frozen A camera-local surface')
        rows.append(ring_row);r.figure(case,'1B_Ring_no_CAD',a,b,ring,ring_row)
        method='1B_SIFT_A_scale_no_CAD';preds={'1B_Ring_no_CAD':ring}
        if result.get('B_c2w_in_A_mm') is not None:
            A=dict(a,V=(a['V']-a['pose'][:3,3])@a['pose'][:3,:3],pose=np.eye(4))
            B=dict(b,pose=np.asarray(result['B_c2w_in_A_mm']))
            pred=r.project(A,B,cad=False)
            row=r.measure(case,method,pred,b,'no CAD; same frozen A camera-local surface')
            row.update(scale_mm_per_unit=result['scale_mm_per_unit'],frozen_A_baseline_mm=result['frozen_A_baseline_mm'])
            preds[method]=pred;r.figure(case,method,A,B,pred,row)
        else:
            row=r.failed_row(case,method,b,result.get('reason'),'no CAD; same frozen A camera-local surface')
            display=r.measure(case,method+'_failed_display',r.empty_pred(),b,row['visibility'],str(result.get('reason')))
            r.figure(case,method,a,b,r.empty_pred(),display)
        rows.append(row)
        current=[x for x in rows if x['case']==case]
        r.shared_metrics(current,preds,b,list(preds))
        r.montage(case,['1B_Ring_no_CAD',method],name='POSE_COMPARISON')
        r.rows_save('POSE_RENDER',rows)
        print('POSE_RENDER',case,row['status'],flush=True)
        if case=='Is48_R5':cross_figure(result)
    delta=[]
    for case in r.CONFIG['cases']:
        p={x['method']:x for x in rows if x['case']==case};a=p['1B_Ring_no_CAD'];b=p['1B_SIFT_A_scale_no_CAD']
        delta.append(dict(case=case,newer='1B_Ring_no_CAD',older='1B_SIFT_A_scale_no_CAD',**{k:a[k]-b[k] if a.get(k) is not None and b.get(k) is not None else None for k in ['common_pixels','target_coverage','IoU','RGB_MAE_0_255','shared_RGB_MAE_0_255']}))
    r.rows_save('POSE_DELTAS',delta)
