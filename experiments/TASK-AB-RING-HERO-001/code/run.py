"""Compose frozen loaders/render/evaluation with task-only boundary adapters."""
from pathlib import Path
import argparse
import csv
import importlib.util
import json
import sys
import traceback
from contextlib import contextmanager
import cv2
import numpy as np
from PIL import Image
from adapters import array_sha, intersect_plane, plane_homography, warp_prediction

TASK = Path(__file__).resolve().parents[1]
ROOT = TASK.parents[1]
FROZEN = ROOT / 'experiments/TASK-AB-FROZEN-HERO-REPROJECTION-001'
spec = importlib.util.spec_from_file_location('frozen', FROZEN / 'code/render_frozen_pairs.py')
f = importlib.util.module_from_spec(spec); spec.loader.exec_module(f)
from ring_first_3d.mainline.native import rgb as sift
CONFIG = f.read(TASK / 'config.json')
HISTORY = {r['case']: r for r in f.read(FROZEN / 'metrics/RESULTS.json')}


def clean(x):
    if isinstance(x, dict): return {str(k): clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [clean(v) for v in x]
    if isinstance(x, np.ndarray): return clean(x.tolist())
    if isinstance(x, (np.integer, np.bool_)): return x.item()
    if isinstance(x, (float, np.floating)): return float(x) if np.isfinite(x) else None
    if isinstance(x, Path): return str(x)
    return x


def save(path, data):
    p = TASK / path; p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(clean(data), ensure_ascii=False, indent=2, allow_nan=False)+'\n')


def rows_save(name, rows):
    save('metrics/'+name+'.json', rows)
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with (TASK / ('metrics/'+name+'.csv')).open('w') as out:
        writer = csv.DictWriter(out, keys, lineterminator="\n"); writer.writeheader()
        for row in rows:
            writer.writerow({k: json.dumps(clean(v), ensure_ascii=False) if isinstance(v, (dict, list)) else clean(v) for k,v in row.items()})


def load_case(case):
    folder = f.CASES[case]
    selected = f.read(folder/'registration/SELECTED.json')
    frames = f.read(folder/'FRAMES.json')
    surface = np.load(folder/'AB_SURFACE.npz', allow_pickle=False)
    cameras = np.load(folder/'AB_CAMERAS.npz', allow_pickle=False)['C']
    hashes = {}
    for path, digest in HISTORY[case]['source_hashes'].items():
        actual = f.sha(Path(path)); assert actual == digest, ('FROZEN_HASH_DRIFT', path)
        hashes[path] = actual
    a = f.prepare(case, folder, selected, frames, surface, cameras, 0, hashes)
    b = f.prepare(case, folder, selected, frames, surface, cameras, 1, hashes)
    return folder, a, b, surface, frames, hashes


@contextmanager
def without_cad():
    original = f.original.cad_scene
    empty = f.original.o3d.t.geometry.RaycastingScene(nthreads=2)
    f.original.cad_scene = lambda _: empty
    try: yield
    finally: f.original.cad_scene = original


def project(a, b, cad=True):
    if cad: return f.project(a, b)
    with without_cad(): return f.project(a, b)


def prediction_save(case, method, pred):
    dest = TASK/'local_results/predictions'/case
    dest.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(dest/(method+'.npz'), **pred)
    Image.fromarray(pred['valid'].astype(np.uint8)*255).save(dest/(method+'_support.png'))
    return array_sha(pred['valid'])


def measure(case, method, pred, b, visibility, status='SUCCESS'):
    m, _, _ = f.score(pred, b)
    union = m['target_Polyp_pixels'] + m['predicted_outside_target_pixels']
    m.update(case=case, method=method, status=status, visibility=visibility,
             IoU=m['common_pixels']/union if union else None,
             support_sha256=prediction_save(case, method, pred),
             raw_denominator=m['target_Polyp_pixels'],
             GT_status='NOT_USED', independent_point_error_px=None,
             independent_point_status='NA_NO_VERIFIED_UNUSED_NON_RING_CORRESPONDENCES')
    return m


def empty_background():
    return dict(rgb=np.zeros((360,640,3)), valid=np.zeros((360,640),bool),
                cad_visible=np.zeros((360,640),bool),
                stats=dict(displayed_background_pixels=0, visible_B_Ring_CAD_pixels=0))


def figure(case, method, a, b, pred, metrics, background=None):
    from matplotlib.figure import Figure
    original = Figure.savefig
    def decorated(fig, *args, **kwargs):
        fig._suptitle.set_text(case+' | '+method+' | '+metrics['status'])
        fig.axes[2].set_title('A to B prediction | '+metrics['visibility'], fontsize=10)
        fig.axes[3].set_title('B / A-to-B 50% overlay', fontsize=11)
        fig.texts[-1].set_text('GT not used; full uncropped B Mask denominator; no independent target depth. '+
                             ('2D homography: no metric scale.' if method.startswith('1A') else '5 mm scale uses predicted median axial depth.'))
        return original(fig, *args, **kwargs)
    Figure.savefig = decorated
    try:
        _, mae, common = f.score(pred, b)
        f.figure(case,a,b,pred,metrics,mae,common,background or empty_background(),
                 TASK/'figures'/case/(method+'.png'))
    finally: Figure.savefig = original


def freeze():
    records = []
    raw_root=Path('/home/liu/ring_first_3d_workspace/runs/v6_r1_full_b_001')
    launch=f.read(raw_root/'LAUNCH.json');executed_config=Path(launch['command'][-1])
    assert f.sha(executed_config)==launch['config_sha256']
    manifest=Path(f.read(executed_config)['manifest'])
    assert f.sha(manifest)==f.read(raw_root/'RUN_IDENTITY.json')['manifest_sha256']
    raw_by={v['case']:v for v in f.read(manifest)['videos']}
    raw_videos={}
    for row in HISTORY.values():
        for video in (row['A_video'],row['B_video']):
            if video in raw_videos: continue
            rec=raw_by[video]
            actual=f.sha(Path(rec['raw_path']));assert actual==rec['raw_sha256']
            raw_videos[video]=dict(rec,verified_sha256=actual)
    for case in CONFIG['cases']:
        try:
            folder,a,b,surface,frames,hashes = load_case(case)
            indices = TASK/'provenance'/(case+'_trusted_indices.npz')
            np.savez_compressed(indices, face_ids=np.flatnonzero(surface['face_source']==0),
                                original_vertex_id=surface['original_vertex_id'],
                                vertex_source=surface['vertex_source'], F=surface['F'])
            records.append(dict(case=case, folder=folder, image_hw=[360,640],
                                pixel_convention='integer index pixel centers; x right y down; c2w OpenCV positive axial Z; world mm',
                                A=a['record'], B=b['record'], frames=frames,
                                K_A=a['K'], K_B=b['K'], C_A=a['pose'], C_B=b['pose'],
                                A_ring=a['ring'], B_ring=b['ring'],
                                trusted_index_path=indices.relative_to(TASK), trusted_index_sha256=f.sha(indices),
                                shared_parent_frames=HISTORY[case]['shared_parent_frames'],
                                transform='IDENTITY_ALREADY_COMMON', hashes=hashes))
        except Exception as ex:
            records.append(dict(case=case,status='NOT_EVALUABLE',reason=repr(ex),traceback=traceback.format_exc()))
    save('provenance/FROZEN_INPUTS.json', dict(config=CONFIG,config_sha256=f.sha(TASK/'config.json'),
         raw_manifest=str(manifest),raw_manifest_sha256=f.sha(manifest),raw_videos=raw_videos,
         starting_sha='a105ccc36d05dff40ae41cffe93645027b63f474',
         dependencies=dict(R1='29874fe61f59c429fb83d2377ab707c847992ef8',M4='80d00ad3530abfd782e27a2c1981a272bf9739e',
                           publication='e42c759caa9296485d1b2e47406f1fcf02bade26'), cases=records))


def replay():
    freeze()
    rows=[]
    for case in CONFIG['cases']:
        try:
            folder,a,b,surface,frames,hashes=load_case(case)
            for name,source,target in [('A_to_A',a,a),('B_to_B',b,b),('A_to_B',a,b)]:
                pred=project(source,target)
                metrics=measure(case,'historical_'+name,pred,target,'original target CAD')
                old=HISTORY[case]['A_to_B'] if name=='A_to_B' else HISTORY[case]['self_checks'][name]
                differences={k:dict(old=v,new=metrics.get(k)) for k,v in old.items()
                             if metrics.get(k)!=v and not (isinstance(v,float) and np.isclose(v,metrics.get(k),atol=1e-10,rtol=0))}
                rows.append(dict(case=case,projection=name,status='EXACT_NUMERICAL_MATCH' if not differences else 'MISMATCH',
                                 historical=old,new=metrics,differences=differences))
                if name=='A_to_B':
                    background=f.dense_background(a,b,pred,folder,hashes)
                    _,mae,common=f.score(pred,b)
                    dest=TASK/'figures'/case/'historical.png'
                    f.figure(case,a,b,pred,metrics,mae,common,background,dest)
                    rows[-1].update(figure_sha256=f.sha(dest),historical_figure_sha256=HISTORY[case]['figure_sha256'])
            print('REPLAY',case,rows[-1]['status'],flush=True)
        except Exception as ex:
            rows.append(dict(case=case,status='NOT_EVALUABLE',reason=repr(ex),traceback=traceback.format_exc()))
        rows_save('HISTORICAL_REPLAY',rows)


def ring_plane(a):
    T=np.asarray(a['record']['meta']['source']['T_local_to_common'])
    origin=T[:3,3]; normal=T[:3,2]
    ring=np.load(a['ring'])['V']
    local=(ring-origin)@T[:3,:3]
    # CAD is the symmetric torus around LOCAL z=0; do not use B CAD for A plane.
    assert abs(np.median(local[:,2]))<1e-6
    return origin,normal


def shifted_source(a, origin, normal):
    uv,_=f.original.vis.project_camera(a['V'],a['K'],a['pose'])
    V,good=intersect_plane(uv,a['K'],a['pose'],origin,normal)
    face_good=good[a['F']].all(1)
    # Keep original indexing. Unused invalid vertices are finite placeholders only.
    V[~good]=a['pose'][:3,3]
    return dict(a,V=V,F=a['F'][face_good]),dict(invalid_vertices=int((~good).sum()),
          invalid_faces=int((~face_good).sum()),valid_vertex_sha256=array_sha(good)),good


def sift_homography(case,a,b):
    assert CONFIG['sift']==dict(nfeatures=6000,contrastThreshold=.01,mutual_ratio=.72), 'Frozen SIFT defaults changed'
    cv2.setRNGSeed(CONFIG['seed'])
    fa=sift.features(a['rgb'],np.zeros((360,640),np.uint8))
    fb=sift.features(b['rgb'],np.zeros((360,640),np.uint8))
    pairs=sift.mutual(fa['des'],fb['des'])
    ij=np.array([(i,j) for i,j,d in pairs],int).reshape(-1,2)
    p,q=fa['xy'][ij[:,0]],fb['xy'][ij[:,1]]
    c=CONFIG['homography']; H=None; mask=np.zeros(len(p),bool); reason='FEWER_THAN_FOUR_MATCHES'
    if len(p)>=4:
        H,inliers=cv2.findHomography(p,q,cv2.RANSAC,c['threshold_pixels'],maxIters=c['max_iterations'],confidence=c['confidence'])
        if inliers is not None: mask=inliers.ravel().astype(bool)
        reason='SOLVER_FAILED'
    areas=[float(cv2.contourArea(cv2.convexHull(v[mask].astype(np.float32)))) if mask.sum()>=3 else 0. for v in (p,q)]
    success=(H is not None and np.isfinite(H).all() and abs(np.linalg.det(H))>1e-12 and
             mask.sum()>=c['minimum_inliers'] and mask.mean()>=c['minimum_inlier_fraction'] and min(areas)>=c['minimum_hull_area_pixels'])
    if H is not None and not success: reason='INLIER_COUNT_FRACTION_OR_SPATIAL_DISTRIBUTION_GATE'
    record=dict(matches=len(p),inliers=int(mask.sum()),hull_areas_px=areas,H=H,
                status='SUCCESS' if success else reason,config=c)
    dest=TASK/'local_results/homography';dest.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(dest/(case+'.npz'),xy_A=p,xy_B=q,inliers=mask,H=H if H is not None else np.full((3,3),np.nan))
    save('metrics/homography/'+case+'.json',record)
    canvas=np.concatenate([a['rgb'],b['rgb']],axis=1).copy()
    for x,y,ok in zip(p,q,mask):
        color=(0,200,0) if ok else (235,60,60)
        cv2.line(canvas,tuple(np.rint(x).astype(int)),tuple(np.rint(y+[640,0]).astype(int)),color,1,cv2.LINE_AA)
    Image.fromarray(canvas).save(TASK/'figures'/case/'1A_SIFT_matches.png')
    return H if success else None,record


def shared_metrics(rows,preds,b,methods):
    available=[m for m in methods if m in preds]
    common=(b['labels']==1).copy()
    for m in available: common &= preds[m]['valid']
    for row in rows:
        if row['method'] in available:
            err=np.abs(preds[row['method']]['RGBA'][:,:,:3].astype(float)-b['rgb']).mean(2)
            row.update(shared_conditions=available,shared_common_pixels=int(common.sum()),
                       shared_RGB_MAE_0_255=float(err[common].mean()) if common.any() else None)


def failed_row(case,method,b,reason,visibility):
    return dict(case=case,method=method,status='NOT_EVALUABLE',reason=reason,visibility=visibility,
                target_Polyp_pixels=int((b['labels']==1).sum()),prediction_valid_pixels=None,
                common_pixels=None,uncovered_target_pixels=None,predicted_outside_target_pixels=None,
                target_coverage=None,outside_target_fraction_prediction=None,IoU=None,RGB_MAE_0_255=None)


def empty_pred():
    return dict(RGBA=np.zeros((360,640,4),np.uint8),valid=np.zeros((360,640),bool),
                z_mm=np.full((360,640),np.inf),known_CAD_z_mm=np.full((360,640),np.inf))


def controls():
    assert (TASK/'provenance/FROZEN_INPUTS.json').is_file(), 'Run replay/freeze first'
    assert f.read(TASK/'provenance/FROZEN_INPUTS.json')['config_sha256']==f.sha(TASK/'config.json')
    all_rows=[];checks=[];deltas=[]
    for case in CONFIG['cases']:
        try:
            folder,a,b,surface,frames,hashes=load_case(case)
            origin,normal=ring_plane(a)
            self_pred=project(a,a,cad=False)
            support=self_pred['valid'] & (a['labels']==1)
            yy,xx=np.nonzero(support)
            rays=np.c_[xx,yy,np.ones(len(xx))]@np.linalg.inv(a['K']).T@a['pose'][:3,:3].T
            P=a['pose'][:3,3]+rays*self_pred['z_mm'][support,None]
            offset=float(np.median((P-origin)@normal))
            plane,pc,pg=shifted_source(a,origin,normal)
            shifted,sc,sg=shifted_source(a,origin+offset*normal,normal)
            sources={'2_ring_plane':plane,'2_shifted_plane':shifted,'2_HERO':a}
            masks={name:project(src,a,cad=False)['valid'] for name,src in sources.items()}
            common_a=np.logical_and.reduce(list(masks.values()))
            H=plane_homography(a['K'],a['pose'],b['K'],b['pose'],origin,normal)
            uv,_=f.original.vis.project_camera(a['V'],a['K'],a['pose'])
            puv,_=f.original.vis.project_camera(plane['V'][pg],b['K'],b['pose'])
            h=np.c_[uv[pg],np.ones(pg.sum())]@H.T
            maxdiff=float(np.max(abs(h[:,:2]/h[:,2:]-puv)))
            assert maxdiff<1e-7
            Hs,hs=sift_homography(case,a,b)
            preds={'1A_ring_H':warp_prediction(a['rgb'],support,H)}
            if Hs is not None: preds['1A_SIFT_H']=warp_prediction(a['rgb'],support,Hs)
            preds.update({method:project(src,b) for method,src in sources.items()})
            preds['1B_Ring_no_CAD']=project(a,b,cad=False)
            rows=[]
            for method,pred in preds.items():
                visibility='no CAD; shared 2D inverse mapper' if method.startswith('1A') else 'no CAD; same trusted A triangles' if method.startswith('1B') else 'original B-video CAD first hit'
                row=measure(case,method,pred,b,visibility)
                row.update(camera_baseline_mm=HISTORY[case]['camera_baseline_mm'],optical_axis_angle_deg=HISTORY[case]['optical_axis_angle_deg'])
                if method.startswith('2'): row['plane_offset_mm']=offset if method=='2_shifted_plane' else 0 if method=='2_ring_plane' else None
                rows.append(row); figure(case,method,a,b,pred,row)
            if Hs is None:
                row=failed_row(case,'1A_SIFT_H',b,hs['status'],'no CAD; shared 2D inverse mapper');rows.append(row)
                display=measure(case,'1A_SIFT_H_failed_display',empty_pred(),b,row['visibility'],hs['status'])
                figure(case,'1A_SIFT_H',a,b,empty_pred(),display)
            for methods in [('1A_ring_H','1A_SIFT_H'),tuple(sources)]: shared_metrics(rows,preds,b,methods)
            by={r['method']:r for r in rows}
            for newer,older in [('1A_ring_H','1A_SIFT_H'),('2_HERO','2_shifted_plane'),('2_shifted_plane','2_ring_plane')]:
                deltas.append(dict(case=case,newer=newer,older=older,**{k:by[newer][k]-by[older][k] if by[newer].get(k) is not None and by[older].get(k) is not None else None for k in ['common_pixels','target_coverage','IoU','RGB_MAE_0_255','shared_RGB_MAE_0_255']}))
            hashes_before={m:array_sha(p['valid']) for m,p in preds.items()}
            changed=dict(b,labels=np.roll(b['labels'],137,axis=1))
            for p in preds.values(): f.score(p,changed)
            assert hashes_before=={m:array_sha(p['valid']) for m,p in preds.items()}
            # Regenerate after permutation: target labels are absent from projection API.
            for m,s in sources.items(): assert array_sha(project(s,changed)['valid'])==hashes_before[m]
            equal=all(np.array_equal(v,masks['2_HERO']) for v in masks.values())
            check=dict(case=case,plane_origin_common=origin,plane_normal_common=normal,plane_source=a['ring'],
                       median_offset_mm=offset,median_sample_count=len(P),median_source='equal-weight A-valid polyp pixels',
                       ray_homography_max_pixel_error=maxdiff,A_support_pixels={m:int(v.sum()) for m,v in masks.items()},
                       A_support_hashes={m:array_sha(v) for m,v in masks.items()},A_support_exact_equal=equal,
                       common_A_pixels=int(common_a.sum()),invalid_ring=pc,invalid_shifted=sc,
                       mask_permutation_prediction_invariant=True,B_curve_used_in_prediction=False)
            if not equal:
                # Exact common-A restriction via original hit face/barycentrics mapped to A;
                # retains native triangle first hits, then applies the same source domain gate.
                for m in sources:
                    pred={k:v.copy() for k,v in preds[m].items()}
                    valid=pred['valid']; ids=pred['face_id'][valid]; bary=pred['source_barycentric'][valid]
                    src=sources[m]; weights=np.c_[1-bary.sum(1),bary]
                    hit=(src['V'][src['F'][ids]]*weights[:,:,None]).sum(1)
                    pix,_=f.original.vis.project_camera(hit,a['K'],a['pose'])
                    pix=np.rint(pix).astype(int); inside=(pix[:,0]>=0)&(pix[:,0]<640)&(pix[:,1]>=0)&(pix[:,1]<360)
                    keep=np.zeros(len(pix),bool); keep[inside]=common_a[pix[inside,1],pix[inside,0]]
                    gate=valid.copy();gate[valid]=keep;pred['valid']=gate;pred['RGBA'][~gate]=0
                    method=m+'_common_A';preds[method]=pred
                    row=measure(case,method,pred,b,'B CAD + identical common-A pixel domain')
                    row['original_A_support_pixels']=int(masks[m].sum());rows.append(row)
                    figure(case,method,a,b,pred,row)
                shared_metrics(rows,preds,b,[m+'_common_A' for m in sources])
                paired={r['method']:r for r in rows}
                for newer,older in [('2_HERO_common_A','2_shifted_plane_common_A'),('2_shifted_plane_common_A','2_ring_plane_common_A')]:
                    deltas.append(dict(case=case,newer=newer,older=older,**{k:paired[newer][k]-paired[older][k] if paired[newer].get(k) is not None and paired[older].get(k) is not None else None for k in ['common_pixels','target_coverage','IoU','RGB_MAE_0_255','shared_RGB_MAE_0_255']}))
            checks.append(check);all_rows.extend(rows)
            rows_save('CONTROLS',all_rows);rows_save('PAIRED_DELTAS',deltas);save('metrics/DEPTH_CHECKS.json',checks)
            print('CONTROLS',case,'offset',round(offset,4),'A equal',equal, 'SIFT',hs['status'],flush=True)
            montage(case,['1A_ring_H','1A_SIFT_H','2_ring_plane','2_shifted_plane','2_HERO']+
                    ([] if equal else [m+'_common_A' for m in sources]))
        except Exception as ex:
            reason=repr(ex)
            for method in ['1A_ring_H','1A_SIFT_H','2_ring_plane','2_shifted_plane','2_HERO','1B_Ring_no_CAD']:
                all_rows.append(dict(case=case,method=method,status='NOT_EVALUABLE',reason=reason,
                                     target_coverage=None,IoU=None,RGB_MAE_0_255=None))
            save('logs/'+case+'_CONTROL_FAILURE.json',dict(reason=reason,traceback=traceback.format_exc()))
            rows_save('CONTROLS',all_rows)
            print('CONTROL_FAILURE',case,reason,flush=True)



def montage(case,methods,name='ALL_CONDITIONS'):
    pictures=[Image.open(TASK/'figures'/case/(m+'.png')).convert('RGB') for m in methods]
    w,h=pictures[0].size
    out=Image.new('RGB',(w*len(pictures),h),'white')
    for i,p in enumerate(pictures): out.paste(p,(i*w,0))
    out.save(TASK/'figures'/case/(name+'.png'))
    out.thumbnail((2400,2400));out.save(TASK/'figures'/case/(name+'_PREVIEW.png'))


def audit():
    replay=f.read(TASK/'metrics/HISTORICAL_REPLAY.json')
    assert len(replay)==15 and all(r['status']=='EXACT_NUMERICAL_MATCH' for r in replay)
    checks=f.read(TASK/'metrics/DEPTH_CHECKS.json')
    assert len(checks)==5 and all(r['mask_permutation_prediction_invariant'] and r['ray_homography_max_pixel_error']<1e-7 for r in checks)
    rows=f.read(TASK/'metrics/CONTROLS.json')
    pose_path=TASK/'metrics/POSE_RENDER.json'
    assert pose_path.is_file(), 'INCOMPLETE: 1B pose rendering has not run'
    pose_rows=f.read(pose_path)
    assert {(r['case'],r['method']) for r in pose_rows}=={(c,m) for c in CONFIG['cases'] for m in ['1B_Ring_no_CAD','1B_SIFT_A_scale_no_CAD']}
    rows+=pose_rows
    assert {(r['case'],r['method']) for r in rows if r['method'].startswith('1A_')}=={(c,m) for c in CONFIG['cases'] for m in ['1A_ring_H','1A_SIFT_H']}
    assert {(r['case'],r['method']) for r in rows if r['method'].startswith('2_')}=={(c,m) for c in CONFIG['cases'] for m in ['2_ring_plane','2_shifted_plane','2_HERO','2_ring_plane_common_A','2_shifted_plane_common_A','2_HERO_common_A']}
    for row in rows:
        if row['status']!='SUCCESS':continue
        assert row['common_pixels']+row['uncovered_target_pixels']==row['target_Polyp_pixels']
        assert row['common_pixels']+row['predicted_outside_target_pixels']==row['prediction_valid_pixels']
        pred=np.load(TASK/'local_results/predictions'/row['case']/(row['method']+'.npz'))
        assert array_sha(pred['valid'])==row['support_sha256']
        _,_,b,_,_,_=load_case(row['case'])
        recomputed,_,_=f.score(pred,b)
        for key,value in recomputed.items():
            if key in row:
                assert row[key]==value or (isinstance(value,float) and np.isclose(row[key],value,atol=1e-10,rtol=0)), (row['case'],row['method'],key)
        assert (TASK/'figures'/row['case']/(row['method']+'.png')).is_file()
    for case in CONFIG['cases']:
        for method in ['1A_SIFT_H','1B_SIFT_A_scale_no_CAD']:
            assert (TASK/'figures'/case/(method+'.png')).is_file()
        pose=f.read(TASK/'local_results/poses'/case/'RESULT.json')
        assert pose['adapter_sha256']==f.sha(TASK/'code/sift_pose.py')
    deltas=f.read(TASK/'metrics/PAIRED_DELTAS.json')
    assert len(deltas)==25
    final_rows=[row for row in rows[:len(rows)-len(pose_rows)] if not row['method'].startswith('1B')]+pose_rows
    final_rows.sort(key=lambda r:(CONFIG['cases'].index(r['case']),r['method']))
    rows_save('ALL_METHODS',final_rows)
    save('metrics/AUDIT.json',dict(historical_checks=len(replay),depth_checks=len(checks),metric_rows=len(rows),
                                  all_count_identities=True,prediction_hashes_verified=True))
    print('AUDIT_OK',len(rows),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['replay','controls','pose_render','audit']);args=p.parse_args()
    receipt=dict(stage=args.stage,config_sha256=f.sha(TASK/'config.json'),code_sha256={str(x.relative_to(TASK)):f.sha(x) for x in sorted((TASK/'code').glob('*.py'))},status='STARTED')
    save('provenance/EXECUTION_'+args.stage+'.json',receipt)
    if args.stage=='pose_render':
        from pose_render import main
        main()
    else: globals()[args.stage]()
    receipt['status']='FINISHED';save('provenance/EXECUTION_'+args.stage+'.json',receipt)
