"""Original-frame identity ledger; selection is separate from observation kind."""
from context013 import *
from consensus010 import direction_bins,unit
import cv2
DXY=Path('/home/liu/new-polyp-dxy/validation/frozen39')
T2=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-R1-BODY-INIT-002/experiments/TASK-V6-R1-DXY-HERO-BODY-INIT-002')
INPUT=T2/'evidence/DXY_INPUT_INDEX.json'


def prepare(index,data,p1):
    item=records()[index]['item'];out=folder(index)
    original={(f['case'],f['id']):f for f in data['frames']}
    dxy=list(csv.DictReader((DXY/'inputs.csv').open()))
    expected={r['source_id']:r for r in csv.DictReader((DXY/'expected_frames.csv').open())}
    inputs=[r for r in read(INPUT)['rows'] if r['case'] in item['videos']]
    input_by={(r['case'],int(r['source_frame']['raw_frame'])):r for r in inputs}
    frozen={(r['video'].removesuffix('.mp4'),int(r['frame_index'])):r for r in dxy if r['video'].removesuffix('.mp4') in item['videos']}
    refs={};supports={}
    for s in data['sources']:
        m=s['meta'];case=m['case'];sid=m['source_id'];refs.setdefault((case,int(m['raw_target'])),[]).append(sid)
        for n in m['support']:supports.setdefault((case,int(n)),[]).append(sid)
    frames={};rows=[];center=p1['V'][np.unique(p1['F'])].mean(0)
    for key,r in sorted(input_by.items()):
        case,raw=key;old=original.get((case,r['frame_id']));d=frozen.get(key)
        role=old['role'] if old is not None else 'SUPPLEMENT' if d else 'UNSELECTED'
        row=dict(index=index,group=item['group'],configuration=item['configuration'],video=case,raw_frame=raw,
                 original_frame_ID=case+':raw:'+str(raw),time_sec=r['source_frame']['time_sec'],frame_id=r['frame_id'],
                 role=role,original_role=old['role'] if old is not None else 'UNSELECTED',
                 dxy=bool(d),DXY_source_id=d['source_id'] if d else '',
                 DXY_frozen_record=str(DXY/'inputs.csv') if d else '',
                 DXY_expected_status=expected[d['source_id']]['reason'] if d else '',
                 R1_DXY_algorithm_record=str(T2/'runs/dxy'/case/r['frame_id']/'FRAME.json'),
                 R1_DXY_algorithm=True,HERO_reference=key in refs,HERO_support=key in supports,
                 HERO_sources=sorted(set(refs.get(key,[])+supports.get(key,[]))),
                 camera_path=r['camera']['path'],camera_sha256=r['camera']['sha256'],camera_index=r['index'],
                 coordinate_frame=item['coordinate_frame'],RGB=r['RGB'],Mask=r['Mask'],
                 RGB_sha256=r['RGB_sha256'],Mask_sha256=r['Mask_sha256'],
                 extraction_record=str(INPUT),source_record_raw_frame=raw,
                 selected=False,actual_2D_contribution=False,root_evidence_rows=0,
                 bin=-1,P_count=0,Q_count=0,eligible=False,exclusion_reason='CANDIDATE_POOL_ONLY')
        if d:
            row.update(DXY_image_sha256=d['image_sha256'],DXY_mask_sha256=d['mask_sha256'],
                       source_identity_basis='EXACT_VIDEO_RAW_FRAME_AND_R1_EXTRACTION_RECORD; encodings/resolution may differ')
        # HOLDOUT records are listed from metadata only; no image/curve reads here.
        if role=='HOLDOUT':row['exclusion_reason']='ORIGINAL_HOLDOUT';rows.append(row);continue
        if old is None and not d:rows.append(row);continue
        for path,h in [(r['RGB'],r['RGB_sha256']),(r['Mask'],r['Mask_sha256']),(r['camera']['path'],r['camera']['sha256'])]:
            if sha(path)!=h:raise ValueError('FRAME_CAMERA_HASH_MISMATCH:'+path)
        curves_path=T2/'runs/dxy'/case/r['frame_id']/'CURVES.npz'
        completion=read(curves_path.parent/'COMPLETE.json')
        for f in completion['files']:
            if sha(f['path'])!=f['sha256']:raise ValueError('DXY_CURVE_HASH_MISMATCH')
        curves=dict(np.load(curves_path));P=curves.get('P',np.empty((0,2)))
        if old is not None:fr=dict(old)
        else:
            cam=dict(np.load(r['camera']['path']));M=np.asarray(item['video_transforms'][case]);C=M@cam['c2w'][r['index']]
            fr=dict(case=case,id=r['frame_id'],index=r['index'],role='FIT',K=cam['K'],C=C,RGB=r['RGB'],Mask=r['Mask'],
                    boundary_P=P,boundary_Q=curves.get('Q',np.empty((0,2))),
                    Q_normals=curves.get('Q_normals',np.empty((0,2))),Q_lo=curves.get('Q_lo',np.empty(0)),Q_hi=curves.get('Q_hi',np.empty(0)),
                    DXY_record=read(curves_path.parent/'FRAME.json'))
        fr['P_full']=P;fr['curves_path']=str(curves_path);fr['source013']=row
        row.update(P_count=len(P),Q_count=len(curves.get('Q',[])),eligible=bool(len(P)>=8),exclusion_reason='' if len(P)>=8 else 'NO_MEASURED_VISIBLE_P')
        frames[case+'/'+fr['id']]=fr;rows.append(row)
    for key,d in sorted(frozen.items()):
        if key in input_by:continue
        rows.append(dict(index=index,group=item['group'],configuration=item['configuration'],video=key[0],raw_frame=key[1],
            original_frame_ID=key[0]+':raw:'+str(key[1]),time_sec=d['timestamp_sec'],frame_id='',role='FROZEN_CANDIDATE_ONLY',original_role='OUTSIDE_R1_POOL',
            dxy=True,DXY_source_id=d['source_id'],DXY_frozen_record=str(DXY/'inputs.csv'),DXY_image_sha256=d['image_sha256'],DXY_mask_sha256=d['mask_sha256'],
            R1_DXY_algorithm=False,HERO_reference=key in refs,HERO_support=key in supports,camera_path='',camera_sha256='',
            selected=False,actual_2D_contribution=False,root_evidence_rows=0,bin=-1,P_count=expected[d['source_id']]['P_count'],Q_count=expected[d['source_id']]['Q_count'],
            eligible=False,exclusion_reason='NO_EXACT_FRAME_IN_VERIFIED_R1_CAMERA_POOL; no camera interpolation; upstream rerun would change fixed camera inputs'))
    bins=direction_bins([dict(id=uid,video=f['case'],axis=unit(f['C'][:3,3]-center)) for uid,f in frames.items()],15.)
    for b in bins:
        for uid in b['views']:frames[uid]['source013']['bin']=b['bin']
    chosen=select_rows(rows);selected=[]
    for row in chosen:
        row.update(selected=True,exclusion_reason='')
        selected.append(frames[row['video']+'/'+row['frame_id']])
    for row in rows:
        if row['eligible'] and not row['selected']:row['exclusion_reason']='SAME_DIRECTION_REPRESENTATIVE_SELECTED'
    save(out/'FRAMES.json',dict(rows=rows,bins=bins,DXY_inputs_sha256=sha(DXY/'inputs.csv'),DXY_expected_sha256=sha(DXY/'expected_frames.csv'),R1_DXY_index_sha256=sha(INPUT)))
    table(out/'FRAMES.csv',rows)
    supplemented=[f for f in selected if f['source013']['role']=='SUPPLEMENT']
    allfit=[f for f in data['frames'] if f['role']=='FIT']+supplemented
    return dict(data,frames=selected,body=p1),dict(data,frames=allfit,body=p1),rows


def contribution(index,evidence,roots):
    out=folder(index);ledger=read(out/'FRAMES.json');counts={}
    # Every selected frame enters the contour score even if it does not generate a root.
    for uid,b in (evidence.base.items() if evidence is not None else []):
        pairs=b['pairs'];counts[uid]=int(np.sum((pairs['direction']==1)&(pairs['distance']>=2.)))
    for row in ledger['rows']:
        uid=row['video']+'/'+row.get('frame_id','')
        if row['selected']:
            row.update(actual_2D_contribution=uid in evidence.base,root_evidence_rows=counts.get(uid,0),
                       used_in_selected_root=any(uid in r['support_views'] for r in roots),
                       current_use='ROOT_LOCALIZATION_AND_CANDIDATE_2D_SCORE')
        else:row['current_use']='HOLDOUT_POSTFREEZE_ONLY' if row['role']=='HOLDOUT' else 'ORIGINAL_FIT_RESERVED_FOR_ACCEPTANCE' if row['original_role']=='FIT' else 'SOURCE_ACCOUNTING_ONLY'
    save(out/'FRAMES.json',ledger);table(out/'FRAMES.csv',ledger['rows'])
