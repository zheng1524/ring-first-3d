import numpy as np
from gates007 import preserved_probes

def test_multiface_replacement_cannot_inherit_penetration():
 old=np.array([[0,1,2],[1,3,2],[0,2,4]])
 new=np.array([[0,2,4],[0,1,5],[1,3,5],[3,2,5],[2,0,5]])
 p=np.array([[.2],[0],[0],[0],[0]])
 assert preserved_probes(old,new,p,np.array([[.3],[.3],[.2]]),np.array([[.3],[.3],[.2]]),[0,1])==[]
 p[1]=.02
 assert 'NEW_SURFACE_RING_PENETRATION' in preserved_probes(old,new,p,np.ones((3,1)),np.ones((3,1)),[0,1])

def test_missing_undeclared_face_rejected():
 old=np.array([[0,1,2],[1,3,2]])
 assert 'UNDECLARED_REMOVAL' in preserved_probes(old,np.array([[0,1,4]]),np.zeros((1,1)),np.zeros((2,1)),np.zeros((2,1)),[0])
