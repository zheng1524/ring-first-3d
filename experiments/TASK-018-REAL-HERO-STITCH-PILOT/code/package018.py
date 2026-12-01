"""Package selected reviewable real surfaces, source mappings, figure and report."""
from geometry018 import *
import argparse,subprocess,zipfile,tempfile,json
TASK=Path(__file__).resolve().parents[1]

def main(run,dest):
    assert not dest.exists(),'PACKAGE_EXISTS_PRESERVE_PRIOR_DELIVERY'
    code_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    files={}
    for case in read(run/'CONFIG.json')['cases']:
        folder=run/case['id'];prefix='cases/'+case['id']+'/'
        for p in (folder/'delivery').iterdir():
            if p.is_file():files[prefix+p.name]=p
        for name in ['SOURCE.json','SELECTION.json','FRAMES.json','AVAILABLE_SOURCES.json','INPUT_HASHES.json','RING_PROJECTION_CHECK.json','A_SOURCE.json','B_SOURCE.json']:
            files[prefix+'provenance/'+name]=folder/name
        for name in ['GEOMETRY.csv','HELDOUT_FRAMES.csv','HELDOUT_SUMMARY.csv','UNIQUE_AREA.csv','INDEPENDENCE.json','PROTOCOL.json']:
            files[prefix+'metrics/'+name]=folder/'evaluation'/name
        files[prefix+'ESTIMATES.json']=folder/'prediction/ESTIMATES.json'
    for name,p in [('TECHNICAL_REPORT.md',TASK/'TECHNICAL_REPORT.md'),('OVERVIEW.png',run/'OVERVIEW.png'),('RESULTS.csv',run/'SUMMARY.csv'),('VERIFICATION.json',run/'VERIFICATION.json'),('BOUNDS_AUDIT.json',run/'BOUNDS_AUDIT.json'),('INPUT_FREEZE.json',run/'INPUT_FREEZE.json'),('PREDICTION_FREEZE.json',run/'PREDICTION_FREEZE.json'),('config.json',TASK/'config.json'),('IMPLEMENTATION_PLAN.md',TASK/'IMPLEMENTATION_PLAN.md')]:files[name]=p
    for name in ['SOURCE_BOUNDARY_AUDIT.json','SOURCE_BOUNDARY_GUARD_TEST.json']:
        files['evidence/'+name]=TASK/'evidence'/name
    for name in ['reproduce.sh','env.sh']:
        files[name]=TASK/name
    files['qa/strict_sources018.py']=TASK/'qa/strict_sources018.py'
    manifest=dict(code_commit=code_commit,base_commit='41d27c6fdcb1c4aa64e3d384866ecba91889e2c7',files={k:sha(p) for k,p in files.items()},units='mm',entities_N=5,images='actual frozen real RGB; no generated scene',reproduce='bash experiments/TASK-018-REAL-HERO-STITCH-PILOT/reproduce.sh /absolute/new/output',workspace=str(ROOT),input_dependencies='original hashes and paths in each cases/*/provenance; no raw videos/weights in ZIP')
    readme='TASK-018 真实HERO可见曲面\n\n每例 cases/<ID>/ 内：\n- stitched_visible.ply：先拼接路线，A蓝/B橙；开放片，不是完整实体。\n- body_first_visible.ply：逐份对准P1路线。\n- body_P1.ply：同坐标初始主体。\n- raw_visible.ply：本轮增量之前的叠加。\n- source_A_separate.ply / source_B_separate.ply：完整可检查来源片。\n- SOURCE_MAPPING.npz / SURFACE.json：来源、原面/顶点ID、单位、坐标、已有与新增变换。\n\nMeshLab/CloudCompare直接打开同一例文件即可叠加，不要自动居中/缩放。不同实体坐标不能相互叠加。\nRESULTS.csv每例一行；OVERVIEW.png五例总览和唯一局部放大；TECHNICAL_REPORT.md为中文报告。\n报告内仓库相对链接请在仓库查看；ZIP中的图为OVERVIEW.png，指标表为RESULTS.csv。\n无真实GT位姿，无独立留出深度；相容面积不是解剖精度。\n代码提交：'+code_commit+'\n复跑：'+manifest['reproduce']+'\n'
    dest.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name,p in sorted(files.items()):z.write(p,name)
        z.writestr('MANIFEST.json',json.dumps(manifest,ensure_ascii=False,indent=2));z.writestr('README.txt',readme)
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None
        import hashlib
        for name,h in manifest['files'].items():assert hashlib.sha256(z.read(name)).hexdigest()==h,name
        with tempfile.TemporaryDirectory(prefix='task018_zip_') as td:
            for name in z.namelist():
                if name.endswith('.ply'):
                    p=Path(td)/Path(name).name;p.write_bytes(z.read(name));m=trimesh.load(p,process=False)
                    assert len(np.unique(m.faces))==len(m.vertices) and np.isfinite(m.vertices).all()
    save(TASK/'evidence/PACKAGE_VERIFICATION.json',dict(status='PASS',zip=str(dest),zip_sha256=sha(dest),bytes=dest.stat().st_size,entries=len(files)+2,PLY_reloaded=30,code_commit=code_commit,all_file_hashes_match=True))
    print('ZIP verified',dest,dest.stat().st_size,'bytes',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--dest',type=Path,required=True);a=p.parse_args();main(a.run,a.dest)
