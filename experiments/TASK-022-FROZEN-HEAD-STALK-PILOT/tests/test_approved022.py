import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'code'))
from approved_proposal022 import normal_axis_circle
import numpy as np
class ApprovedAxis(unittest.TestCase):
 def test_half_wall_axis_comes_from_normals_not_widest_point_direction(self):
  theta=np.linspace(-1.2,1.2,31);z=np.linspace(-.3,.3,7);t,zz=np.meshgrid(theta,z);P=np.c_[2*np.cos(t.ravel()),2*np.sin(t.ravel()),zz.ravel()];N=np.c_[np.cos(t.ravel()),np.sin(t.ravel()),np.zeros(t.size)];r=normal_axis_circle(P,N,np.array([0,0,-2]));self.assertGreater(abs(r['axis'][2]),.9999);self.assertAlmostEqual(r['circle_radius_mm'],2.,places=10)
if __name__=='__main__':unittest.main()
