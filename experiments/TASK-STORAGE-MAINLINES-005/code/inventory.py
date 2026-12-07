"""Read-only file-level inventory and content duplicate audit of research roots."""
from pathlib import Path
import os, stat, json, gzip, hashlib, collections, time

TASK=Path(__file__).resolve().parents[1]
OUT=TASK/'audit'; OUT.mkdir(exist_ok=True)
HOME=Path('/home/liu')
ROOTS=[HOME/'polyp_research',HOME/'new-polyp-dxy',HOME/'new-polyp-dxy-hero-scene',
       HOME/'ring-first-hero-core',HOME/'.config/superpowers/worktrees/ring_first_3d_workspace',
       HOME/'research_storage_cleanup']+sorted(HOME.glob('ring_first_3d_*'))
ROOTS=[p for p in ROOTS if p.is_dir()]
SKIP_DUP={'.git','.venv','venv','vendor','site-packages','__pycache__'}
EXT={'.png','.jpg','.jpeg','.npz','.npy','.ply','.ckpt','.zip','.gz','.mp4','.mkv','.avi','.safetensors','.pt','.pth','.glb','.obj','.tif','.exr'}

def digest(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(4*1024**2),b''):h.update(b)
    return h.hexdigest()

def save(name,x): (OUT/name).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')

def main():
    before=os.statvfs(HOME)
    save('SPACE_BEFORE.json',dict(available_bytes=before.f_bavail*before.f_frsize,free_bytes=before.f_bfree*before.f_frsize,epoch=time.time()))
    dirs=collections.Counter(); counts=collections.Counter(); sizes=collections.defaultdict(list)
    seen=set(); errors=[]; total=0
    with gzip.open(OUT/'FILES_BEFORE.jsonl.gz','wt') as out:
        for root in ROOTS:
            for parent,subdirs,names in os.walk(root,followlinks=False):
                if Path(parent).is_relative_to(TASK): subdirs[:]=[]; continue
                for name in names:
                    p=Path(parent)/name
                    try: s=p.lstat()
                    except OSError as ex: errors.append([str(p),str(ex)]); continue
                    if not (stat.S_ISREG(s.st_mode) or stat.S_ISLNK(s.st_mode)):continue
                    row=dict(path=str(p),size=s.st_size,blocks=s.st_blocks*512,dev=s.st_dev,ino=s.st_ino,nlink=s.st_nlink,mode=s.st_mode,mtime_ns=s.st_mtime_ns,symlink=stat.S_ISLNK(s.st_mode))
                    if row['symlink']:row['target']=os.readlink(p)
                    out.write(json.dumps(row,ensure_ascii=False)+'\n');total+=1
                    identity=(s.st_dev,s.st_ino)
                    if identity not in seen:
                        seen.add(identity)
                        q=p.parent
                        while q.is_relative_to(root):dirs[str(q)]+=row['blocks']; counts[str(q)]+=1;q=q.parent
                    if not row['symlink'] and s.st_size>=16384 and p.suffix.lower() in EXT and not set(p.parts)&SKIP_DUP:
                        sizes[s.st_size].append(row)
            print('INVENTORIED',root,total,flush=True)
    save('DIRECTORIES_BEFORE.json',[dict(path=p,allocated_bytes=b,unique_files=counts[p]) for p,b in dirs.most_common()])
    save('INVENTORY_SUMMARY.json',dict(roots=list(map(str,ROOTS)),file_paths=total,unique_inodes=len(seen),errors=errors))
    groups=[]; hashed=0
    for size,rows in sizes.items():
        if len({(r['dev'],r['ino']) for r in rows})<2:continue
        byhash=collections.defaultdict(list);cache={}
        for row in rows:
            key=(row['dev'],row['ino'])
            if key not in cache:cache[key]=digest(row['path']);hashed+=1
            byhash[cache[key]].append(row)
        for h,members in byhash.items():
            unique={(r['dev'],r['ino']):r for r in members}
            if len(unique)>1:
                groups.append(dict(sha256=h,size=size,members=members,potential_allocated_bytes=sum(r['blocks'] for r in unique.values())-next(iter(unique.values()))['blocks']))
    groups.sort(key=lambda x:-x['potential_allocated_bytes'])
    with gzip.open(OUT/'DUPLICATES.json.gz','wt') as f:json.dump(groups,f,ensure_ascii=False)
    save('DUPLICATE_SUMMARY.json',dict(groups=len(groups),hashed_files=hashed,potential_allocated_bytes=sum(x['potential_allocated_bytes'] for x in groups),top=[dict(sha256=g['sha256'],size=g['size'],potential=g['potential_allocated_bytes'],paths=[r['path'] for r in g['members']]) for g in groups[:30]]))
    print('DUPLICATES',len(groups),sum(x['potential_allocated_bytes'] for x in groups),flush=True)

if __name__=='__main__':main()
