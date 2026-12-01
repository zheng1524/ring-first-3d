"""Recompute descriptive morphology against the fixed 021 ellipsoid; no fitting."""
from common022 import *
def main():
 out=TASK22/'parts_review';out.mkdir(exist_ok=True)
 for case in CASES:
  f=TASK22/'run'/case['id'];X=dict(np.load(f/'FEATURES.npz'));H=dict(np.load(f/'HEAD.npz'));fit=read(f/'HEAD_FIT.json');c,Q,a=decode(np.array(fit['p']),np.array(fit['Q0']));A=(Q/(a*a))@Q.T;P=X['P'];delta=P-c;r=np.sqrt(np.einsum('ni,ij,nj->n',delta,A,delta));q=c+delta/r[:,None];grad=(q-c)@A;norm=np.linalg.norm(grad,axis=1);N=grad/norm[:,None];ev=[]
  for n,g in zip(N,norm):
   B=plane_basis(n);ev.append(np.linalg.eigvalsh(-(B.T@A@B)/g))
  ev=np.array(ev);error=np.linalg.norm(X['curvature']-ev,axis=1)/np.maximum(np.linalg.norm(ev,axis=1),1e-8);angle=np.degrees(np.arccos(np.clip(np.sum(N*X['normal'],axis=1),-1,1)));distance=signed_distance(H,P);comp=X['face_component'][X['face']];np.savez_compressed(out/(case['id']+'_DESCRIPTORS.npz'),distance_mm=distance,normal_angle_deg=angle,curvature_observed=X['curvature'],curvature_head=ev,relative_curvature_error=error,component=comp)
if __name__=='__main__':main()
