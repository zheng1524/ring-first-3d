"""TASK021 path, geometry-policy and immutable-boundary adapters."""
from pathlib import Path
import sys,os,datetime,shutil,traceback
ROOT=Path(__file__).resolve().parents[3];TASK21=Path(__file__).resolve().parents[1]
for name in ['TASK-017-HERO-STITCH-PILOT','TASK-018-REAL-HERO-STITCH-PILOT','TASK-019-FROZEN-HERO-SOLID-FIT']:
 sys.path.insert(0,str(ROOT/'experiments'/name/'code'))
from solid019 import *
from evaluate019 import table
import geometry018 as geo
T18=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-018/experiments/TASK-018-REAL-HERO-STITCH-PILOT')
T19=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-019/experiments/TASK-019-FROZEN-HERO-SOLID-FIT')
T20=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-020/experiments/TASK-020-HEAD-CONTACT-ABLATION')
BASE='678e0a09255eb1d815d0c674b0e7ffdf357240c2'
CASES=[dict(id='Ip20_R10_005',index=5,group='GP_Ip_20.0mm_closed_R10_single_refY',configuration='005'),dict(id='Ip103_R5',index=2,group='GP_Ip_10.3mm_closed_R5_single_refY',configuration='JOINT'),dict(id='IIa45_R10',index=3,group='GP_IIa_4.5mm_closed_R10_single_refY',configuration='JOINT'),dict(id='Is48_R5',index=9,group='GP_Is_4.8mm_closed_R5_single_refY',configuration='JOINT'),dict(id='Ip88_R10',index=6,group='GP_Ip_8.8mm_closed_R10_single_refY',configuration='JOINT'),dict(id='Ip12_R10_005',index=0,group='GP_Ip_12.0mm_closed_R10_single_refY',configuration='005')]
COLORS=np.array([[46,164,214,255],[239,139,46,255],[163,104,204,255],[78,174,95,255]],np.uint8)
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def trusted_new_mask(owners):
 return np.logical_and.reduce([r['unique']&~r['conflict'] for r in owners])
def ray_angles(centers,head):
 d=np.asarray(centers)-head;d/=np.maximum(np.linalg.norm(d,axis=1,keepdims=True),1e-12);return np.degrees(np.arccos(np.clip(d@d.T,-1,1)))
def extension_head_gate(P,curvature,reliable,anchor):
 c=np.median(anchor,axis=0);inv=np.linalg.inv(np.cov(anchor.T)+np.eye(3)*.02);dist=lambda q:np.einsum('ni,ij,nj->n',q-c,inv,q-c)
 return (dist(P)<=1.4**2*np.percentile(dist(anchor),99))&(reliable|(np.max(curvature,axis=1)<-.005))
def attach(m,n=1200):
 m=dict(m);m['scene']=scene(m['V'],m['F']);m['samples']=geo.samples(m,n);return m
def frozen(run,name,paths,extra=None):
 record=dict(UTC=now(),code_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),files={str(p.relative_to(run)):sha(p) for p in paths if p.is_file()},**(extra or {}));save(run/name,record);return record
def check_freeze(run,name):
 r=read(run/name)
 for p,h in r['files'].items():assert sha(run/p)==h,(name,p)
 return r
