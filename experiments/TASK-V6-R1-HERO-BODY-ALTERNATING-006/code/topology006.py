"""006 added material triangles with an explicit shared-edge root.

This is a small new topology adapter, not the historical same-topology 018
StalkChart. Historical bac3fc89 used an embedded spline sweep and Blender exact
Boolean; its STEP024-specific seed and remeshed IDs are not reused here.
Only FIT observations may propose a seed. A seed is an inferred protrusion
candidate, never a verified anatomical stalk. The caller must run the unchanged
complete-domain projection/CAD/mesh gates before accepting any candidate.
"""
import numpy as np
from scipy.spatial import cKDTree


def extrude_stalk(V, F, F_solid, cap, face_id, vector, rings=3, tip_scale=.55):
    """Replace one material face by a tapered 3-sided tube plus terminal face.

    Original vertices are unchanged, the attachment uses exactly the original
    three vertex IDs, and the old root triangle is removed (no internal shell).
    ``face_id`` indexes material F. Return (new body fields, provenance arrays).
    Positive outward normal projection is required. Self intersections against
    the rest of Body and Ring are deliberately left to the real caller's gates.
    """
    V=np.asarray(V,float); F=np.asarray(F,np.int64); S=np.asarray(F_solid,np.int64)
    cap=np.asarray(cap,bool); vector=np.asarray(vector,float)
    if V.ndim!=2 or V.shape[1:]!=(3,) or F.ndim!=2 or F.shape[1:]!=(3,) or S.ndim!=2 or S.shape[1:]!=(3,):
        raise ValueError('INVALID_MESH_SHAPE')
    if cap.shape!=(len(S),) or not 0<=int(face_id)<len(F):raise ValueError('INVALID_FACE_OR_CAP')
    if not isinstance(rings,(int,np.integer)) or rings<1 or not 0<tip_scale<=1:raise ValueError('INVALID_RINGS_OR_TAPER')
    if vector.shape!=(3,) or not np.isfinite(vector).all() or not np.isfinite(V).all():raise ValueError('NONFINITE_VECTOR_OR_VERTEX')
    root=F[int(face_id)]; tri=V[root]; center=tri.mean(0)
    normal=np.cross(tri[1]-tri[0],tri[2]-tri[0]); area2=np.linalg.norm(normal)
    if area2<1e-10:raise ValueError('DEGENERATE_ROOT_FACE')
    normal/=area2
    if np.dot(vector,normal)<=1e-6:raise ValueError('NONOUTWARD_OR_ZERO_EXTRUSION')
    matches=np.flatnonzero(np.all(np.sort(S,axis=1)==np.sort(root),axis=1))
    if len(matches)!=1 or cap[matches[0]]:raise ValueError('ROOT_NOT_UNIQUE_MATERIAL_FACE')
    solid_id=int(matches[0]); solid_root=S[solid_id]
    if not any(np.array_equal(np.roll(solid_root,k),root)for k in range(3)):raise ValueError('ROOT_WINDING_MISMATCH')
    additions=[]; loops=[root.copy()]
    for k in range(1,rings+1):
        u=k/rings; radius_scale=1-u*(1-tip_scale)
        additions.extend(center+u*vector+radius_scale*(tri-center))
        loops.append(np.arange(len(V)+3*(k-1),len(V)+3*k,dtype=np.int64))
    newfaces=[]
    for a,b in zip(loops[:-1],loops[1:]):
        for j in range(3):
            q=(j+1)%3
            newfaces.extend([[a[j],a[q],b[q]],[a[j],b[q],b[j]]])
    newfaces.append(loops[-1].tolist()); newfaces=np.asarray(newfaces,np.int64)
    material_keep=np.arange(len(F))!=face_id; solid_keep=np.arange(len(S))!=solid_id
    newV=np.concatenate([V,np.asarray(additions)]); newF=np.concatenate([F[material_keep],newfaces]); newS=np.concatenate([S[solid_keep],newfaces])
    newcap=np.r_[cap[solid_keep],np.zeros(len(newfaces),bool)]
    boundary=np.zeros(len(newV),bool)
    if newcap.any():boundary[np.unique(newS[newcap])]=True
    body=dict(V=newV,F=newF,F_solid=newS,inferred_base_faces=newcap,boundary_vertex=boundary)
    mapping=dict(method='SHARED_TRIANGLE_ROOT_TAPERED_EXTRUSION',original_vertex_N=len(V),original_material_face_N=len(F),original_solid_face_N=len(S),
        original_material_faces=F.copy(),candidate_material_faces=newF.copy(),
        new_vertex_ids=np.arange(len(V),len(newV)),new_material_face_ids=np.arange(material_keep.sum(),len(newF)),new_solid_face_ids=np.arange(solid_keep.sum(),len(newS)),
        material_parent_face=np.r_[np.flatnonzero(material_keep),np.full(len(newfaces),-1,int)],solid_parent_face=np.r_[np.flatnonzero(solid_keep),np.full(len(newfaces),-1,int)],
        replaced_material_face_id=int(face_id),replaced_solid_face_id=solid_id,attachment_original_vertex_ids=root.copy(),ring_vertex_ids=np.array(loops),
        root_mm=center,vector_mm=vector,seed_centerline_length_mm=float(np.linalg.norm(vector)),tip_scale=float(tip_scale),added_material_triangles_N=len(newfaces),
        anatomical_stalk_identity_verified=False,terminal_face_is_inferred_material=True,GT_read=False)
    return body,mapping


def candidates_from_points(V,F,rows,pin=None,limit=2,max_length=.6,min_length=.1):
    """Select locally outward material roots from labelled FIT residual targets.

    Rows must have >=2 independent supporting directions. Distance/normal tests
    only establish a plausible extrusion candidate; they do not validate shape.
    Return deterministic distinct root regions without using GT or HOLDOUT.
    """
    V=np.asarray(V,float);F=np.asarray(F,int); tri=V[F];centers=tri.mean(1)
    normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]); norm=np.linalg.norm(normals,axis=1)
    normals/=np.maximum(norm[:,None],1e-30);eligible=norm>1e-10
    if pin is not None:eligible&=~np.asarray(pin,bool)[F].any(1)
    ids=np.flatnonzero(eligible)
    if not len(ids) or not rows:return []
    tree=cKDTree(centers[ids]); grouped={}
    for row in rows:
        if int(row.get('directions',0))<2:continue
        X=np.asarray(row['world'],float)
        if X.shape!=(3,) or not np.isfinite(X).all():continue
        dd,nn=tree.query(X,k=min(24,len(ids)));dd=np.atleast_1d(dd);ff=ids[np.atleast_1d(nn)]
        delta=X-centers[ff];out=np.sum(delta*normals[ff],axis=1)
        good=(dd>.05)&(dd<2.)&(out>.05)&(out/np.maximum(dd,1e-9)>.15)
        if not good.any():continue
        choices=np.flatnonzero(good); j=choices[np.argmin(dd[choices])];fid=int(ff[j]);grouped.setdefault(fid,[]).append(row)
    proposed=[]
    for fid,rr in grouped.items():
        target=np.median(np.asarray([r['world']for r in rr]),axis=0);vec=target-centers[fid];length=np.linalg.norm(vec)
        if length<min_length or np.dot(vec,normals[fid])<=.03:continue
        vec*=min(max_length,length)/length
        proposed.append(dict(face_id=fid,vector_mm=vec,root_mm=centers[fid],target_mm=target,raw_target_distance_mm=float(length),support_N=len(rr),
            support=rr,score=float(len(rr)*min(length,max_length)),anatomical_stalk_identity_verified=False,GT_read=False,
            evidence_kind=sorted({r['kind']for r in rr}),interpretation='Added geometry hypothesis from FIT residuals; gates and frozen GT evaluation still required'))
    proposed.sort(key=lambda r:(-r['score'],r['face_id']));out=[]
    for row in proposed:
        if any(np.linalg.norm(row['root_mm']-x['root_mm'])<.35 for x in out):continue
        out.append(row)
        if len(out)>=limit:break
    return out


def propose_growth(dm,V,b,limit=2,max_length=.6):
    """Read current Body + FIT-only HERO/foreground evidence, return seeds/audit.

    HERO has native axial Z; 2D fallback lifts a foreground pixel at the nearest
    current material triangle's axial depth and is explicitly a depth proxy.
    Every target must be foreground in >=2 FIT directions separated by >=10deg.
    No source touching held Target/Support is consumed (dm.source_fit).
    """
    from context005 import cast,project,rays,corrected_points
    import cv2
    V=np.asarray(V);F=np.asarray(dm.body['F'])
    fit=[f for f in dm.frames if f['role']=='FIT'];labels={f['Mask']:cv2.imread(f['Mask'],0)for f in fit}
    records=[];counts=dict(HERO_raw=0,HERO_supported=0,CONTOUR_raw=0,CONTOUR_supported=0)
    def support(X):
        views=[];directions=[]
        for f in fit:
            uv,z=project(X[None],f['K'],f['C']); mask=labels[f['Mask']];h,w=mask.shape;x,y=np.rint(uv[0]).astype(int)
            if not(z[0]>0 and 0<=x<w and 0<=y<h and mask[y,x]==1):continue
            rr=rays(uv,f['K'],f['C']);cz=cast(dm.cadscenes[f['case']],rr)[0][0]
            if z[0]>=cz-.05:continue
            direction=X-f['C'][:3,3];direction/=np.linalg.norm(direction);directions.append(direction);views.append(dict(case=f['case'],frame=f['id']))
        diverse=any(np.rad2deg(np.arccos(np.clip(a@bb,-1,1)))>=10 for j,a in enumerate(directions)for bb in directions[j+1:])
        return views if diverse else []
    corr,_=dm.correspondences(V,b)
    for i,(s,a) in enumerate(zip(dm.sources,corr)):
        if not dm.source_fit[i]:continue
        X=corrected_points(s['rays'],s['D'],b[i]); depth=s['D']-b[i]
        good=((~a['valid'])|(a['axial_z']-depth>.15))&(depth<s['cad_z005']-.05)&np.isfinite(X).all(1)
        ids=np.flatnonzero(good);counts['HERO_raw']+=len(ids)
        for k in ids:
            views=support(X[k])
            if len(views)<2:continue
            records.append(dict(world=X[k],kind='HERO',source=int(i),sample=int(k),source_id=s['meta']['source_id'],directions=len(views),views=views,depth_provenance='FIT_HERO_NATIVE_AXIAL_Z'))
            counts['HERO_supported']+=1
    # Image-only fallback stays explicitly distinct from measured HERO depth.
    centers=V[F].mean(1)
    for f in fit:
        uv,z=project(centers,f['K'],f['C']);valid=np.isfinite(uv).all(1)&(z>0)
        if not valid.any():continue
        faceids=np.flatnonzero(valid);tree=cKDTree(uv[valid]);target=np.asarray(f.get('boundary_P',[])).reshape(-1,2)
        if not len(target):continue
        distance,near=tree.query(target)
        take=np.flatnonzero((distance>2)&(distance<30))
        # Fixed deterministic budget affects proposals, never evaluation domain.
        if len(take)>64:take=take[np.linspace(0,len(take)-1,64).astype(int)]
        counts['CONTOUR_raw']+=len(take)
        for k in take:
            fi=faceids[near[k]];rr=rays(target[k:k+1],f['K'],f['C']);X=rr[0,:3]+rr[0,3:]*z[fi];views=support(X)
            if len(views)<2:continue
            records.append(dict(world=X,kind='CONTOUR_DEPTH_PROXY',case=f['case'],frame=f['id'],boundary_sample=int(k),directions=len(views),views=views,depth_provenance='CURRENT_BODY_NEAREST_TRIANGLE_AXIAL_DEPTH_NOT_HERO'))
            counts['CONTOUR_supported']+=1
    candidates=candidates_from_points(V,F,records,pin=dm.pin,limit=limit,max_length=max_length)
    return candidates,dict(status='PROPOSED_NEW_TOPOLOGY'if candidates else'NO_SUPPORTED_OUTWARD_SEED',counts=counts,candidate_N=len(candidates),FIT_only=True,HOLDOUT_read=False,GT_read=False,
        min_separated_angle_deg=10,anatomical_stalk_identity_verified=False,candidates=candidates)
