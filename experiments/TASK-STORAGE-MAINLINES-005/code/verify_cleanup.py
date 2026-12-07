"""Post-cleanup content, compatibility-path and archive recovery checks."""
from pathlib import Path
import os,gzip,json,tempfile,collections,subprocess
from inventory import OUT,HOME,digest,save
from restore_file import restore

def main():
    with gzip.open(OUT/'EXECUTION_LEDGER.jsonl.gz','rt') as f:rows=[json.loads(line) for line in f]
    cache={};counts=collections.Counter();sources={};aliases=[];retired=[]
    for row in rows:
        if row['status']!='DONE':continue
        p=Path(row['path']);counts[row['category']]+=1
        if row['category']=='duplicate_aliases':
            assert p.is_symlink() and p.resolve()==Path(row['retained_at']).resolve()
            q=Path(row['retained_at']);s=q.stat();key=(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)
            if key not in cache:cache[key]=digest(q)
            assert cache[key]==row['sha256']
            aliases.append(row);sources[str(q)]=row['sha256']
        else:
            assert not p.exists() and not p.is_symlink(),('DELETED_PATH_REAPPEARED',p)
            if row['category']=='archive_deletions':retired.append(row)
    restoration=[]
    with tempfile.TemporaryDirectory(prefix='storage005-restore-',dir=OUT) as tmp:
        for i,row in enumerate([retired[0],aliases[0],aliases[-1]]):
            restoration.append(restore(row['path'],str(Path(tmp)/('recovered_'+str(i)))))
    modified_before=json.loads((OUT/'MODIFIED_TRACKED_BEFORE.json').read_text())
    # Existing tracked modifications were excluded from cleanup; freeze their status separately.
    for repo in modified_before:
        for path in repo['modified_paths']:
            assert path not in {r['path'] for r in rows},('USER_MODIFIED_PATH_TOUCHED',path)
    save('RETAINED_DUPLICATE_COPIES.json',sources)
    save('RESTORE_VERIFICATION.json',dict(status='PASS',cases=restoration,temporary_restored_files_removed=True))
    save('CLEANUP_VERIFICATION.json',dict(status='PASS',verified_counts=dict(counts),canonical_files=len(sources),
         dangling_new_aliases=0,content_mismatches=0,user_modified_tracked_paths_touched=0,
         original_ZIP_sha256=digest(HOME/'polyp_research/smart_endoscope_20260805.zip')))
    print('VERIFIED',dict(counts),'retained canonical copies',len(sources),flush=True)

if __name__=='__main__':main()
