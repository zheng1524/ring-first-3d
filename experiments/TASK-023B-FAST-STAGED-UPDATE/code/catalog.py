"""Read-only identity and scheduling adapter; no GT geometry influences selection."""
from pathlib import Path
import json,csv,re,hashlib
TASK=Path(__file__).resolve().parents[1];ROOT=TASK.parents[1];WT=ROOT.parent
INDEX=WT/'TASK-V6-R1-BASE-FIRST-003/experiments/TASK-V6-R1-BASE-FIRST-HERO-ALIGNMENT-003/ALIGNED_INITIALIZATION_INDEX.json'
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,x):Path(p).parent.mkdir(parents=True,exist_ok=True);Path(p).write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
def identity(group):
 m=re.search(r'GP_(IIa|Ip|Is)_([0-9.]+)mm',group);return m[1],float(m[2])
def main():
 rows=read(INDEX)['configs'];joint=[r for r in rows if r['configuration'].startswith('JOINT')];covered={v for r in joint for v in r['videos']};keep=[r for r in rows if r in joint or not set(r['videos'])<=covered];assert len(keep)==65
 existing=[('Ip103_R5','Ip',10.3,5,'JOINT'),('Ip20_R10_005','Ip',20,10,'005'),('IIa45_R10','IIa',4.5,10,'JOINT'),('Is48_R5','Is',4.8,5,'JOINT'),('Ip88_R10','Ip',8.8,10,'JOINT'),('Ip12_R10_005','Ip',12,10,'005')]
 new=[('IIa14_R5','IIa',14,5,'JOINT'),('IIa95_R10','IIa',9.5,10,'JOINT'),('IIa52_R10_004','IIa',5.2,10,'004'),('Ip29_R10','Ip',2.9,10,'JOINT'),('Ip62_R5','Ip',6.2,5,'JOINT'),('Ip64_R10','Ip',6.4,10,'JOINT'),('Ip56_R10_004','Ip',5.6,10,'004'),('Is65_R10','Is',6.5,10,'JOINT'),('Is7_R10','Is',7,10,'JOINT'),('Is979_R10','Is',9.79,10,'JOINT')]
 cases=[]
 for phase,specs in [('existing',existing),('new10',new)]:
  for name,morph,diam,ring,config in specs:
   matches=[r for r in keep if identity(r['group'])==(morph,diam) and f'_R{ring}_' in r['group'] and r['configuration']==config];assert len(matches)==1,(name,len(matches));r=matches[0];cases.append(dict(id=name,phase=phase,group=r['group'],configuration=config,ring=ring,diameter_mm=diam,morphology=morph,index003=rows.index(r),record=r))
 save(TASK/'CASES.json',cases);save(TASK/'DEDUPLICATED_CATALOG.json',dict(index=str(INDEX),sha256=sha(INDEX),original_N=93,joint_N=len(joint),removed_single_N=28,remaining_N=65,groups_N=39,configs=keep,selection='Ten additional distinct acquisition groups: 3 IIa, 4 Ip, 3 Is, qualified JOINT priority, no GT-based selection'))
 dxy=Path('/home/liu/new-polyp-dxy/validation/frozen39/GT_mapping.csv');hist=Path('/home/liu/polyp_research/result/complete_morphometry_volume_network/training_data/evaluation_manifest.csv');dr=list(csv.DictReader(dxy.open()));hr=list(csv.DictReader(hist.open()));cache=[]
 for p in WT.glob('*/experiments/*/evidence/*GT*MANIFEST*.json'):
  x=read(p)
  for e in x.get('entries',[]):
   if e.get('mesh_path') and Path(e['mesh_path']).exists():cache.append(e)
 blends=[]
 for root in ['/home/liu/polyp_research/新建息肉建模(1)','/home/liu/ultralytics-main/polyp_detection/息肉建模']:
  blends+=list(Path(root).rglob('*.blend'))
 prior=Path('/home/liu/polyp_research/experiments/dxy_remeasurement_20260917/01_inputs/blender_gt_mapping.csv');pr=list(csv.DictReader(prior.open()));mapping=[]
 for g in sorted({r['group'] for r in keep}):
  d=next(r for r in dr if r['group']==g);h=[r for r in hr if identity(r['group'])==identity(g)];binding=[r for r in pr if r['group_key']==g];names=sorted({r['blender_model_name'] for r in h if r['blender_model_name']}|{r['blender_model'] for r in binding if r['blender_model']});cc=[r for r in cache if identity(r['group'])==identity(g)];exact=[r for r in cc if r['group']==g];chosen=(exact or cc or [None])[0];bp=[p for p in blends if p.parent.name in names and p.name=='息肉.blend']
  entry=dict(group=g,DXY_row=d,DXY_sha256=sha(dxy),historical_matching_rows=h,historical_manifest_sha256=sha(hist),blender_names=names,cache=chosen,blend_candidates=[dict(path=str(p),sha256=sha(p)) for p in bp],status='VERIFIED_CACHED_EXPORT' if chosen else ('MATCHED_ORIGINAL_BLENDER' if bp else 'GT_MAPPING_UNRESOLVED'),GT_for_evaluation_only=True,scale_fitting=False)
  if d.get('metadata_correction'):
   sourcefile=Path(d['GT_source_file']);token=sourcefile.parent.name if sourcefile.suffix=='.blend' else sourcefile.stem;bp=[p for p in blends if p.parent.name==token and p.name=='息肉.blend'];assert bp,(g,token)
   entry.update(blender_names=[token],cache=chosen,blend_candidates=[dict(path=str(p),sha256=sha(p)) for p in bp],status='MATCHED_DXY_CORRECTED_BLENDER',binding_rule='Frozen DXY explicit user correction supersedes older historical manifest')
  elif not bp and chosen is None:
   morph,diam=identity(g);prefix={'Ip':'01p','Is':'01s','IIa':'02a'}[morph];matches=[]
   for p in blends:
    m=re.match(r'^(01p|01s|02a)-([0-9.]+)(?:-|$)',p.parent.name)
    if p.name=='息肉.blend' and m and m[1]==prefix and float(m[2])==diam:matches.append(p)
   if matches:
    entry.update(blender_names=sorted({p.parent.name for p in matches}),blend_candidates=[dict(path=str(p),sha256=sha(p)) for p in matches],status='MATCHED_DXY_NAME_IDENTIFIER',binding_rule='Exact morphology/numeric model-name identifier in author directory; physical specimen tracking not independently verified')
  entry.update(DXY_prior_binding=binding,DXY_prior_sha256=sha(prior));mapping.append(entry)
 save(TASK/'GT_IDENTITY_MAP.json',mapping);print('configs',len(keep),'cases',len(cases),'GT mapping',{s:sum(r['status']==s for r in mapping) for s in {r['status'] for r in mapping}})
 for c in cases:
  d=next(r for r in dr if r['group']==c['group']);c['original_morphology']=c['morphology'];c['original_nominal_diameter_mm']=c['diameter_mm'];c['morphology'],c['diameter_mm']=identity(d['display_group']);c['display_group']=d['display_group'];c['DXY_metadata_correction']=d.get('metadata_correction','')
 save(TASK/'CASES.json',cases)
if __name__=='__main__':main()
