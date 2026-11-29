"""Small native-camera adapter; torch graph optimization uses original kernels."""
import numpy as np
import torch
from pytorch3d.utils import cameras_from_opencv_projection
from pytorch3d.renderer import MeshRasterizer,RasterizationSettings
from pytorch3d.structures import Meshes
from pytorch3d.ops import interpolate_face_attributes

def tt(x,like=None):return torch.as_tensor(x,dtype=torch.float64 if like is None else like.dtype,device='cpu' if like is None else like.device)
def project_torch(V,K,C):
 C=tt(C,V);K=tt(K,V);q=(V-C[:3,3])@C[:3,:3];z=q[:,2];p=q@K.T;return p[:,:2]/p[:,2:3],z

def axial_intersections(V,tri,rays):
 t=V[tri];n=torch.cross(t[:,1]-t[:,0],t[:,2]-t[:,0],dim=-1);den=(n*rays[:,3:]).sum(1)
 den=torch.where(den.abs()<1e-12,den.sign()*1e-12+1e-15,den)
 return (n*(t[:,0]-rays[:,:3])).sum(1)/den

def raster(V,F,K,C,shape,soft=True):
 """Original integer pixels; +.5 correction from native018 convention.
 Depth is interpolated world point transformed to camera Z, never NDC zbuf.
 """
 h,w=shape;C=np.asarray(C);K=np.array(K,float).copy();K[:2,2]+=.5
 R=C[:3,:3].T;t=-R@C[:3,3];cam=cameras_from_opencv_projection(tt(R[None]).float(),tt(t[None]).float(),tt(K[None]).float(),tt([[h,w]]).float())
 sigma=(2/min(h,w))**2*.01
 rs=MeshRasterizer(cameras=cam,raster_settings=RasterizationSettings(image_size=(h,w),blur_radius=(sigma*6 if soft else 0.),faces_per_pixel=16 if soft else 1,bin_size=0,perspective_correct=True))
 m=Meshes(verts=[V.float()],faces=[torch.as_tensor(F,dtype=torch.int64)]);fr=rs(m);valid=fr.pix_to_face>=0
 a=1-torch.prod(1-torch.sigmoid(-fr.dists/sigma)*valid,dim=-1) if soft else valid[...,0].float()
 pt=interpolate_face_attributes(fr.pix_to_face,fr.bary_coords,m.verts_packed()[m.faces_packed()]);z=((pt-tt(C[:3,3],pt))@tt(C[:3,2],pt))[0,:,:,0]
 return a[0],z
