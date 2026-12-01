"""Thin observed-image/native-depth schema adapter into existing 001/007/008/014 methods."""
from context016 import *
from context005 import rays,project,scene,cast
import observations,cv2

def guarded_numpy_loader(original,blocked,private_roots):
    blocked={str(Path(p).resolve()) for p in blocked};private_roots=[Path(p).resolve() for p in private_roots]
    def guarded(path,*args,**kwargs):
        if isinstance(path,(str,Path)):
            p=Path(path).resolve()
            if str(p) in blocked or any(r==p or r in p.parents for r in private_roots):raise ValueError('EVALUATION_INPUT_FORBIDDEN:'+str(p))
        return original(path,*args,**kwargs)
    return guarded

def install_control_guard():
    blocked=[];private=[]
    for path in (T/'controls').glob('*/public/SCENE.json'):
        private.append(path.parents[1]/'private')
        for f in read(path)['frames']:
            if f['role']!='FIT':blocked.extend(f[k] for k in ['RGB','Mask','native_depth'])
    np.load=guarded_numpy_loader(np.load,blocked,private)
    cv2.imread=guarded_numpy_loader(cv2.imread,blocked,private)
    return dict(blocked_held_files_N=len(blocked),blocked_private_roots=[str(p) for p in private])

def require_fit_role(frame):
    if frame['role']!='FIT':raise ValueError('HOLDOUT_OBSERVATION_FORBIDDEN:'+frame['id'])

def audit_axial_rays(K,C,uv,z):
    K,C,uv,z=map(np.asarray,(K,C,uv,z))
    if not np.allclose(C[:3,:3].T@C[:3,:3],np.eye(3),atol=1e-8) or not np.isclose(np.linalg.det(C[:3,:3]),1):raise ValueError('CAMERA_NOT_RIGID')
    rr=rays(uv,K,C);X=rr[:,:3]+rr[:,3:]*z[:,None];up,zp=project(X,K,C)
    return dict(projection_max_px=float(np.max(abs(up-uv))),axial_max_mm=float(np.max(abs(zp-z))),off_axis_range_minus_axial_mm=float(np.max(np.linalg.norm(X-C[:3,3],axis=1)-z)))

def make_frame(meta,out):
    require_fit_role(meta)
    # Existing frame_data supplies pixel-center rays, fixed sample budget and known-background weights.
    # Synthetic label boundaries are explicitly ideal labels, never a frozen real DXY result.
    original_measure,original_save=observations.measure,observations.save
    observations.measure=lambda *a,**k:dict(available=False,selected=None,status='SYNTHETIC_IDEAL_LABELS_NOT_DXY')
    observations.save=save
    try:
        video=dict(case=meta['case'],ring_radius_mm=meta['ring_radius_mm'],frames=[dict(id=meta['id'],RGB_path=meta['RGB'],Mask_path=meta['Mask'],RGB_SHA256=sha(meta['RGB']),Mask_SHA256=sha(meta['Mask']))])
        out.mkdir(parents=True,exist_ok=True)
        f=observations.frame_data(video,0,np.asarray(meta['C']),np.asarray(meta['K']),out,'FIT')
    finally:observations.measure,observations.save=original_measure,original_save
    f['index']=meta['index'];f['P_full']=f['boundary'].copy();f['boundary_P']=f['boundary'].copy();f['boundary_Q']=np.empty((0,2));f['Q_normals']=np.empty((0,2));f['Q_lo']=np.empty(0);f['Q_hi']=np.empty(0)
    f['source014']=dict(dxy='IDEAL_SYNTHETIC_VISIBLE_BOUNDARY',Q_count=0,raw_frame=meta['raw_frame'],original_frame_ID=meta['original_id'],Q_status='NOT_MEASURED_RING_NEIGHBORHOOD_UNKNOWN')
    return f

def make_source(meta,f):
    require_fit_role(meta)
    labels=cv2.imread(meta['Mask'],0);depth=np.load(meta['native_depth'])['depth_mm'];interior=cv2.erode((labels==1).astype(np.uint8),np.ones((5,5),np.uint8))>0
    yy,xx=np.where(interior&np.isfinite(depth)&(depth>0));ids=observations.pick(np.arange(len(xx)),observations.CFG['depth_samples_per_source']);uv=np.c_[xx[ids],yy[ids]].astype(float);D=depth[yy[ids],xx[ids]];C,K=f['C'],f['K'];rr=rays(uv,K,C);X=rr[:,:3]+rr[:,3:]*D[:,None]
    sid=meta['case']+'__IDEAL_'+meta['id'];source=dict(source_id=sid,reference=meta['index'],target=meta['raw_frame'],support=[],native_depth=meta['native_depth'],case=meta['case'])
    m=dict(case=meta['case'],source_id=sid,reference=meta['index'],raw_target=meta['raw_frame'],support=[],source=source,source_files=[dict(path=meta['Mask'],sha256=sha(meta['Mask']))],trusted_candidate_N=len(ids),candidate_N=len(ids),observation_type='SYNTHETIC_IDEAL_AXIAL_MM_NOT_HERO',native_K=K.tolist())
    return dict(rays=rr,D=D,uv=uv,RGB_uv=uv.copy(),native_pixel_id=yy[ids]*labels.shape[1]+xx[ids],original_face_id=np.full(len(ids),-1),raw_X=X,bg_X=np.empty((0,3)),bg_pixel_id=np.empty(0,int),bg_distance_px=np.empty(0),C=C,K=K,meta=m)

def load_control(name,depth=True):
    root=T/'controls'/name;manifest=read(root/'public/SCENE.json');p1=dict(np.load(root/'public/P1.npz'));cad=dict(np.load(root/'public/RING.npz'))
    metas=[m for m in manifest['frames'] if m['role']=='FIT'];frames=[make_frame(m,root/'adapted'/m['case']) for m in metas];sources=[make_source(m,f) for m,f in zip(metas,frames)] if depth else []
    template=read(root/'public/TEMPLATE.json')
    fit=dict(template,body=p1,uncut=p1,frames=frames,sources=sources,cad=cad,video_cads={f['case']:cad for f in frames},bias=np.zeros(len(sources)))
    anchors=c15.ENV['select_anchors'](c15.ENV['RawDomain'](fit))
    ev=c15.growth.evidence_for(fit,p1)
    audit=[]
    for m,f in zip(metas,frames):
        q=f['boundary'][::max(1,len(f['boundary'])//8)];a=audit_axial_rays(f['K'],f['C'],q,np.full(len(q),20.));assert a['projection_max_px']<1e-7 and a['axial_max_mm']<1e-7
        audit.append(dict(id=m['original_id'],**a,known_grid_N=len(f['uv']),P_N=len(f['P_full']),Q_status=f['source014']['Q_status']))
    save(root/'adapted/INPUT_MAPPING.json',dict(condition=manifest['condition'],initialization=manifest['initialization'],FIT_N=len(frames),HOLDOUT_N=sum(m['role']=='HOLDOUT' for m in manifest['frames']),rows=audit,depth='SYNTHETIC_IDEAL_AXIAL_MM' if depth else 'MISSING_BY_ABLATION',source_N=len(sources),anchors=anchors['coverage'],GT_read=False,HOLDOUT_read=False,pixel_centers='integer centers; original 001 rays and 008 resize_K',camera='declared ideal/frozen camera condition; no pose optimization',baseline_hash=sha(root/'public/P1.npz')))
    return manifest,fit,p1,ev,anchors
