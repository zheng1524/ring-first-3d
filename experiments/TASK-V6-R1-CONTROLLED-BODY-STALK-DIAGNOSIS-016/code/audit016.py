"""Known-initial-geometry audit; no private target or held observations."""
from context016 import *
from adapter016 import install_control_guard,audit_axial_rays
from ring_first_3d.synthetic.raster import ray_map,rasterize
from context005 import project
from sweep007 import _legacy_jacobian

def audit_controls():
    install_control_guard();rows=[]
    for path in sorted((T/'controls').glob('*/public/SCENE.json')):
        manifest=read(path);p1=dict(np.load(path.parent/'P1.npz'));cad=dict(np.load(path.parent/'RING.npz'));fit=[f for f in manifest['frames'] if f['role']=='FIT']
        for f in [fit[0],fit[-1]]:
            K,C=np.asarray(f['K']),np.asarray(f['C']);a=ray_map(p1['V'],p1['F'],K,C,(360,640));b=rasterize(p1['V'],p1['F'],K,C,(360,640));rg=ray_map(cad['V'],cad['F'],K,C,(360,640))
            common=a['valid']&b['valid']&(a['z']<rg['z']-.05);assert common.any()
            error=np.abs(a['z'][common]-b['z'][common]);yy,xx=np.where(common);ids=np.linspace(0,len(xx)-1,min(32,len(xx))).astype(int)
            ray=audit_axial_rays(K,C,np.c_[xx[ids],yy[ids]],a['z'][yy[ids],xx[ids]])
            X=a['points'][yy[ids[0]],xx[ids[0]]];eps=1e-5;J=_legacy_jacobian()(X,K,C);fd=np.column_stack([(project((X+eps*np.eye(3)[j])[None],K,C)[0][0]-project((X-eps*np.eye(3)[j])[None],K,C)[0][0])/(2*eps) for j in range(3)])
            r=dict(case=manifest['name'],id=f['original_id'],common_visible_pixels_N=int(common.sum()),independent_raster_max_depth_mm=float(error.max()),finite_difference_J_max=float(np.max(abs(J-fd))),camera_and_ring_unchanged=True,point=X.tolist(),**ray)
            assert error.max()<.01 and r['finite_difference_J_max']<1e-5
            rows.append(r)
    save(T/'evidence/CONTROL_PROJECTION_AUDIT.json',dict(status='PASS',known_geometry='public conditional P1; private target not read',rows=rows,limit='Adapter arithmetic only; not a validation of real-world pose or anatomy.'))
    print('016_CONTROL_PROJECTION_PASS',len(rows),flush=True)
