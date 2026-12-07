"""Freeze all original inputs and outcome-independent A/B eligibility before SIFT.

This adapter only reads historical input/status files. It does not import a
solver, inspect new results, choose edges, or change scientific kernels.
"""
from pathlib import Path
import csv, hashlib, json, time
import numpy as np
TASK=Path(__file__).resolve().parents[1]
OLD=Path('/home/liu/ring_first_3d_ab_ring_hero_001/experiments/TASK-AB-RING-HERO-001')
WS=Path('/home/liu/ring_first_3d_workspace')
HIST=WS/'runs/v6_r1_full_b_001/HIST'
M4=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-R1-M4-002/experiments/TASK-V6-R1-M4-REGISTRATION-MAINLINE-002')

def read(p): return json.loads(Path(p).read_text())
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(8*1024*1024),b''): h.update(b)
 return h.hexdigest()
def save(p,x):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(json.dumps(x,indent=2,ensure_ascii=False,allow_nan=False)+'\n')
def valid_camera(C):
 C=np.asarray(C)
 return bool(C.shape==(4,4) and np.isfinite(C).all() and np.allclose(C[3],[0,0,0,1],atol=1e-7) and np.allclose(C[:3,:3].T@C[:3,:3],np.eye(3),atol=1e-5) and abs(np.linalg.det(C[:3,:3])-1)<1e-5)
def pick_A(sources,frames):
 if not frames:return None
 times={int(f['raw_frame']):float(f['time_sec']) for f in frames}
 middle=(min(times.values())+max(times.values()))/2
 eligible=[s for s in sources if s['usable'] and int(s['target']) in times]
 return min(eligible,key=lambda s:(abs(times[int(s['target'])]-middle),int(s['target']),s['source_id'])) if eligible else None

def parent_flags(a,bvideo,braw,bparents):
 overlap=None if bparents is None else sorted(a & bparents)
 return dict(B_in_A_parents=(bvideo,braw) in a,independent_B=(bvideo,braw) not in a,
             B_source_parent_overlap=overlap,parent_disjoint=None if overlap is None else not bool(overlap))
def parents(s):return {(s['case'],int(x)) for x in [s['target']]+s['support']}

class Audit:
 def __init__(self):self.files={};self.errors=[]
 def check(self,p,expected=None):
  p=Path(p);key=str(p)
  if key not in self.files:
   self.files[key]=dict(path=key,exists=p.is_file(),sha256=sha(p) if p.is_file() else None)
  r=self.files[key]
  ok=r['exists'] and (expected is None or r['sha256']==expected)
  if not ok:self.errors.append(dict(path=key,expected=expected,actual=r['sha256'],reason='MISSING' if not r['exists'] else 'HASH_MISMATCH'))
  return ok

def video_inventory(v,mvideo,audit):
 video=v['case'];run=HIST/video;pool=run/'ORIGINAL_VIEW_POOL.json';pairpath=run/'observations/FULL_pairs005.npz';ledger=run/'inputs/ledger005.json';primary=run/'predictions/local005_primary.json'
 hashes={};problems=[]
 def record(p,expected=None):
  ok=audit.check(p,expected)
  if ok:hashes[str(p)]=audit.files[str(p)]['sha256']
  return ok
 raw_ok=record(v['raw_path'],v['raw_sha256'])
 poolok=record(pool);pairok=record(pairpath)
 rows=read(pool) if poolok else []
 if [int(r['raw_frame']) for r in rows]!=sorted(int(r['raw_frame']) for r in rows):raise ValueError('FRAME_ORDER_DRIFT '+video)
 local={};common={};camera_path=None;common_path=None
 if primary.is_file() and ledger.is_file():
  record(primary);record(ledger);camera_path=run/'predictions'/('local005_camera_'+str(read(primary)['primary_version'])+'.npz')
  if record(camera_path,read(primary).get('camera_sha256')):
   pack=np.load(camera_path);lr=read(ledger)
   if len(pack['c2w'])!=len(lr):problems.append('LOCAL_CAMERA_LEDGER_LENGTH')
   else:
    for j,r in enumerate(lr):
     C=pack['c2w'][j];idok='ids' not in pack or str(pack['ids'][j])==r['id']
     if valid_camera(C) and idok:local[int(r['raw_frame'])]=C.tolist()
     else:problems.append('INVALID_LOCAL_CAMERA_'+str(r['raw_frame']))
 if mvideo and mvideo.get('common_cameras'):
  common_path=Path(mvideo['common_cameras'])
  if record(common_path,mvideo['common_cameras_sha256']) and ledger.is_file():
   pack=np.load(common_path);lr=read(ledger);T=np.asarray(mvideo['T_local_to_common'])
   if len(pack['c2w'])!=len(lr):problems.append('COMMON_CAMERA_LEDGER_LENGTH')
   else:
    for j,r in enumerate(lr):
     raw=int(r['raw_frame']);C=pack['c2w'][j]
     if raw in local and valid_camera(C) and np.allclose(T@np.asarray(local[raw]),C,atol=1e-7,rtol=0):common[raw]=C.tolist()
     else:problems.append('INVALID_COMMON_CAMERA_'+str(raw))
 validation={};gates={}
 vp=run/'metrics/local_validation.json';gp=run/'metrics/GATES.json'
 if vp.is_file():
  record(vp);vd=read(vp);version=next((x for x in vd['versions'] if x['version']==vd['primary']),None)
  if version:validation={int(x['raw']):x for x in version['per_frame']}
 if gp.is_file():
  record(gp);gates={int(x['raw_frame']):x for x in read(gp)}
 frames=[]
 for r in rows:
  rgbok=record(r['RGB_path'],r['RGB_SHA256']);maskok=record(r['Mask_path'],r['Mask_SHA256']);raw=int(r['raw_frame'])
  frames.append(dict(video=video,raw_frame=raw,id=r['id'],time_sec=r['time_sec'],RGB_path=r['RGB_path'],RGB_sha256=r['RGB_SHA256'],RGB_available=rgbok,Mask_path=r['Mask_path'],Mask_sha256=r['Mask_SHA256'],Mask_available=maskok,K=r['K'],source_manifest=str(pool),ring_validation_status=validation.get(raw,{}).get('status','MISSING_VALIDATION'),ring_Q0_pass=gates.get(raw,{}).get('old_pass'),ring_Q1_pass=gates.get(raw,{}).get('new_pass'),ring_historical_validation=validation.get(raw),ring_historical_gate=gates.get(raw),ring_local_c2w=local.get(raw),ring_common_c2w=common.get(raw),ring_local_available=raw in local,ring_common_available=raw in common,ring_local_camera_path=str(camera_path) if camera_path else None,ring_common_camera_path=str(common_path) if common_path else None))
 edges=[]
 if pairok:
  ij=np.load(pairpath)['ij']
  if len(ij) and (ij.min()<0 or ij.max()>=len(frames)):problems.append('CANDIDATE_INDEX_OUTSIDE_POOL')
  else:edges=[dict(i=int(i),j=int(j),source=str(pairpath),kind='within_video') for i,j in ij]
 for fn in ['config.json','FRONTEND_KERNELS.json']:
  if (run/fn).is_file():record(run/fn)
 ready=bool(frames) and pairok and all(f['RGB_available'] for f in frames) and not any('CANDIDATE' in x for x in problems)
 graph=dict(graph_id='video__'+video,group=v['group'],videos=[video],frames=frames,candidate_edges=edges,hashes=hashes,status='READY' if ready else 'INPUT_MISSING',reason=None if ready else 'Missing original localization pool, RGB or exact candidate graph')
 return dict(v,raw_verified=raw_ok,localization_frames=len(frames),ring_local_frames=len(local),ring_common_frames=len(common),M4_video=mvideo,issues=problems,graph_id=graph['graph_id'],localization_status=graph['status']),graph

def main():
 out=TASK/'provenance';out.mkdir(parents=True,exist_ok=True)
 if (out/'FROZEN_COMPLETE.json').exists():
  receipt=read(out/'FROZEN_COMPLETE.json')
  for p,h in receipt['artifacts'].items():assert sha(out/p)==h,'FROZEN_ARTIFACT_DRIFT '+p
  print('Existing immutable freeze verified',receipt['counts']);return
 audit=Audit();oldpath=OLD/'provenance/FROZEN_INPUTS.json';old=read(oldpath);audit.check(oldpath)
 manifestpath=Path(old['raw_manifest']);assert audit.check(manifestpath,old['raw_manifest_sha256']);manifest=read(manifestpath)
 indexpath=M4/'GROUP_INDEX.json';audit.check(indexpath);idx=read(indexpath)['groups'];assert set(manifest['groups'])=={g['group'] for g in idx}
 evidence={}
 for n in ['GROUP','VIDEO','SOURCE']:
  p=M4/f'evidence/{n}_STATUS.csv';audit.check(p);evidence[n]=list(csv.DictReader(p.open()))
 assert len(manifest['groups'])==39 and len(manifest['videos'])==79
 assert len({v['raw_sha256'] for v in manifest['videos']})==79,'DUPLICATE_RAW_IDENTITY'
 assert {v['case'] for v in manifest['videos']}=={v['case'] for v in evidence['VIDEO']}
 old_by_video={x['A']['video']:x for x in old['cases']};old_groups={v.rsplit('_',1)[0] for v in old_by_video}
 old_graphs={}
 for c in old['cases']:
  p=OLD/'provenance'/('POSE_INPUTS_'+c['case']+'.json');audit.check(p);old_graphs[c['case']]=read(p)
 groups=[];videos=[];sources=[];graphs=[];pairs=[]
 for entry in idx:
  group=entry['group'];gf=Path(entry['path']);assert audit.check(gf,entry['sha256']);g=read(gf)
  gvids=sorted([v for v in manifest['videos'] if v['group']==group],key=lambda v:v['case'])
  if group=='GP_Is_4.8mm_closed_R5_single_refY':gvids.sort(key=lambda v:(v['case'].endswith('_004'),v['case']))
  mg={v['case']:v for v in g['videos']};gg=[]
  for v in gvids:
   vr,vg=video_inventory(v,mg.get(v['case']),audit);videos.append(vr);graphs.append(vg);gg.append(vg)
  gs=[]
  for s in g['sources']:
   checks=[audit.check(s[k],s[h]) for k,h in [('raw_mesh','raw_mesh_sha256'),('native_depth','native_sha256'),('selection','selection_sha256')]]
   facecount=None
   if checks[2]:facecount=len(np.load(s['selection'])['trusted_original_face_id'])
   usable=bool(s['connected'] and s['clean_status']=='COMPLETE' and all(checks) and facecount)
   sr=dict(s,group=group,group_file=str(gf),parents=sorted(parents(s)),usable=usable,trusted_face_count=facecount,availability='TRUSTED_READY' if usable else 'MISSING_OR_UNTRUSTED')
   gs.append(sr);sources.append(sr)
  # Group graphs preserve original within-video edge order, followed by saved M4 cross edges.
  frames=[];edges=[];hashes={};mapping={}
  for vg in gg:
   off=len(frames)
   for f in vg['frames']:mapping[(f['video'],f['raw_frame'])]=len(frames);frames.append(f)
   edges.extend(dict(e,i=e['i']+off,j=e['j']+off) for e in vg['candidate_edges']);hashes.update(vg['hashes'])
  mf=gf.parent/'FRAMES.json';mp=gf.parent/'tracks/observations/pairs005.npz';cross_status='NOT_APPLICABLE'
  match_receipt=gf.parent/'MATCH_CACHE.json'
  if not mp.is_file() and match_receipt.is_file() and read(match_receipt).get('origin')=='VERIFIED_SIX_GROUP_TRACK_CACHE':
   # M4 explicitly copied these six track sets from its restored R1 archive.
   prior=M4/'runtime/regression/runs/R1_001/real'/group
   candidate=prior/'tracks/observations/pairs005.npz'
   if candidate.is_file():
    assert sha(prior/'FRAMES.json')==sha(mf),'REUSED_FRAME_IDENTITY_DRIFT'
    assert sha(prior/'tracks/observations/tracks005.npz')==sha(gf.parent/'tracks/observations/tracks005.npz'),'REUSED_TRACK_IDENTITY_DRIFT'
    for pf in [match_receipt,prior/'FRAMES.json',prior/'TRACK_FROZEN.json',prior/'tracks/observations/tracks005.npz']:
     audit.check(pf);hashes[str(pf)]=sha(pf)
    mp=candidate
  if len(gvids)>1:
   cross_status='MISSING_ORIGINAL_CROSS_CANDIDATES'
   if mf.is_file() and mp.is_file():
    audit.check(mf);audit.check(mp);hashes[str(mf)]=sha(mf);hashes[str(mp)]=sha(mp);mframes=read(mf);seen={(e['i'],e['j']) for e in edges}
    cross_status='AVAILABLE'
    for i,j in np.load(mp)['ij']:
     a,b=mframes[int(i)],mframes[int(j)]
     if a['case']==b['case']:continue
     ka=(a['case'],int(a['raw_frame']));kb=(b['case'],int(b['raw_frame']))
     if ka not in mapping or kb not in mapping:cross_status='CROSS_FRAME_MISSING';continue
     ij=(mapping[ka],mapping[kb])
     if ij not in seen:edges.append(dict(i=ij[0],j=ij[1],source=str(mp),kind='cross_video'));seen.add(ij)
   groupgraph=dict(graph_id='group__'+group,group=group,videos=[v['case'] for v in gvids],frames=frames,candidate_edges=edges,hashes=hashes,status='READY' if all(vg['status']=='READY' for vg in gg) and cross_status=='AVAILABLE' else 'INPUT_MISSING',reason=None if cross_status=='AVAILABLE' else cross_status,cross_candidate_status=cross_status)
   graphs.append(groupgraph)
  selected=[]
  for vg in gg:
   video=vg['videos'][0];historical=old_by_video.get(video)
   if historical:
    original=historical['A'];sid=original['source_id'];s=next((s for s in gs if s['source_id']==sid),None)
    if s is None:raise ValueError('HISTORICAL_A_MISSING '+sid)
    s=dict(s,old_case=historical['case'],old_frozen_A=original,old_folder=historical['folder'],selection_policy='UNCHANGED_001_A')
    assert s['target']==original['target_raw']
   else:
    chosen=pick_A([s for s in gs if s['case']==video],vg['frames'])
    s=dict(chosen,old_case=None,selection_policy='nearest_selected_time_midpoint_then_raw_then_source_id') if chosen else None
   if s is None:continue
   selected.append(s);A=int(s['target']);aparents=parents(s);oldcase=s.get('old_case')
   for target in frames:
    bv=target['video'];B=target['raw_frame']
    if bv==video and B==A:continue
    graph=vg if bv==video else groupgraph
    if historical:
     original_videos=list(dict.fromkeys(f['video'] for f in old_graphs[historical['case']]['frames']))
     if bv in original_videos and len(original_videos)>1:graph=groupgraph
    gm={(f['video'],f['raw_frame']):i for i,f in enumerate(graph['frames'])}
    if (video,A) not in gm:raise ValueError('A_NOT_ORIGINAL_LOCALIZATION_FRAME')
    bs=sorted([q for q in gs if q['case']==bv and q['target']==B],key=lambda q:q['source_id']);bp=parents(bs[0]) if bs else None
    histpair=bool(historical and bv==historical['B']['video'] and B==historical['B']['target_raw'])
    pairid=historical['case'] if histpair else video+'__A'+str(A)+'__to__'+bv+'__B'+str(B)
    af=graph['frames'][gm[(video,A)]];bf=target
    ring_available=bool(af['ring_local_available'] and bf['ring_local_available']) if bv==video else bool(af['ring_common_available'] and bf['ring_common_available'])
    pairs.append(dict(pair_id=pairid,group=group,physical_design=group.split('_closed_')[0],old_group=group in old_groups,new_group=group not in old_groups,historical_pair=histpair,old_case=oldcase,source_id=s['source_id'],A_source_id=s['source_id'],A_video=video,B_video=bv,A_raw=A,B_raw=B,A_index=gm[(video,A)],B_index=gm[(bv,B)],graph_id=graph['graph_id'],cross_video=bv!=video,ring_available=ring_available,ring_historical_geometry_pass=bool(ring_available and af['ring_Q1_pass'] and bf['ring_Q1_pass']),ring_A_Q1_pass=af['ring_Q1_pass'],ring_B_Q1_pass=bf['ring_Q1_pass'],ring_availability_label='HISTORICAL_AVAILABLE' if ring_available else 'MISSING_OR_INVALID_POSE',A_parents=sorted(aparents),B_source_id=bs[0]['source_id'] if bs else None,B_parents=sorted(bp) if bp is not None else None,**parent_flags(aparents,bv,B,bp)))
  groups.append(dict(group=group,physical_design=group.split('_closed_')[0],old_group=group in old_groups,new_group=group not in old_groups,prelisted_videos=[v['case'] for v in gvids],prelisted_multivideo=len(gvids)>1,M4_status=g['registration_status'],M4_group_file=str(gf),M4_group_sha256=entry['sha256'],historical_group_evidence=next(x for x in evidence['GROUP'] if x['group']==group),localization_frames=len(frames),ring_local_frames=sum(f['ring_local_available'] for f in frames),ring_common_frames=sum(f['ring_common_available'] for f in frames),source_count=len(gs),usable_sources=sum(s['usable'] for s in gs),selected_A=selected,A_status='AVAILABLE' if selected else 'NO_QUALIFIED_A',cross_candidate_status=cross_status))
  print('FREEZE',group,'videos',len(gvids),'frames',len(frames),'sources',len(gs),'A',len(selected),flush=True)
 assert len([p for p in pairs if p['historical_pair']])==5
 artifacts={'GROUPS.json':groups,'VIDEOS.json':videos,'SOURCES.json':sources,'GRAPHS.json':graphs,'PAIRS.json':pairs,'FROZEN_INPUT_FILES.json':list(audit.files.values()),'FROZEN_INPUT_ERRORS.json':audit.errors,'FROZEN_HISTORICAL_EVIDENCE.json':evidence}
 for name,data in artifacts.items():save(out/name,data)
 counts=dict(groups=len(groups),videos=len(videos),sources=len(sources),usable_sources=sum(s['usable'] for s in sources),selected_A=sum(len(g['selected_A']) for g in groups),graphs=len(graphs),pairs=len(pairs),historical_pairs=5,new_group_pairs=sum(p['new_group'] for p in pairs),old_group_added_pairs=sum(p['old_group'] and not p['historical_pair'] for p in pairs),cross_video_pairs=sum(p['cross_video'] for p in pairs),independent_B_pairs=sum(p['independent_B'] for p in pairs))
 save(out/'FROZEN_COMPLETE.json',dict(task='TASK-AB-RING-SIFT-EXPAND-002',frozen_before_new_SIFT=True,epoch=time.time(),counts=counts,artifacts={n:sha(out/n) for n in artifacts},selection_policy='Original five A unchanged; otherwise trusted source nearest midpoint of selected localization times, ties raw frame/source ID; all same-group original B except A; no outcome selection',solver_results_read=False,graph_policy='Original001 A retains original001 graph for any B in that graph; otherwise same-video graph or full-group graph. Original frame/edge ordering and exact archived M4 candidates only.',ring_availability_policy='Finite rigid historical camera availability distinct from Q0 VALIDATED and saved Q1 admission; no new Ring solve or relabeling.',code_sha256=sha(__file__)))
 print(json.dumps(counts,indent=2))
if __name__=='__main__':main()
