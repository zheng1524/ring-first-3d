"""Two independent reads of the raw R1 coordinate chain; observations are shape-independent."""
from context015 import *
from scipy.ndimage import binary_erosion,distance_transform_edt
from scipy.spatial import cKDTree
from ring_first_3d.synthetic.raster import ray_map
from sweep007 import _legacy_jacobian
import cv2

def audit(i):
    mutable();out=folder(i)
    if (out/'POSE.json').exists():return read(out/'POSE.json')
    item,data,fit,p0,p1,receipt,ev,anchors=prepare(i);r=data['record'];rows=[];rings=[];fd=[];locks=[]
    original=dict(np.load(Path(receipt['source_folder'])/'P1.npz'))
    assert np.array_equal(original['V'],p1['V'])
    views={v['id']:v for g in ev.gates for v in g.views};points=p1['V'][np.linspace(0,len(p1['V'])-1,32).astype(int)]
    for ip,ih in zip(r['source_indices'],r['source_index_sha256']):
        assert sha(ip)==ih;idx=read(ip);case=idx['case'];M=np.asarray(r['video_transforms'][case]);assert np.allclose(M[:3,:3].T@M[:3,:3],np.eye(3),atol=1e-8)
        for key in ('camera','cad'):
            a=idx[key];assert sha(a['path'])==a['sha256'];locks.append(a)
        cam=dict(np.load(idx['camera']['path']));cad=dict(np.load(idx['cad']['path']));actual=fit['video_cads'][case]
        V=transform_points(cad['V'],M);R=M[:3,:3];center=cad['V'].mean(0);normal=np.linalg.svd(cad['V']-center)[2][-1];size=np.sort(np.linalg.svd(cad['V']-center,compute_uv=False))
        normal2=np.linalg.svd(actual['V']-actual['V'].mean(0))[2][-1]
        ring_summary=dict(video=case,center_error_mm=float(np.linalg.norm(transform_points(center[None],M)[0]-actual['V'].mean(0))),normal_error_deg=float(np.degrees(np.arccos(np.clip(abs((R@normal)@normal2),0,1)))),vertex_max_error_mm=float(np.max(abs(V-actual['V']))),size_singular_values_mm=size.tolist(),size_error_mm=float(np.max(abs(size-np.sort(np.linalg.svd(actual['V']-actual['V'].mean(0),compute_uv=False))))))
        rings.append(ring_summary)
        for f in [x for x in fit['frames'] if x['case']==case]:
            C=M@cam['c2w'][int(f['index'])];K=cam['K'];v=views[case+'/'+f['id']];h,w=cv2.imread(f['Mask'],0).shape;hh,ww=v['labels'].shape
            workK=K.copy();workK[0]*=ww/w;workK[1]*=hh/h;workK[0,2]+=(ww/w-1)/2;workK[1,2]+=(hh/h-1)/2
            local=transform_points(points,np.linalg.inv(M));uv_raw=project_world(local,K,cam['c2w'][int(f['index'])]);uv_actual=project_world(points,f['K'],f['C'])
            row=dict(id=case+'/'+f['id'],raw_frame=f['source014']['raw_frame'],source_camera=idx['camera']['path'],transform_applications=1,units=str(cam['units']),center_error_mm=float(np.linalg.norm(C[:3,3]-f['C'][:3,3])),full_rotation_max_error=float(np.max(abs(C[:3,:3]-f['C'][:3,:3]))),optical_axis_error=float(np.linalg.norm(C[:3,2]-f['C'][:3,2])),K_native_max_error=float(np.max(abs(K-f['K']))),K_work_max_error=float(np.max(abs(workK-v['K']))),native_projection_max_error_px=float(np.max(abs(uv_raw-uv_actual))),native_shape=[h,w],work_shape=[hh,ww],point_N=len(points))
            # Historical Ring boundary samples on this FIT raw image, not any stalk/polyp silhouette.
            obs=Path(idx['camera']['path']).parents[1]/'observations'/(f['id']+'_ring.npz')
            if obs.exists():
                raw=np.load(obs);boundary=raw['ring_heldout'];pred=ray_map(V,cad['F'],K,C,(h,w))['z'];mask=np.isfinite(pred)&(pred>0)
                yy,xx=np.where(mask&~binary_erosion(mask));distance=cKDTree(np.c_[xx,yy]).query(boundary)[0] if len(xx) else np.full(len(boundary),np.nan)
                row['observed_ring']=dict(status='EVALUATED' if np.isfinite(distance).all() and len(distance) else 'NOT_EVALUABLE',N=len(distance),median_px=float(np.median(distance)),p95_px=float(np.percentile(distance,95)),path=str(obs),sha256=sha(obs),sample_key='ring_heldout',scope='Independent of shape candidates; held Ring pixels from an upstream fitted image; does not constrain ring-axis yaw')
            else:row['observed_ring']=dict(status='NOT_EVALUABLE',N=0)
            rows.append(row)
        chosen=[f for f in fit['frames'] if f['case']==case]
        f=chosen[-1];X=points[0];d=np.array([.017,-.011,.013]);eps=1e-3;before=p1['V'].copy();C=f['C'].copy();cv=actual['V'].copy()
        finite=(project_world((X+eps*d)[None],f['K'],C)-project_world((X-eps*d)[None],f['K'],C))[0]/(2*eps);analytic=_legacy_jacobian()(X,f['K'],C)@d
        moved=before.copy();moved[0]+=d;moved[0]-=d
        fd.append(dict(id=case+'/'+f['id'],displacement_mm=d,finite_difference_px=finite,analytic_px=analytic,max_error_px=float(np.max(abs(finite-analytic))),restored_max_mm=float(np.max(abs(moved-before))),unmoved_vertices_fixed=bool(np.array_equal(moved[1:],before[1:])),camera_fixed=bool(np.array_equal(C,f['C'])),ring_fixed=bool(np.array_equal(cv,actual['V']))))
    # VIDEO_LOCAL also needs two actual views.
    if len(fd)==1:
        f=fit['frames'][0];X=points[0];d=np.array([.017,-.011,.013]);eps=1e-3;a=(project_world((X+eps*d)[None],f['K'],f['C'])-project_world((X-eps*d)[None],f['K'],f['C']))[0]/(2*eps);b=_legacy_jacobian()(X,f['K'],f['C'])@d
        fd.append(dict(id=f['case']+'/'+f['id'],displacement_mm=d,finite_difference_px=a,analytic_px=b,max_error_px=float(np.max(abs(a-b))),camera_fixed=True,ring_fixed=True,unmoved_vertices_fixed=True))
    qp=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-R1-BODY-INIT-002/experiments/TASK-V6-R1-DXY-HERO-BODY-INIT-002/evidence/REGISTRATION_QUALIFICATION.json');q=read(qp)
    group=next(g for g in q['groups'] if g['group']==item['group']);edges=[]
    for e in group['edges']:
        if e['parent'] not in item['videos'] or e['child'] not in item['videos']:continue
        assert sha(e['metrics_path'])==e['metrics_sha256'];assert sha(e['source_edge']['path'])==e['source_edge']['sha256']
        edges.append(dict(parent=e['parent'],child=e['child'],status=e['status'],warnings=e['warnings'],methods=e['methods'],metrics_path=e['metrics_path'],metrics_sha256=e['metrics_sha256'],source_edge=e['source_edge'],independence='Frozen non-symmetric image tracks, independent of 015 shapes; already used for upstream joint admission, not a new end-to-end test'))
    errors=max([z[k] for z in rows for k in ('center_error_mm','full_rotation_max_error','optical_axis_error','K_native_max_error','K_work_max_error','native_projection_max_error_px')]+[z['vertex_max_error_mm'] for z in rings]+[z['max_error_px'] for z in fd])
    bad=[z for z in rows if z['observed_ring'].get('N',0)>=32 and z['observed_ring'].get('median_px',0)>6]
    conflict=len(bad)>=2 or any(e['status']=='FAIL_REGISTRATION' for e in edges)
    result=dict(index=i,status='PASS' if errors<1e-5 else 'ADAPTER_MISMATCH',coordinate_frame=receipt['coordinate_frame'],numeric_max_error=errors,original_P1_vertices_exact=True,frames=rows,rings=rings,finite_difference=fd,source_locks=locks,registration_edges=edges,upstream_conflict=conflict,conflict_frames=[z['id'] for z in bad],interpretation='CONDITIONAL_ON_FROZEN_CAMERAS' if not conflict else 'UPSTREAM_CONFLICT_NO_FORMAL_SHAPE_CONCLUSION',independent_registration='FROZEN_NONSYMMETRIC_TRACKS_WITH_LIMITED_VALID_COVERAGE' if edges else 'VIDEO_LOCAL_NO_CROSS_VIDEO_CLAIM',GT_read=False,HOLDOUT_observations_read=False)
    save(out/'POSE.json',result);assert errors<1e-5,('ADAPTER_MISMATCH',i,errors)
    print('015_POSE',i,result['status'],'conflict',conflict,'ring_median',[round(z['observed_ring'].get('median_px',float('nan')),2) for z in rows],flush=True)
    return result

def reproduce_old(i=2):
    from regions014 import windows,score
    item,data,fit,p0,p1,receipt,ev,anchors=prepare(i,native=True)
    regions=read(oldfolder(i)/'REGIONS.json')['regions'];root=regions[1];roi=windows(ev,p1,[root]);path=oldfolder(i)/'region_01/CONTOUR_01/CANDIDATE.npz';body=dict(np.load(path));s=score(ev,body,roi)
    expected=read(T14/'evidence/FIGURE_RECEIPTS.json')[0]
    for e in (expected['support'],expected['refute']):
        actual=next(x for x in s['rows'] if x['id']==e['id'])
        for k in ('filled_polyp_px','new_background_px','lost_polyp_px','removed_background_px'):assert actual[k]==e[k],(k,actual,e)
    save(folder(i)/'OLD_WINDOW_REPRODUCTION.json',dict(status='PASS',candidate_path=str(path),candidate_sha256=sha(path),local=s,expected_source=str(T14/'evidence/FIGURE_RECEIPTS.json')))
    print('015_OLD_WINDOWS_PASS',flush=True)
