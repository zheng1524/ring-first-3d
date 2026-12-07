"""Publish only selected numerical witnesses; full caches stay local."""
import shutil
from common import TASK,read,save,sha

def main():
    files=[]
    def retain(source,relative):
        destination=TASK/'artifacts'/relative
        destination.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,destination)
        assert sha(source)==sha(destination)
        files.append(dict(path=str(destination.relative_to(TASK)),source_local=str(source),
                          bytes=destination.stat().st_size,sha256=sha(destination)))
    figures=read(TASK/'metrics/FIGURE_INDEX.json')
    metrics={(r['pair_id'],r['method']):r for r in read(TASK/'metrics/PAIR_METRICS.json')}
    pairs={r['pair_id']:r for r in read(TASK/'provenance/PAIRS.json')}
    selected_graphs=set()
    for figure in figures:
        pid,method=figure['pair_id'],figure['method']
        retain(TASK/metrics[pid,method]['prediction_path'],__import__('pathlib').Path('predictions')/pid/(method+'.npz'))
        selected_graphs.add(pairs[pid]['graph_id'])
    for row in read(TASK/'metrics/GROUP_RANKING.json')[:3]:
        selected_graphs.add('group__'+row['group'])
    for graph in sorted(selected_graphs):
        folder=TASK/'local_results/graphs'/graph
        for name in ['RAW_UNSCALED.npz','FRAME_CHECKS.json','EDGES.json','RESULT.json','MATCH_DIAGNOSTIC.png']:
            retain(folder/name,__import__('pathlib').Path('graphs')/graph/name)
    save(TASK/'provenance/SMALL_ARTIFACTS.json',dict(files=files,total_bytes=sum(f['bytes'] for f in files),
        full_cache_policy='All graph matches/tracks and unselected predictions remain in local_results; regenerate with run.sh all.',
        original_media_policy='Original videos, large meshes, weights and environments are read-only external inputs, never copied.'))
    print('SELECTED_ARTIFACTS',len(files),sum(f['bytes'] for f in files),flush=True)

if __name__=='__main__':main()
