"""Real trusted-mesh adapters; no synthetic sampling or anatomical coordinates."""
from pathlib import Path
import sys
import numpy as np
import trimesh
from scipy.spatial import cKDTree
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'src'))
sys.path.insert(0,str(ROOT/'experiments/TASK-017-HERO-STITCH-PILOT/code'))
from common017 import sha,read,save,apply_axial,area,project,unproject,scene,cast,closest,ray_map
from predict017 import rigid_body_step
COLORS=np.array([[46,164,214,255],[239,139,46,255],[163,104,204,255]],np.uint8)

def compact(V,F,face_ids=None):
    used,inv=np.unique(F,return_inverse=True)
    return dict(V=np.asarray(V)[used],F=inv.reshape(-1,3),original_vertex_id=used,
                original_face_id=np.arange(len(F)) if face_ids is None else np.asarray(face_ids))

def bounded_increment(old,proposed,delta,total):
    return float(np.clip(proposed,max(-delta,-total-old),min(delta,total-old)))

def stable_faces(mesh,p1,cfg):
    m=trimesh.Trimesh(mesh['V'],mesh['F'],process=False)
    P=m.triangles_center;N=m.face_normals
    smooth=np.min(np.abs(np.einsum('fi,fki->fk',N,m.vertex_normals[m.faces])),axis=1)
    Q,PN,_=closest(scene(p1['V'],p1['F']),P)
    stable=(smooth>=cfg['smooth_dot_min'])&(np.abs(np.sum(N*PN,axis=1))>=cfg['normal_dot_min'])
    edges=np.sort(m.edges,axis=1);unique,count=np.unique(edges,axis=0,return_counts=True);boundary=np.unique(unique[count==1])
    if len(boundary):stable &= cKDTree(mesh['V'][boundary]).query(P)[0]>=cfg['boundary_distance_mm']
    return stable

def samples(mesh,n):
    m=trimesh.Trimesh(mesh['V'],mesh['F'],process=False);a=m.area_faces
    idx=np.searchsorted(np.cumsum(a),(np.arange(n)+.5)*a.sum()/n)
    return dict(P=m.triangles_center[idx],N=m.face_normals[idx],face=idx,weight=np.full(n,a.sum()/n))

def pair_support(a,b,sa,sb,cfg):
    """B sample first-intersections on actual A, plus reciprocal visibility."""
    K,C=b['K'],b['C'];uv,z=project(sb['P'],K,C);hit,face,bary=cast(a['scene'],uv,K,C)
    hitvalid=np.isfinite(hit);safe=np.maximum(face,0)
    fn=trimesh.Trimesh(a['V'],a['F'],process=False).face_normals
    good=hitvalid&(abs(hit-z)<=cfg['overlap_gate_mm'])&(abs((sb['N']*fn[safe]).sum(1))>=cfg['normal_dot_min'])
    stable=good&b['stable'][sb['face']]&a['stable'][safe]
    # A must actually see the same B point, allowing only existing small depth drift.
    auv,az=project(sb['P'],a['K'],a['C']);ownz=cast(b['scene'],auv,a['K'],a['C'])[0]
    stable &= np.isfinite(ownz)&(abs(ownz-az)<=.15)
    return dict(stable=stable,overlap=good,unique=~hitvalid,conflict=hitvalid&~good,hit=hit,native_z=z,uv=uv)

def merge_sources(meshes,keeps):
    vs=[];fs=[];owners=[];origfaces=[];origverts=[];vo=[];offset=0
    for i,(m,keep) in enumerate(zip(meshes,keeps)):
        vs.append(m['V']);fs.append(m['F'][keep]+offset);owners.extend([i]*int(keep.sum()));origfaces.extend(m['original_face_id'][keep]);origverts.extend(m['original_vertex_id']);vo.extend([i]*len(m['V']));offset+=len(m['V'])
    V=np.concatenate(vs);F=np.concatenate(fs);used,inv=np.unique(F,return_inverse=True)
    return dict(V=V[used],F=inv.reshape(-1,3),face_source=np.array(owners,np.int8),original_face_id=np.array(origfaces),vertex_source=np.array(vo,np.int8)[used],original_vertex_id=np.array(origverts)[used])

def export_ply(path,mesh,owners):
    used,inv=np.unique(mesh['F'],return_inverse=True);V=mesh['V'][used];F=inv.reshape(-1,3)
    m=trimesh.Trimesh(V,F,face_colors=COLORS[np.asarray(owners)%len(COLORS)],process=False)
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);m.export(path,file_type='ply',encoding='binary_little_endian')
    r=trimesh.load(path,process=False)
    assert len(r.faces)==len(F) and len(r.vertices)==len(V)
    assert np.isfinite(r.vertices).all() and r.faces.min()>=0 and r.faces.max()<len(V)
    assert len(np.unique(r.faces))==len(V)
    np.testing.assert_allclose(r.vertices,V,atol=1e-5,rtol=1e-6)
    return dict(vertices_N=len(V),faces_N=len(F),bounds_mm=np.asarray(r.bounds),sha256=sha(path),roundtrip='PASS')

def table(path,rows):
    import csv,json
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with path.open('w') as f:
        w=csv.DictWriter(f,fieldnames=keys,lineterminator='\n');w.writeheader()
        for r in rows:w.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in r.items()})

def ownership(a,b,cfg):
    """Fixed pre-increment face ownership; nearby contradictory layers stay separate."""
    ascene=scene(a['V'],a['F']);mesh=trimesh.Trimesh(b['V'],b['F'],process=False)
    uv,z=project(mesh.triangles_center,b['K'],b['C']);hit,face,_=cast(ascene,uv,b['K'],b['C'])
    present=np.isfinite(hit)
    an=trimesh.Trimesh(a['V'],a['F'],process=False).face_normals
    normals=abs((mesh.face_normals*an[np.maximum(face,0)]).sum(1))>=.7
    agreement=present&(abs(hit-z)<=cfg['dedup_distance_mm'])&normals
    vu,vz=project(b['V'],b['K'],b['C']);vh=cast(ascene,vu,b['K'],b['C'])[0]
    matched=np.isfinite(vh)&(abs(vh-vz)<=cfg['dedup_distance_mm'])
    duplicate=agreement&matched[b['F']].all(1)
    return dict(keep=~duplicate,unique=~present,conflict=present&~agreement,duplicate=duplicate,partial_boundary=agreement&~duplicate)
