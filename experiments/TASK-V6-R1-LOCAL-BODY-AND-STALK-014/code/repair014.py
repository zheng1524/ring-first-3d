"""Pre-freeze engineering repair only: exact triangle FCL, saved candidates unchanged."""
from context014 import *
from fcl014 import checked_fcl
import shutil

def repair():
    mutable();receipt=[]
    if (T/'evidence/FCL_TRIANGLE_REPAIR.json').exists() and all(read(folder(i)/'RESULT.json').get('FCL_triangle_audited') for i in range(11)):return
    for i in range(11):
        out=folder(i);r=read(out/'RESULT.json');first=read(out/'FIRST.json')
        if r.get('FCL_triangle_audited'):continue
        history=out/'history/FCL_PRE_BVH';history.mkdir(parents=True,exist_ok=True)
        shutil.copy2(out/'RESULT.json',history/'RESULT.json');shutil.copy2(out/'P2.npz',history/'P2.npz')
        s,_=source(i);fit=s[2];p1=s[4];need_replay=False;checks=[]
        for j,c in enumerate(r['shortlisted']):
            fcl_error=any('FCL_CONTACT_FACE_ID_INVALID' in x for x in c['reasons'])
            previous=c['checks'].get('FCL',{})
            if previous.get('status')=='NOT_RUN_EARLIER_GATE_FAILED' and not fcl_error:continue
            save(history/('NATIVE_%02d.json'%j),c)
            body=dict(np.load(c['candidate_path']));mapping=read(Path(c['candidate_path']).parent/'MAPPING.json')
            new=checked_fcl(fit,p1,body,mapping,c['arm'])
            c['checks']['FCL']=new
            why=[x for x in c['reasons'] if x!='HARD_FCL_CONTACT_CHANGE' and 'FCL_CONTACT_FACE_ID_INVALID' not in x]
            if new['status']!='PASS':why.append('HARD_FCL_CONTACT_CHANGE')
            elif fcl_error and 'FIT_NATIVE' not in c['checks']:need_replay=True
            c['reasons']=why;c['status']='ACCEPTED' if not why else 'REJECTED';c['decisive_reason']=why[0] if why else ''
            checks.append(dict(region=c['region'],arm=c['arm'],prior_status=previous.get('status'),prior_invalid_face=fcl_error,triangle_status=new['status']))
            save(Path(c['candidate_path']).parent/'NATIVE.json',c)
        if need_replay:
            # Missing full-native receipts after an old exception must be regenerated, never inferred.
            (out/'RESULT.json').rename(history/'RESULT_BEFORE_FULL_GATE_REPLAY.json')
            from acceptance014 import finish
            finish(i);r=read(out/'RESULT.json')
        else:
            eligible=[c for c in r['shortlisted'] if c['status']=='ACCEPTED'];selected=None
            if eligible:
                gain=max(local_gain(c['local']) for c in eligible)
                near=[c for c in eligible if local_gain(c['local'])>=gain-.1]
                selected=min(near,key=lambda c:(c['arm']!='BODY',-(local_gain(c['local']))))
            r['selected']=selected;r['status']='BODY_SELECTED' if selected and selected['arm']=='BODY' else 'STALK_SELECTED' if selected else 'CANDIDATES_REJECTED' if r['shortlisted'] else 'NO_EVIDENCE'
            r['decisive_reason']='' if selected else r['shortlisted'][0]['decisive_reason'] if r['shortlisted'] else 'NO_CONNECTED_ERROR_REGION'
            body=p1 if selected is None else dict(np.load(selected['candidate_path']));np.savez_compressed(out/'P2.npz',**body);r['P2_sha256']=sha(out/'P2.npz')
        r['FCL_triangle_audited']=True;r['FCL_engineering_history']=str(history);save(out/'RESULT.json',r)
        receipt.append(dict(index=i,checks=checks,full_gate_receipt_replayed=need_replay,final_status=r['status'],candidate_geometry_changed=False))
        print('014_FCL_TRIANGLE_AUDIT',i,r['status'],checks,flush=True)
    save(T/'evidence/FCL_TRIANGLE_REPAIR.json',dict(status='PASS',reason='trimesh auto-Convex loses triangle IDs for convex P1; fixed original-mesh BVH for both geometries',thresholds_changed=False,optimization_rerun=False,rows=receipt))
