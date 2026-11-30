"""Version candidate evidence without uploading upstream video/cache trees."""
from pathlib import Path
import argparse,tarfile,gzip,hashlib,json,io
T=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def selected(p):
 # Final states/results and compact image review remain directly browsable.
 return p.name in {'P0.npz','P1.npz','P2.npz','RESULT.json','SCREEN.json','GROWTH.json','STAGES.json','GEOMETRY_P2.json','RING_IMAGES.json','EVALUATION.json','GT_SHAPE.json','COMPARE007_GT.json','COMPARE007_NATIVE.json','BODY_FROZEN.json','COMPLETE.json'} or p.suffix=='.png'
def pack():
 assert(T/'PREDICTION_FREEZE.json').exists(),'Do not package an unfrozen scientific run'
 allfiles=[p for p in (T/'runs').rglob('*')if p.is_file()and not any(x in p.parts for x in ['mpl','__pycache__'])and p.suffix in ['.json','.npz','.pt','.txt']]
 files=sorted(p for p in allfiles if not(selected(p)and '/runs/results/'in str(p)))
 # Full GT comparisons repeat triangle-section arrays; keep them losslessly
 # with the candidate evidence, while compact CSV/summaries stay browsable.
 files=sorted(set(files)|{T/'evidence/COMPARE007_GT.json'}|{p for p in (T/'evidence/compare007_groups').glob('*')if p.is_file()})
 manifest=[dict(path=str(p.relative_to(T)),sha256=sha(p),bytes=p.stat().st_size)for p in files]
 target=T/'evidence/FULL_CANDIDATE_EVIDENCE.tar.gz'
 with target.open('wb')as raw,gzip.GzipFile(fileobj=raw,mode='wb',mtime=0)as gz,tarfile.open(fileobj=gz,mode='w')as archive:
  for p,row in zip(files,manifest):
   data=p.read_bytes();info=tarfile.TarInfo(row['path']);info.size=len(data);info.mode=0o644;info.mtime=0;archive.addfile(info,io.BytesIO(data))
 with tarfile.open(target,'r:gz')as archive:
  assert len(archive.getmembers())==len(manifest)
  for row in manifest:assert hashlib.sha256(archive.extractfile(row['path']).read()).hexdigest()==row['sha256']
 result=dict(archive=dict(path=str(target.relative_to(T)),sha256=sha(target),bytes=target.stat().st_size),members=manifest,files_remain_local=True,includes_all_rejected_candidates=True,upstream_videos_or_weights_included=False)
 (T/'evidence/PACKED_EVIDENCE_MANIFEST.json').write_text(json.dumps(result,indent=2)+'\n');print('PACKED',len(files),target.stat().st_size,flush=True)
def unpack():
 m=json.loads((T/'evidence/PACKED_EVIDENCE_MANIFEST.json').read_text());p=T/m['archive']['path'];assert sha(p)==m['archive']['sha256']
 with tarfile.open(p,'r:gz')as archive:
  for row in m['members']:
   dest=(T/row['path']).resolve();assert T in dest.parents,'Outside task';data=archive.extractfile(row['path']).read();assert hashlib.sha256(data).hexdigest()==row['sha256']
   if dest.exists():assert sha(dest)==row['sha256'],'Existing evidence differs; never overwrite'
   else:dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
 print('UNPACKED',len(m['members']))
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--unpack',action='store_true');a=parser.parse_args();unpack()if a.unpack else pack()
