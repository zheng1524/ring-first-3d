"""Thin path/coordinate adapters for frozen 001 and M4 trusted sources."""
from functools import lru_cache
import copy
import importlib.util
import numpy as np
import cv2
import trimesh
from PIL import Image
from common import TASK,ROOT,prior,f,read,sha,save,array_sha,Path

M4=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-R1-M4-002/experiments/TASK-V6-R1-M4-REGISTRATION-MAINLINE-002/code/consume.py')
assert sha(M4)=='fab933bca5ab292c12f6e6128d7ec783898a3ec2595289ab3c02518012c853ee'
spec=importlib.util.spec_from_file_location('m4_consume',M4)
consume=importlib.util.module_from_spec(spec);spec.loader.exec_module(consume)

class Assets:
    def __init__(self):
        self.groups=read(TASK/'provenance/GROUPS.json')
        self.graphs={g['graph_id']:g for g in read(TASK/'provenance/GRAPHS.json')}
        self.sources={s['source_id']:s for g in self.groups for s in g['selected_A']}
        self.all_sources={s['source_id']:s for s in read(TASK/'provenance/SOURCES.json')}
        self.frames={(v['video'],v['raw_frame']):v for g in self.graphs.values() for v in g['frames']}

    def target(self,pair):
        frame=self.graphs[pair['graph_id']]['frames'][pair['B_index']]
        return self.frame_target(frame)

    @staticmethod
    def frame_target(frame):
        if not frame['RGB_available'] or not frame['Mask_available']:raise FileNotFoundError('B_RGB_OR_MASK_MISSING')
        return dict(rgb=np.asarray(Image.open(frame['RGB_path']).convert('RGB')),
                    labels=cv2.imread(frame['Mask_path'],cv2.IMREAD_UNCHANGED),
                    K=np.asarray(frame['K']),pose=np.eye(4),ring='NO_CAD',frame=frame,
                    record=dict(video=frame['video'],target_raw=frame['raw_frame']))

    @lru_cache(maxsize=80)
    def source(self,source_id):
        source=self.sources.get(source_id,self.all_sources.get(source_id))
        oldcase=source.get('old_case')
        if oldcase:
            _,a,_,_,_,_=prior.load_case(oldcase)
            a=dict(a,V=(a['V']-a['pose'][:3,3])@a['pose'][:3,:3],pose=np.eye(4))
        else:
            raw=consume.load_source(source['group_file'],source_id)
            native=np.load(source['native_depth'],allow_pickle=False)
            Cnative=native['c2w'][int(native['reference'])]
            Ccommon=np.asarray(source['T_local_to_common'])@Cnative
            np.testing.assert_allclose(Ccommon,raw['c2w'][source['reference']],atol=1e-8,rtol=0)
            ids,F=np.unique(raw['F'],return_inverse=True);F=F.reshape(-1,3)
            vertices=(raw['V'][ids]-Ccommon[:3,3])@Ccommon[:3,:3]
            frame=self.frames[source['case'],source['target']]
            a=self.frame_target(frame)
            mesh=trimesh.load(source['raw_mesh'],process=False)
            colors=np.asarray(mesh.visual.vertex_colors)[ids,:3]/255.
            a.update(V=vertices,F=F,C=colors,pose=np.eye(4),
                     record=dict(video=source['case'],target_raw=source['target'],source_id=source_id,
                                 meta=dict(source=dict(source))))
            assert np.all(vertices[:,2]>0)
            a['original_vertex_ids']=ids
        a['record']=copy.deepcopy(a['record'])
        native_path=a['record']['meta']['source']['native_depth']
        native=np.load(native_path,allow_pickle=False)
        Cnative=native['c2w'][int(native['reference'])]
        # Dense background adapter's COMMON is now the source camera frame.
        a['record']['meta']['source']['T_local_to_common']=np.linalg.inv(Cnative).tolist()
        a['ring']='NO_CAD'
        a['source_id']=source_id
        return a

    def ring_relative(self,pair):
        graph=self.graphs[pair['graph_id']]
        field='ring_common_c2w' if pair['cross_video'] else 'ring_local_c2w'
        a=graph['frames'][pair['A_index']][field];b=graph['frames'][pair['B_index']][field]
        if a is None or b is None:raise ValueError('RING_RELATIVE_POSE_MISSING')
        return np.linalg.inv(np.asarray(a))@np.asarray(b)

    @lru_cache(maxsize=80)
    def background_folder(self,source_id):
        a=self.source(source_id);meta=a['record']['meta']['source']
        assert sha(meta['native_depth'])==meta['native_sha256']
        native=np.load(meta['native_depth']);z=native['depth_mm']
        _,labels,Kn=f.native_rgb_labels(a['rgb'],a['labels'],a['K'])
        yy,xx=np.nonzero((labels==0)&np.isfinite(z)&(z>0))
        if len(xx)<192:raise ValueError('INSUFFICIENT_FROZEN_BACKGROUND_PIXELS_FOR_LEGACY_INTERFACE')
        # Only the 192-point legacy integrity sentinel is adapted. dense_background
        # itself still renders the entire unchanged native background grid.
        ix=np.linspace(0,len(xx)-1,192,dtype=int);uv=np.c_[xx[ix],yy[ix]]
        P=f.unproject(z[yy[ix],xx[ix]],np.eye(4),uv,Kn)
        dest=TASK/'local_results/background_interfaces'/source_id
        dest.mkdir(parents=True,exist_ok=True);np.savez_compressed(dest/'A_BACKGROUND.npz',P=P)
        save(dest/'ADAPTER.json',dict(native_path=meta['native_depth'],native_sha256=meta['native_sha256'],
                                    sample_rule='192 equispaced original background pixels, validation only; full grid rendering unchanged',
                                    coordinate_frame='A_CAMERA_LOCAL',sample_uv=uv))
        return dest
