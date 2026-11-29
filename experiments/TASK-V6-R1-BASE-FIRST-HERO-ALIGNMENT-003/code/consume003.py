"""Frozen working-body interface; no rejected video relation can re-enter."""
from context003 import *
from alignment003 import source_mesh,apply_axial

def load_configuration(path):
 path=Path(path).resolve();assert T/'runs/results'in path.parents,'ONLY_003_RESULTS_ACCEPTED';r=read(path);receipt=read(path.parent/'COMPLETE.json')
 assert r['scientific_key']==scientific_key() and r['config_sha256']==sha(T/'config.json'),'STALE_003_INPUT'
 for it in receipt['files']:asset(it['path'],it['sha256'])
 asset(r['upstream_result']['path'],r['upstream_result']['sha256']);asset(r['upstream_complete']['path'],r['upstream_complete']['sha256']);old=old_load(r['upstream_result']['path'])['record']
 assert r['videos']==old['videos'] and r['video_transforms']==old['video_transforms'] and r['qualification']==old['qualification'],'003_MUST_NOT_CHANGE_VIDEO_RELATION'
 return dict(record=r,body=dict(np.load(path.parent/'BODY.npz')),uncut=dict(np.load(path.parent/'FINAL_UNCUT.npz')),base=read(path.parent/'BASE.json'))

def corrected_source(path,source_id):
 data=load_configuration(path);r=data['record'];_,sources=old_views(r);s=next(x for x in sources if x['meta']['source_id']==source_id);b=next(x for x in r['bias']if x['source_id']==source_id);m=source_mesh(s,b['b_mm']);bg=apply_axial(s['bg_X'],s['C'],b['background_delta_mm'])if len(s['bg_X'])else s['bg_X']
 return dict(V=m['V'],F=m['F'],original_V=m['raw'],original_face_id=m['ids'],C=s['C'],K=s['K'],source=s['meta'],bias=b,background_original=s['bg_X'],background_corrected=bg,background_native_pixel_id=s['bg_pixel_id'],units='mm',coordinate_frame=r['coordinate_frame'],no_correction_of_ring=True)
