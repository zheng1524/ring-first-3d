"""Archive bounded TASK020 review assets and verify the archived bytes."""
from pilot020 import *
import zipfile,io
from PIL import Image

def main():
 verify_frozen(TASK20/'run');assert read(TASK20/'run/VERIFICATION.json')['status']=='PASS'
 out=TASK20/'delivery';out.mkdir(exist_ok=True)
 files=sorted(p for p in TASK20.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.relative_to(TASK20).parts[0]!='delivery')
 assert all(p.stat().st_size<15*1024**2 for p in files)
 commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip();manifest=dict(code_and_report_commit=commit,prediction_code_commit=read(TASK20/'run/PREDICTION_FREEZE.json')['code_commit'],base_commit=BASE,files={str(p.relative_to(TASK20)):dict(sha256=sha(p),bytes=p.stat().st_size) for p in files},predictor_delta='019 fit_body upward contact residual only set to zero; modified file lives at experiments/TASK-019-FROZEN-HERO-SOLID-FIT/code/fit019.py in this commit',external_dependencies='Original 019 immutable features/source data and repository kernels, original real RGB/masks/GT and vpo runtime; no videos/weights/environments bundled',scope='four cases done; no additional fitting')
 save(out/'PACKAGE_MANIFEST.json',manifest);target=out/'TASK-020_RESULTS.zip'
 with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for p in files:z.write(p,str(p.relative_to(TASK20)))
  z.write(out/'PACKAGE_MANIFEST.json','delivery/PACKAGE_MANIFEST.json')
 images=meshes=0
 with zipfile.ZipFile(target) as z:
  assert z.testzip() is None
  for name,item in manifest['files'].items():
   data=z.read(name);assert hashlib.sha256(data).hexdigest()==item['sha256']
   if name.endswith('.png'):
    with Image.open(io.BytesIO(data)) as im:im.load();images+=1
   if '/delivery/' in name and name.endswith('.ply'):
    m=trimesh.load(io.BytesIO(data),file_type='ply',process=False);assert np.isfinite(m.vertices).all();meshes+=1
    if name.endswith('/new_head.ply'):assert m.is_watertight and m.is_winding_consistent and m.volume>0
 record=dict(status='PASS',zip_sha256=sha(target),zip_bytes=target.stat().st_size,entries_N=len(files)+1,images_decoded_N=images,delivery_meshes_read_N=meshes,code_and_report_commit=commit)
 save(out/'PACKAGE_CHECK.json',record);(out/'TASK-020_RESULTS.sha256').write_text(sha(target)+'  TASK-020_RESULTS.zip\n');print(record,flush=True)
if __name__=='__main__':main()
