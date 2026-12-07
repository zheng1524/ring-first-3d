"""Execute ONLY a sealed, reviewed per-file plan; never recursively delete a tree."""
from pathlib import Path
import os,stat,json,gzip,time,collections
from inventory import OUT,HOME,digest,save,ROOTS
from plan_cleanup import opened_paths

def validate_source(row, guard):
    p=Path(row['path'])
    assert str(p) not in guard and str(p.resolve()) not in guard, ('PROTECTED',p)
    s=p.lstat()
    assert stat.S_ISREG(s.st_mode) and not p.is_symlink(),('NOT_REGULAR',p)
    assert (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_nlink)==(row['dev'],row['ino'],row['size'],row['mtime_ns'],row['nlink']),('IDENTITY_CHANGED',p)
    assert digest(p)==row['sha256'],('CONTENT_CHANGED',p)
    return s

def alias(row):
    p=Path(row['path']);q=Path(row['retained_at'])
    assert q.is_file() and not q.is_symlink() and q.stat().st_ino==row['retained_ino']
    assert digest(q)==row['sha256'],('KEEPER_CHANGED',q)
    relative=os.path.relpath(q,p.parent)
    tmp=p.with_name(p.name+'.storage005-link-tmp')
    assert not tmp.exists() and not tmp.is_symlink()
    tmp.symlink_to(relative)
    try:
        assert tmp.resolve()==q.resolve()
        os.replace(tmp,p)
    finally:
        if tmp.is_symlink():tmp.unlink()
    assert p.is_symlink() and p.resolve()==q.resolve()
    return dict(target=relative,resolved_target=str(q.resolve()),new_link_blocks=p.lstat().st_blocks*512)

def available():
    s=os.statvfs(HOME);return s.f_bavail*s.f_frsize

def main():
    plan_path=OUT/'CLEANUP_PLAN.json.gz'
    with gzip.open(plan_path,'rt') as f:plan=json.load(f)
    with gzip.open(OUT/'PROTECTED_BEFORE.json.gz','rt') as f:baseline=json.load(f)
    assert not baseline['failures']
    guard={r['path'] for r in baseline['files']}|{r['resolved'] for r in baseline['files']}
    all_actions=[r for rows in plan.values() for r in rows]
    paths={r['path'] for r in all_actions};assert len(paths)==len(all_actions)
    keepers={r['retained_at'] for r in plan['duplicate_aliases']}
    assert not paths&keepers, 'KEEPER_IS_SCHEDULED_FOR_REMOVAL'
    assert not paths&guard, 'PROTECTED_INTERSECTION'
    cache_roots=[Path(x) for x in json.loads((OUT/'CACHE_ROOTS.json').read_text())]
    for row in all_actions:
        p=Path(row['path'])
        assert any(p.is_relative_to(root) for root in ROOTS+cache_roots)
        assert '.git' not in p.parts and '.venv' not in p.parts
    archives={r['archive']:r['archive_sha256'] for r in plan['archive_deletions']}
    for p,h in archives.items():assert digest(p)==h, 'ARCHIVE_DRIFT'
    save('EXECUTION_START.json',dict(plan_sha256=digest(plan_path),available_bytes=available(),epoch=time.time(),planned=len(paths)))
    batches=[];done=[]
    ledger=OUT/'EXECUTION_LEDGER.jsonl.gz';assert not ledger.exists(),'DO_NOT_REPEAT_DESTRUCTIVE_EXECUTION'
    with gzip.open(ledger,'wt') as stream:
        for category,rows in plan.items():
            before=available();freed=0;skipped=0;count=0;opened=opened_paths()
            for i,row in enumerate(rows):
                if i%1000==0:opened=opened_paths()
                p=Path(row['path'])
                if str(p.resolve()) in opened:
                    record=dict(path=str(p),category=category,status='SKIP_ACTIVE');skipped+=1
                else:
                    s=validate_source(row,guard)
                    record=dict(row,category=category,status='DONE')
                    if category=='duplicate_aliases':
                        record.update(alias(row));released=s.st_blocks*512-record['new_link_blocks']
                    else:
                        p.unlink();released=s.st_blocks*512 if s.st_nlink==1 else 0
                    record['accounted_released_blocks']=released;freed+=released;count+=1
                stream.write(json.dumps(record,ensure_ascii=False)+'\n')
                if i%1000==0:stream.flush();print('APPLY',category,i,'/',len(rows),flush=True)
            batch=dict(category=category,done=count,skipped=skipped,accounted_released_blocks=freed,
                       available_before=before,available_after=available())
            batches.append(batch);save('EXECUTION_BATCHES.json',batches);print('BATCH_DONE',batch,flush=True)
    save('EXECUTION_COMPLETE.json',dict(status='COMPLETE',batches=batches,available_bytes=available(),epoch=time.time()))

if __name__=='__main__':main()
