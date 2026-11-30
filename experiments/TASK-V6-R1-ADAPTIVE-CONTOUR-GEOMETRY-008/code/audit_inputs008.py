"""008 read-only historical / P0 observation audit; GT is never read."""
import json,hashlib,datetime,subprocess
from pathlib import Path
T=Path(__file__).resolve().parents[1];W=T.parents[1];H=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-R1-GROWTH-007/experiments/TASK-V6-R1-CONTOUR-SPARSE-HERO-GROWTH-007')
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb')as f:
  while b:=f.read(1048576):h.update(b)
 return h.hexdigest()
def verify(rows):
 out=[]
 for r in rows:
  p=Path(r['path']);a=sha(p)if p.is_file()else None;out.append(dict(path=str(p),sha256=r['sha256'],bytes=p.stat().st_size if p.exists()else None,actual_sha256=a,verified=a==r['sha256']))
 return out
def asset(p):return dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)
def save(n,a):(T/n).write_text(json.dumps(a,indent=2,ensure_ascii=False)+'\n')
a=json.load(open(H/'CASES.json'));a.update(base_commit='8823c176059c368e6fb8429f4b2d37ccad9d4e81',selection_basis='Same 8 physical specimens and 11 P0 configurations as 007; mandatory diversity plus observation-only locally overthick IIa5.2/004. No case identity enters algorithm, weights, thresholds or topology permissions.',GT_read=False,physical_identity_rule='R5/R10 conditions of the same named polyp share physical specimen identity; never independent group denominator.',observation_diagnosed_overthick=dict(group='GP_IIa_5.2mm_closed_R10_single_refY',configuration='004',evidence='evidence/OBSERVATION_SCREEN.json',interpretation='P0 surface locally outside reliable raw HERO axial measurements in 3 optical-axis directions; not a claim about global GT thickness.'))
save('CASES.json',a)
old=json.load(open(H/'evidence/INPUT_AUDIT.json'));rows=verify(old['inputs']);new={k:v for k,v in old.items()if k not in ['inputs','UTC','failures','case_manifest','same_start_controls']};new.update(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),audit_method='Rehashed each of 007 retained R1→003 raw input dependencies, then freshly loaded each 003 configuration and raycast its P0 for signed observation screen. No final Body loaded.',case_manifest=asset(T/'CASES.json'),prior_audit=asset(H/'evidence/INPUT_AUDIT.json'),inputs=rows,failures=[r for r in rows if not r['verified']],verified_assets_N=sum(r['verified']for r in rows),GT_geometry_read=False,GT_manifest_read=False,same_start_controls='007 final predictions remain readonly controls; all scientific runs begin from listed 003 body/work_body and b003.',observation_screen=asset(T/'evidence/OBSERVATION_SCREEN.json'));save('evidence/INPUT_AUDIT.json',new)
f=json.load(open(H/'PREDICTION_FREEZE.json'));rows=verify(f['files']);save('evidence/READONLY007.json',dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),scope='All 4603 unique files listed by original 007 pre-GT prediction freeze; bytes read only for SHA-256, no GT manifest or shape is opened.',root=str(H),freeze=asset(H/'PREDICTION_FREEZE.json'),files=rows,verified_N=sum(r['verified']for r in rows),failures=[r for r in rows if not r['verified']],GT_read=False));print('input',new['verified_assets_N'],len(new['failures']),'readonly',sum(r['verified']for r in rows),len(rows),flush=True)
