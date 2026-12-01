"""Close legacy preloading of non-FIT/heldout-related HERO caches, without changing geometry."""
from pathlib import Path
import sys,inspect,copy
TASK=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(TASK/'code'))
import capture018 as capture
from geometry018 import *
original_bootstrap=capture.bootstrap

def strict_bootstrap(out):
    strict,boundary=original_bootstrap(out)
    import context003
    indices=inspect.getclosurevars(context003.old_views).nonlocals['indices']
    metadata={};blocked=set();kept=0
    for path,(idx,dest) in indices.items():
        fit={int(f['id'].split('_')[-1]) for f in idx['frames'] if f['role']=='FIT'}
        held={int(f['id'].split('_')[-1]) for f in idx['frames'] if f['role']=='HOLDOUT'}
        filtered=read(dest);eligible=[]
        for m in idx['sources']:
            metadata[m['source_id']]=copy.deepcopy(m)
            parents={int(x) for x in [m['raw_target'],*m['support']]}
            if int(m['raw_target']) in fit and not parents&held:eligible.append(m);kept+=1
            else:
                for field in ['observations','historical_observations']:
                    if field in m:blocked.add(str(Path(m[field]['path']).resolve()))
                blocked.add(str(Path(m['source']['native_depth']).resolve()))
                blocked.add(str(Path(m['source']['raw_mesh']).resolve()))
        filtered['sources']=eligible;save(dest,filtered)
    # Legacy scientific input validation may hash all files, but cannot decode
    # excluded HERO observations or load their dense native meshes after this boundary.
    old_load=np.load
    def load(path,*a,**kw):
        if isinstance(path,(str,Path)) and str(Path(path).resolve()) in blocked:raise AssertionError('EXCLUDED_HERO_DECODE_BEFORE_FREEZE:'+str(path))
        return old_load(path,*a,**kw)
    np.load=load
    fit_views=context003.old_views
    def views(record):
        frames,sources=fit_views(record)
        selected={s['meta']['source_id']:s for s in sources};catalog=[]
        for path in record['source_indices']:
            for m in indices[path][0]['sources']:
                if m['source_id'] in selected:catalog.append(selected[m['source_id']])
                else:
                    meta=copy.deepcopy(m)
                    meta['source']['T_local_to_common']=record['video_transforms'][meta['case']]
                    catalog.append(dict(meta=meta,HERO_observations_deferred=True))
        return frames,catalog
    context003.old_views=views
    boundary=dict(boundary,excluded_HERO_decode_paths_N=len(blocked),eligible_HERO_sources_N=kept,source_level_boundary='filter generated FIT_ONLY_INDEX sources before legacy load_views; exclusions retained as metadata only')
    save(out/'HERO_DECODE_GUARD.json',dict(blocked_paths=sorted(blocked),eligible_N=kept,boundary=boundary))
    return strict,boundary

capture.bootstrap=strict_bootstrap
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);capture.main(p.parse_args().out)
