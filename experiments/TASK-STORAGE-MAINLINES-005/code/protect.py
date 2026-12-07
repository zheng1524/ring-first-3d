"""Freeze current scientific dependencies before any deletion; verify again after."""
from pathlib import Path
import os,json,gzip,sys,collections,subprocess
from inventory import TASK,OUT,HOME,digest,save
W=HOME/'ring_first_3d_workspace'
WT=HOME/'.config/superpowers/worktrees/ring_first_3d_workspace'
NEW=HOME/'ring_first_3d_ab_ring_sift_parity_003/experiments'
expected={};origins=collections.defaultdict(set)

def add(p,h,origin):
    if not isinstance(p,str) or not p.startswith('/'):return
    if not isinstance(h,str) or len(h)!=64:return
    if p in expected and expected[p]!=h:raise ValueError(('CONFLICT',p))
    expected[p]=h;origins[p].add(origin)

def scan(x,origin):
    if isinstance(x,dict):
        for k,v in x.items():
            if k.startswith('/'):add(k,v,origin)
            if isinstance(v,str) and v.startswith('/'):
                candidates=[k+'_sha256',k.replace('_path','')+'_sha256']
                if k in ('path','mesh_path'):candidates+=['sha256']
                if k=='native_depth':candidates+=['native_sha256']
                for key in candidates:
                    if key in x:add(v,x[key],origin)
            scan(v,origin)
    elif isinstance(x,list):
        for v in x:scan(v,origin)

def roots():
    named=[(HOME/'new-polyp-dxy','DXY_MAINLINE'),(HOME/'new-polyp-dxy-hero-scene','PUBLISHED_HERO_SCENE'),
      (W/'runs/v6_r1_full_b_001','R1_FROZEN'),(W/'cache/v6_r1','R1_INPUT_CACHE'),
      (W/'assets','RAW_GT_AND_RETAINED_MAINLINE'),(W/'runs/m2f5_unified/cad','CAD_PRIOR'),
      (W/'runtime','SHARED_RUNTIME'),(W/'src','MAINLINE_CODE'),(W/'mainline','MAINLINE_ENTRYPOINTS'),(W/'tools','LOCAL_UNCOMMITTED_TOOLS')]
    for name in ['ring_first_3d_ab_ring_hero_001','ring_first_3d_ab_ring_sift_expand_002','ring_first_3d_ab_ring_sift_parity_003']:
        named.append((HOME/name,'LATEST_AB_COMPARISONS'))
    for tree,experiment in [
      ('TASK-V6-R1-M4-002','TASK-V6-R1-M4-REGISTRATION-MAINLINE-002'),
      ('TASK-V6-R1-BODY-INIT-002','TASK-V6-R1-DXY-HERO-BODY-INIT-002'),
      ('TASK-V6-R1-BASE-FIRST-003','TASK-V6-R1-BASE-FIRST-HERO-ALIGNMENT-003'),
      ('TASK-021','TASK-021-MULTI-HERO-HEAD-REFINEMENT'),('TASK-022','TASK-023B-FAST-STAGED-UPDATE'),
      ('TASK-022','TASK-024-REGISTERED-HERO-HEIGHT')]:named.append((WT/tree/'experiments'/experiment,experiment))
    return named

def main():
    mode=sys.argv[1]
    if mode=='before':
        prior=json.loads((W/'experiments/TASK-025-3D-STORAGE-CLEANUP/expanded/RETAINED_final.json').read_text())
        for row in prior['files']:add(row['path'],row['expected_sha256'],row['origins'])
        for p in [NEW/'TASK-AB-RING-SIFT-PARITY-003/provenance/INPUT_FREEZE.json',
                  NEW/'TASK-AB-HERO-NOCAD-VIS-004/provenance/INPUT_HASHES.json',
                  HOME/'ring_first_3d_ab_ring_sift_expand_002/experiments/TASK-AB-RING-SIFT-EXPAND-002/provenance/SOURCES.json']:
            scan(json.loads(p.read_text()),str(p))
        for p in (NEW/'TASK-AB-RING-SIFT-PARITY-003/local_results/hero').glob('*/RESULT.json'):
            scan(json.loads(p.read_text()),'INDEPENDENT_SIFT_HERO')
        # Capture every actual file inside the active stage, not the whole worktree.
        for root,label in roots():
            for parent,dirs,names in os.walk(root,followlinks=False):
                dirs[:]=[d for d in dirs if d not in {'.git','__pycache__','.pytest_cache'}]
                if Path(parent).is_relative_to(TASK):dirs[:]=[];continue
                for name in names:
                    p=Path(parent)/name
                    if p.is_file():origins[str(p)].add(label)
        for p in origins:
            if p not in expected:expected[p]=None
    else:
        with gzip.open(OUT/'PROTECTED_BEFORE.json.gz','rt') as f:baseline=json.load(f)
        for row in baseline['files']:
            if row['ok']:add(row['path'],row['actual_sha256'],'before validated')
    rows=[];failures=[];cache={};categories=collections.defaultdict(set);unique_bytes={}
    for i,(name,wanted) in enumerate(sorted(expected.items())):
        p=Path(name)
        try:
            s=p.stat();key=(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)
            if key not in cache:cache[key]=digest(p)
            h=cache[key];ok=wanted is None or h==wanted
            row=dict(path=name,resolved=str(p.resolve()),actual_sha256=h,expected_sha256=wanted,ok=ok,
                     bytes=s.st_size,blocks=s.st_blocks*512,dev=s.st_dev,ino=s.st_ino,origins=sorted(origins[name]))
            unique_bytes[(s.st_dev,s.st_ino)]=s.st_blocks*512
            for label in origins[name]:categories[label].add((s.st_dev,s.st_ino))
        except OSError as ex:row=dict(path=name,expected_sha256=wanted,ok=False,error=str(ex))
        rows.append(row)
        if not row['ok']:failures.append(row)
        if i%10000==0:print('PROTECT',mode,i,'/',len(expected),'failed',len(failures),flush=True)
    result=dict(files=rows,failures=failures,paths=len(rows),unique_inodes=len(unique_bytes),allocated_bytes=sum(unique_bytes.values()),
                categories={k:dict(files=len(ids),allocated_bytes=sum(unique_bytes[i] for i in ids)) for k,ids in categories.items()})
    with gzip.open(OUT/('PROTECTED_'+mode.upper()+'.json.gz'),'wt') as f:json.dump(result,f,ensure_ascii=False)
    save('PROTECTED_'+mode.upper()+'_SUMMARY.json',{k:v for k,v in result.items() if k!='files'})
    print('PROTECTED',mode,len(rows),'failures',len(failures),flush=True)
    for row in failures[:10]:print(row,flush=True)
    if failures:raise SystemExit(1)

if __name__=='__main__':main()
