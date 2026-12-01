"""Pure numerical adapters around pinned ellipsoid, clipping, sweep and Boolean kernels."""
from pathlib import Path
import sys,ast,subprocess,hashlib,json,importlib.util
import numpy as np
import trimesh,open3d as o3d,torch
from scipy.spatial.transform import Rotation
from scipy.interpolate import BSpline
ROOT=Path(__file__).resolve().parents[3];TASK=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from ring_first_3d.synthetic.raster import scene,ray_map
from ring_first_3d.multisurface.geometry import sample_mesh,mesh_sections
KERNELS={}
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text())
def clean(x):
 if isinstance(x,dict):return {str(k):clean(v) for k,v in x.items()}
 if isinstance(x,(tuple,list)):return [clean(v) for v in x]
 if isinstance(x,np.ndarray):return x.tolist()
 if isinstance(x,np.generic):return x.item()
 return x

def save(path,value):
 p=Path(path);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(clean(value),ensure_ascii=False,indent=2,allow_nan=True)+'\n')
def definitions(path,names,ns,revision=None):
 raw=subprocess.check_output(['git','show',revision+':'+path],cwd=ROOT) if revision else (ROOT/path).read_bytes()
 KERNELS[(revision+':' if revision else '')+path]=hashlib.sha256(raw).hexdigest()
 nodes=[n for n in ast.parse(raw).body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in names]
 assert {n.name for n in nodes}==set(names)
 exec(compile(ast.Module(body=nodes,type_ignores=[]),path,'exec'),ns)
 return ns
ns=dict(np=np,Rotation=Rotation)
param='src/ring_first_3d/mainline/lineage/experiments/TASK-E4-2D-CONTOUR-GUIDED-INIT-A-HERO-001/legacy015/parametric.py'
definitions(param,['initial_parameters','decode_ellipsoid','signed_body','harmonic3'],ns)
initial_parameters=ns['initial_parameters'];decode=ns['decode_ellipsoid'];signed_body=ns['signed_body']
rev='534b9597ee0670badfb1435b3af6f821b5c8aed1';prefix='experiments/TASK-E4-PYTORCH3D-RING-AWARE-001/runs/BODY_BASE_PYTORCH3D_010/code/'
cn=dict(np=np);definitions(prefix+'planes.py',['normalize','align','compare'],cn,rev);definitions(prefix+'clip_mesh.py',['basis','ear_clip','clip'],cn,rev)
clip=cn['clip'];plane_compare=cn['compare'];plane_basis=cn['basis']
bn=dict(np=np,o3d=o3d);definitions('experiments/TASK-E4-PYTORCH3D-RING-AWARE-001/runs/BODY_BASE_INIT_009/code/base_observations.py',['fit_plane'],bn,'84a747a19f7b230a1236d8f7d525c1127cffac15');fit_plane=bn['fit_plane']
sweep_prefix='src/ring_first_3d/mainline/lineage/experiments/TASK-E4-STRUCTURED-BODY-UPDATE-002/code/'
sn=dict(np=np,torch=torch,BSpline=BSpline);definitions(sweep_prefix+'bspline_sweep.py',['basis'],sn);definitions(sweep_prefix+'rmf.py',['unit','double_reflection'],sn)


def undo_translation(V,t):
 V=np.asarray(V,float);t=np.asarray(t,float)
 if t.shape!=(3,) or not np.isfinite(t).all():raise ValueError('INVALID_SHARED_TRANSLATION')
 out=V-t;np.testing.assert_allclose(out+t,V,atol=1e-12,rtol=0);return out

def ellipsoid_mesh(p,Q0,plane,subdivisions=3):
 ico=trimesh.creation.icosphere(subdivisions=subdivisions);c,Q,a=decode(p,Q0);V=(np.asarray(ico.vertices)*a)@Q.T+c;F=np.asarray(ico.faces)
 if plane is not None:return clip(V,F,plane)
 return dict(V=V,F=F,F_solid=F.copy(),inferred_base_faces=np.zeros(len(F),bool),boundary_vertex=np.zeros(len(V),bool))

def mesh_checks(m):
 F=m.get('F_solid',m['F']);mesh=trimesh.Trimesh(m['V'],F,process=False)
 cap=np.asarray(m.get('inferred_base_faces',np.zeros(len(F),bool)))
 p=np.asarray(m.get('plane',[0,0,1,0]))
 return dict(watertight=bool(mesh.is_watertight),winding_consistent=bool(mesh.is_winding_consistent),volume_mm3=float(mesh.volume),components_N=len(mesh.split(only_watertight=False)),cap_faces_N=int(cap.sum()),cap_plane_max_mm=float(np.max(abs(m['V'][F[cap]]@p[:3]+p[3]))) if cap.any() else None,vertices_N=len(mesh.vertices),faces_N=len(F),finite=bool(np.isfinite(mesh.vertices).all()))

def occupancy(m,P):
 return scene(m['V'],m.get('F_solid',m['F'])).compute_occupancy(o3d.core.Tensor(np.asarray(P,np.float32)),nthreads=2,nsamples=3).numpy()>.5

def signed_distance(m,P):
 return scene(m['V'],m.get('F_solid',m['F'])).compute_signed_distance(o3d.core.Tensor(np.asarray(P,np.float32)),nthreads=2,nsamples=3).numpy().astype(float)

def exact_union(body,tube,folder):
 path=ROOT/'src/ring_first_3d/mainline/lineage/experiments/TASK-E4-G01-G03-GROWTH-RECOVERY-001/code/union_mesh.py'
 KERNELS[str(path.relative_to(ROOT))]=sha(path)
 spec=importlib.util.spec_from_file_location('task019_original_union',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 return module.union(body,tube['V'],tube.get('F_solid',tube['F']),folder)

def sweep_mesh(controls,radii,samples=32,angles=32,initial_axis=None):
 controls=np.asarray(controls);radii=np.asarray(radii);B,D=sn['basis'](samples,5)
 center=B@controls;tangents=D@controls
 R,S,_=sn['double_reflection'](torch.tensor(center),torch.tensor(tangents),None if initial_axis is None else torch.tensor(np.asarray(initial_axis,float)))
 R=R.numpy();S=S.numpy();axes=B@radii;theta=np.arange(angles)*2*np.pi/angles
 rings=center[:,None]+axes[:,0,None,None]*np.cos(theta)[None,:,None]*R[:,None]+axes[:,1,None,None]*np.sin(theta)[None,:,None]*S[:,None]
 V=np.r_[rings.reshape(-1,3),center[[0,-1]]];F=[]
 for k in range(samples-1):
  for j in range(angles):
   a=k*angles+j;b=k*angles+(j+1)%angles;c=b+angles;d=a+angles;F.extend([[a,b,c],[a,c,d]])
 for j in range(angles):
  F.append([samples*angles,(j+1)%angles,j]);F.append([samples*angles+1,(samples-1)*angles+j,(samples-1)*angles+(j+1)%angles])
 F=np.array(F);return dict(V=V,F=F,F_solid=F,inferred_base_faces=np.zeros(len(F),bool),centerline=center,semiaxes=axes)

def export(path,m,colors=None):
 F=m.get('F_solid',m['F']);V=m['V'];used,inv=np.unique(F,return_inverse=True);mesh=trimesh.Trimesh(V[used],inv.reshape(-1,3),process=False)
 if colors is not None:mesh.visual.face_colors=colors
 mesh.export(path);r=trimesh.load(path,process=False)
 assert np.isfinite(r.vertices).all() and len(np.unique(r.faces))==len(r.vertices)
 assert len(r.faces)==len(F);np.testing.assert_allclose(r.vertices,V[used],atol=1e-5)
 return dict(path=str(path),sha256=sha(path),vertices_N=len(r.vertices),faces_N=len(r.faces))


def clip_boolean(V,F,plane,tolerance=1e-5):
 V=np.asarray(V,float).copy();plane=cn['normalize'](plane);h=V@plane[:3]+plane[3];near=abs(h)<=tolerance
 V[near]-=h[near,None]*plane[:3]
 result=clip(V,F,plane)
 cap=(abs(result['V'][result['F_solid']]@plane[:3]+plane[3])<1e-8).all(1)
 result['inferred_base_faces']=cap;result['F']=result['F_solid'][~cap]
 result['numerical_plane_snap_max_mm']=np.array(float(abs(h[near]).max()) if near.any() else 0.)
 return result

def self_intersections(m):
 F=m.get('F_solid',m['F']);o=o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(m['V']),o3d.utility.Vector3iVector(F))
 pairs=np.asarray(o.get_self_intersecting_triangles()).reshape(-1,2)
 return int(sum(not np.intersect1d(F[a],F[b]).size for a,b in pairs))


def intersection_audit(m):
 """022: preserve Open3D flags and independently apply existing segment/SAT kernel."""
 from scipy.spatial import cKDTree
 ns=dict(np=np,cKDTree=cKDTree)
 definitions('src/ring_first_3d/mainline/lineage/experiments/TASK-E4-HERO-BODY-ADAPT-018/code/pmgr_self.py',['self_intersections'],ns)
 r=ns['self_intersections'](m['V'],m.get('F_solid',m['F']));r['open3d_nonadjacent_flags']=self_intersections(m);r['adjudicator']='existing pmgr_self: segment/triangle crossings plus 2D separating-axis test for coplanar overlap; all nonadjacent broadphase pairs, not just Open3D flags';return r
