"""Seal exact cleanup candidates, with recoverability and no-active-use evidence."""
from pathlib import Path
import os,json,gzip,zipfile,hashlib,collections,time,subprocess,stat
from inventory import TASK,OUT,HOME,digest,save,ROOTS

def opened_paths():
    paths=set()
    for proc in Path('/proc').iterdir():
        if not proc.name.isdigit():continue
        try:
            for fd in (proc/'fd').iterdir():
                try:
                    p=os.readlink(fd)
                    if p.startswith('/'):paths.add(str(Path(p.removesuffix(' (deleted)')).resolve()))
                except OSError:pass
            for line in (proc/'maps').read_text().splitlines():
                fields=line.split(maxsplit=5)
                if len(fields)==6 and fields[5].startswith('/'):paths.add(fields[5].removesuffix(' (deleted)'))
        except (OSError,PermissionError):pass
    return paths

def record(p,reason):
    s=p.lstat()
    assert stat.S_ISREG(s.st_mode) and not p.is_symlink()
    return dict(path=str(p),size=s.st_size,blocks=s.st_blocks*512,dev=s.st_dev,ino=s.st_ino,
                nlink=s.st_nlink,mtime_ns=s.st_mtime_ns,sha256=digest(p),reason=reason)

def main():
    with gzip.open(OUT/'PROTECTED_BEFORE.json.gz','rt') as f:protected=json.load(f)
    assert not protected['failures']
    guard={r['path'] for r in protected['files']}|{r['resolved'] for r in protected['files']}
    opened=opened_paths();dirty=set();repo_status=[]
    for root in ROOTS+list((HOME/'.config/superpowers/worktrees/ring_first_3d_workspace').iterdir()):
        if not (root/'.git').exists():continue
        result=subprocess.run(['git','-C',str(root),'diff','--name-only','--diff-filter=M','HEAD','-z'],capture_output=True)
        if result.returncode:continue
        changed=[str(root/os.fsdecode(x)) for x in result.stdout.split(b'\0') if x]
        dirty.update(changed);repo_status.append(dict(root=str(root),modified_paths=changed))
    save('MODIFIED_TRACKED_BEFORE.json',repo_status)
    archive=HOME/'polyp_research/smart_endoscope_20260805.zip'
    archive_hash=digest(archive)
    assert archive_hash=='daff4f3ecaeba826490c5de3b352d188f115a0bc34b1abe1b0da69f31776c6e2'
    retired=[]
    data_roots=[HOME/'polyp_research/smart_endoscope_20260805',HOME/'ring_first_3d_workspace/smart_endoscope_20260805 (1)']
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            if not info.filename.endswith('/old_outputs.npz') or '/old_model/' not in info.filename:continue
            h=hashlib.sha256()
            with z.open(info) as stream:
                for b in iter(lambda:stream.read(4*1024**2),b''):h.update(b)
            for root in data_roots:
                p=root/Path(info.filename).relative_to('smart_endoscope_20260805')
                if not p.is_file() or p.is_symlink():continue
                assert str(p) not in guard and str(p.resolve()) not in guard,('PROTECTED_OLD_MODEL',p)
                if str(p.resolve()) in opened or str(p) in dirty:continue
                row=record(p,'Obsolete old_model segmentation tensor; exact member retained in original immutable ZIP; no active mainline reference')
                assert row['sha256']==h.hexdigest() and row['size']==info.file_size
                retired.append(dict(row,archive=str(archive),archive_sha256=archive_hash,member=info.filename,member_crc=info.CRC))
    retired_paths={r['path'] for r in retired}
    with gzip.open(OUT/'DUPLICATES.json.gz','rt') as f:duplicates=json.load(f)
    aliases=[];skipped=collections.Counter()
    def priority(row):
        p=row['path']
        return (p not in guard,not p.startswith(str(HOME/'ring_first_3d_workspace')),not p.startswith(str(HOME/'polyp_research')),len(Path(p).parts),p)
    for group in duplicates:
        members=[r for r in group['members'] if r['path'] not in retired_paths]
        if len(members)<2:continue
        keep=min(members,key=priority)
        for row in members:
            p=Path(row['path'])
            if row is keep or (row['dev'],row['ino'])==(keep['dev'],keep['ino']):continue
            if str(p) in guard or str(p.resolve()) in guard:skipped['protected']+=1;continue
            if str(p) in dirty:skipped['modified_tracked']+=1;continue
            if str(p.resolve()) in opened:skipped['opened_or_mapped']+=1;continue
            if row['nlink']!=1:skipped['hardlinked']+=1;continue
            aliases.append(dict(row,sha256=group['sha256'],retained_at=keep['path'],retained_ino=keep['ino'],
                                reason='Exact SHA256 duplicate physical copy; preserve old path using relative symlink to retained original'))
    # Only old network-cache buckets; never the current Code WebStorage bucket 9.
    cache_roots=[HOME/'.config/Code/WebStorage'/b/'CacheStorage' for b in ['7','8','10','11','12']]
    cache_roots += [HOME/'.cache/pip',HOME/'.cache/thumbnails',HOME/'.local/share/io.github.clash-verge-rev.clash-verge-rev/logs']
    caches=[];cutoff=time.time()-7*86400
    for root in cache_roots:
        for parent,dirs,names in os.walk(root,followlinks=False):
            for name in names:
                p=Path(parent)/name
                if p.is_symlink() or not p.is_file() or p.stat().st_mtime>cutoff:continue
                if str(p.resolve()) in opened or str(p) in guard:continue
                caches.append(record(p,'Stale regenerable browser/package thumbnail cache or rotated proxy service log; older than 7 days and not open/mapped'))
    plan=dict(archive_deletions=retired,duplicate_aliases=aliases,cache_deletions=caches)
    with gzip.open(OUT/'CLEANUP_PLAN.json.gz','wt') as f:json.dump(plan,f,ensure_ascii=False)
    summary={k:dict(files=len(v),allocated_bytes=sum(r['blocks'] for r in v)) for k,v in plan.items()}
    summary['duplicate_skips']=dict(skipped)
    save('CLEANUP_PLAN_SUMMARY.json',summary)
    save('CACHE_ROOTS.json',list(map(str,cache_roots)))
    print(json.dumps(summary),flush=True)

if __name__=='__main__':main()
