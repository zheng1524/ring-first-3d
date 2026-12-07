"""Same file/inode accounting after cleanup, plus deep shared-directory inventory."""
from pathlib import Path
import os,stat,json,gzip,collections,csv,subprocess
from inventory import ROOTS,TASK,OUT,HOME,save

def main():
    seen=set();dirs=collections.Counter();counts=collections.Counter()
    for root in ROOTS:
        for parent,subdirs,names in os.walk(root,followlinks=False):
            if Path(parent).is_relative_to(TASK):subdirs[:]=[];continue
            for name in names:
                p=Path(parent)/name
                try:s=p.lstat()
                except OSError:continue
                if not (stat.S_ISREG(s.st_mode) or stat.S_ISLNK(s.st_mode)):continue
                key=(s.st_dev,s.st_ino)
                if key in seen:continue
                seen.add(key);q=p.parent
                while q.is_relative_to(root):dirs[str(q)]+=s.st_blocks*512;counts[str(q)]+=1;q=q.parent
    before={r['path']:r for r in json.loads((OUT/'DIRECTORIES_BEFORE.json').read_text())}
    rows=[dict(path=p,before_bytes=before.get(p,{}).get('allocated_bytes',0),after_bytes=dirs[p],
               released_bytes=before.get(p,{}).get('allocated_bytes',0)-dirs[p],files_after=counts[p]) for p in set(before)|set(dirs)]
    rows.sort(key=lambda r:-max(r['before_bytes'],r['after_bytes']))
    with gzip.open(OUT/'DIRECTORIES_BEFORE_AFTER.json.gz','wt') as f:json.dump(rows,f,ensure_ascii=False)
    large=[r for r in rows if max(r['before_bytes'],r['after_bytes'])>=50*1024**2]
    with (OUT/'LARGE_DIRECTORIES.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(large[0]),lineterminator='\n');w.writeheader();w.writerows(large)
    save('ROOT_SPACE_BEFORE_AFTER.json',[r for r in rows if r['path'] in list(map(str,ROOTS))])
    shared=['.config/Code','.config/LarkShell','.codex','.local','miniconda3','.cache','.npm',
            'continuum_robot_hardware_bringup','文档','下载','Documents','ultralytics-main','sam2','.vscode','blender','opencv']
    output=[]
    for name in shared:
        result=subprocess.run(['du','-x','-B1','--max-depth=5',str(HOME/name)],capture_output=True,text=True)
        for line in result.stdout.splitlines():
            size,path=line.split('\t',1)
            if int(size)>=50*1024**2:output.append(dict(path=path,allocated_bytes=int(size)))
    save('SHARED_LARGE_DIRECTORIES.json',sorted(output,key=lambda r:-r['allocated_bytes']))
    print('SCANNED',len(rows),'research directories;',len(large),'large research branches;',len(output),'large shared branches')

if __name__=='__main__':main()
