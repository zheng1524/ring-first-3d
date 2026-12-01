"""Curated, content-hashed result archive; raw videos and candidate pools omitted."""
from common021 import *
import zipfile,argparse

def chosen(p):
 rel=p.relative_to(TASK21);parts=rel.parts
 if any(x in parts for x in ['__pycache__','upstream','pool']):return False
 if parts[0] in ['delivery'] or p.name in ['DELIVERY_RECEIPT.json','SYNC_VERIFICATION.json']:return False
 if parts[0]=='run':
  if p.suffix in ['.json','.csv']:return True
  if len(parts)>=4 and parts[2] in ['heads','arcs','delivery','evaluation']:return p.suffix in ['.npz','.ply']
  return p.name in ['AB_SURFACE.npz','MULTI_SURFACE.npz','AB_CAMERAS.npz','SOURCE_CAMERAS.npz','A_BACKGROUND.npz','B_BACKGROUND.npz'] or p.name.startswith(('CAD_','RING_'))
 return parts[0] in ['code','tests','handoff','evidence','figures'] or len(parts)==1

def main():
 assert read(TASK21/'run/VERIFICATION.json')['status']=='PASS';out=TASK21/'delivery';out.mkdir(exist_ok=True);path=out/'TASK021_RESULTS.zip';files=sorted(p for p in TASK21.rglob('*') if p.is_file() and chosen(p));commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip();manifest=dict(content_commit=commit,base_commit=BASE,UTC=now(),scope='Curated delivery, not complete runtime/cache snapshot. Full replay requires original workstation immutable upstream.',files={str(p.relative_to(TASK21)):sha(p) for p in files},excluded=['all videos','all candidate pool meshes','upstream temporary cache','virtual environments','large weights'])
 modified=ROOT/'experiments/TASK-019-FROZEN-HERO-SOLID-FIT/code/fit019.py';manifest['repository_patch']={str(modified.relative_to(ROOT)):sha(modified)}
 with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for p in files:z.write(p,str(p.relative_to(TASK21)))
  z.write(modified,'repository_patch/'+str(modified.relative_to(ROOT)));z.writestr('MANIFEST.json',json.dumps(clean(manifest),ensure_ascii=False,indent=2))
 with zipfile.ZipFile(path) as z:
  assert z.testzip() is None
  for case in CASES:
   prefix='run/'+case['id']+'/'
   for ring in read(TASK21/prefix/'CAD_INDEX.json').values():assert prefix+ring in z.namelist()
   assert prefix+'AB_SURFACE.npz' in z.namelist() and prefix+'MULTI_SURFACE.npz' in z.namelist()
   for cell in set(read(TASK21/prefix/'heads/CELLS.json').values()):assert prefix+'heads/'+cell+'/HEAD.npz' in z.namelist() and prefix+'heads/'+cell+'/head.ply' in z.namelist()
  for name,h in manifest['files'].items():assert hashlib.sha256(z.read(name)).hexdigest()==h
  assert hashlib.sha256(z.read('repository_patch/'+str(modified.relative_to(ROOT)))).hexdigest()==sha(modified)
 receipt=dict(UTC=now(),content_commit=commit,base_commit=BASE,branch=subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip(),zip_path=str(path),zip_sha256=sha(path),zip_bytes=path.stat().st_size,included_files_N=len(files)+2,local_archive_readback='PASS',remote_readback='SEE_SYNC_VERIFICATION.json',replay='bash reproduce021.sh /absolute/new/output/run; requires original immutable upstream; no additional scientific refit executed for packaging');save(TASK21/'DELIVERY_RECEIPT.json',receipt);print(receipt,flush=True)
if __name__=='__main__':main()
