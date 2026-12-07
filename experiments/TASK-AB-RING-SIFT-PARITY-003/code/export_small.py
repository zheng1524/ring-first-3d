"""Export only maximum-case numerical witnesses, never full raw caches."""
import shutil
from pathlib import Path
from parity_common import TASK,read,save,sha

def main():
    evidence=[]
    def copy(source,destination):
        source=Path(source);destination=TASK/'artifacts'/destination;destination.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,destination);assert sha(source)==sha(destination)
        evidence.append(dict(path=str(destination.relative_to(TASK)),source=str(source),sha256=sha(destination),bytes=destination.stat().st_size))
    rows={(r['pair_id'],r['method']):r for r in read(TASK/'metrics/PAIR_METRICS.json')};done=set()
    for image in read(TASK/'metrics/FIGURE_INDEX.json'):
        row=rows[image['pair_id'],image['method']]
        copy(TASK/row['prediction_path'],Path('max_predictions')/image['pair_id']/(image['method']+'.npz'))
        if image['method']=='SIFT' and row['source_key'] not in done:
            job=row['source_key'];result=read(TASK/'local_results/hero'/job/'RESULT.json')
            for key,name in [('native_path','native_depth.npz'),('mesh_path','Raw_Polyp.ply'),('evidence_path','FACE_EVIDENCE.npz')]:copy(result[key],Path('max_HERO')/job/name)
            copy(TASK/'local_results/hero'/job/'RESULT.json',Path('max_HERO')/job/'RESULT.json');done.add(job)
    save(TASK/'provenance/EXPORTED_ARTIFACTS.json',dict(files=evidence,total_bytes=sum(r['bytes'] for r in evidence),
        policy='Only maximum-case numerical witnesses. Full181 HERO jobs and full predictions remain local; original media/weights/environments are never copied.'))
    print('EXPORTED',len(evidence),'FILES',sum(r['bytes'] for r in evidence),'BYTES')

if __name__=='__main__':main()
