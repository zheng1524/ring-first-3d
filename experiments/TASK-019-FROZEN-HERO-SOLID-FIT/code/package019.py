"""Lightweight review archive with a content manifest and read-back checks."""
from solid019 import *
from evaluate019 import require_freeze
import zipfile,io,argparse,datetime
from PIL import Image

def main():
 require_freeze(TASK/'run');assert read(TASK/'run/VERIFICATION.json')['status']=='PASS'
 out=TASK/'delivery';out.mkdir(exist_ok=True);target=out/'TASK-019_RESULTS.zip';manifest_path=out/'PACKAGE_MANIFEST.json'
 files=[]
 for p in TASK.rglob('*'):
  rel=p.relative_to(TASK)
  if not p.is_file() or '__pycache__' in p.parts or rel.parts[0]=='delivery':continue
  if rel.parts[0] in ['run','code','tests','evidence','handoff'] or len(rel.parts)==1:files.append(p)
 files=sorted(files);assert all(p.stat().st_size<15*1024*1024 for p in files)
 commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
 report=dict(kind='four-case actual-result review archive',code_and_report_commit=commit,prediction_code_commit=read(TASK/'run/PREDICTION_FREEZE.json')['code_commit'],created_UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),files={str(p.relative_to(TASK)):dict(sha256=sha(p),bytes=p.stat().st_size) for p in files},source_dependencies='Original repository lineage, pinned git objects, existing TASK018 renderer, original RGB/masks and GT remain external; identities and hashes recorded. No videos/weights/environments bundled.',prediction_frozen_files_included=True)
 for name in read(TASK/'run/PREDICTION_FREEZE.json')['files']:assert 'run/'+name in report['files'],name
 save(manifest_path,report)
 with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for p in files:z.write(p,str(p.relative_to(TASK)))
  z.write(manifest_path,'delivery/PACKAGE_MANIFEST.json')
 images=meshes=0
 with zipfile.ZipFile(target) as z:
  assert z.testzip() is None
  for name,item in report['files'].items():
   data=z.read(name);assert hashlib.sha256(data).hexdigest()==item['sha256']
   if name.endswith('.png'):
    with Image.open(io.BytesIO(data)) as im:im.load();images+=1
   if '/delivery/' in name and name.endswith('.ply'):
    m=trimesh.load(io.BytesIO(data),file_type='ply',process=False);assert np.isfinite(m.vertices).all();meshes+=1
    if name.endswith('/final_solid.ply'):assert m.is_watertight and m.is_winding_consistent and m.volume>0
 (out/'TASK-019_RESULTS.sha256').write_text(sha(target)+'  TASK-019_RESULTS.zip\n')
 save(out/'PACKAGE_CHECK.json',dict(status='PASS',zip_sha256=sha(target),zip_bytes=target.stat().st_size,entries_N=len(files)+1,images_decoded_N=images,delivery_meshes_read_N=meshes,code_and_report_commit=commit,all_payload_hashes_checked=True))
 print(read(out/'PACKAGE_CHECK.json'),flush=True)
if __name__=='__main__':main()
