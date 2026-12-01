"""Postfreeze receipt recovery only; never changes frozen prediction or selection."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'code'))
from context014 import *
from post014 import require_freeze
require_freeze();i=4;s,_=source(i);fit=s[2];p0=s[3];p1=s[4];r=read(folder(i)/'RESULT.json');p2=dict(np.load(folder(i)/'P2.npz'))
anchors=read(folder(i)/'ANCHORS014.json');cfg=ENV['run009'].b8.CFG['objective008'];base=ENV['Domain'](dict(fit,body=p1),anchors,cfg);candidate=ENV['Domain'](dict(fit,body=p2),anchors,cfg)
checks={};reasons=[]
for native in (False,True):
    initial=base.evaluate(p0['V'],native=native);before=base.evaluate(p1['V'],native=native);after=candidate.evaluate(p2['V'],native=native)
    _,why=candidate.accept(after,before,initial);reasons+=why;checks['native' if native else 'low']=dict(P0=initial,P1=before,P2=after,reasons=why)
import objective005
raw0=ENV['RawDomain'](dict(fit,body=p1)).evaluate(p1['V'],fit['bias'],hero=False);raw2=ENV['RawDomain'](dict(fit,body=p2)).evaluate(p2['V'],fit['bias'],hero=False);q=[]
for a,b in zip(raw0['frames'],raw2['frames']):
    if 'Q' not in a['PQ']:continue
    q.append(dict(id=a['case']+'/'+a['frame'],before=a['PQ']['Q'],after=b['PQ']['Q']))
    if b['PQ']['Q']['mean_px']>a['PQ']['Q']['mean_px']+objective005.CFG['FIT_PQ_increase_max_px']:reasons.append('Q_INTERVAL_WORSENED:'+a['frame'])
assert not r['selected']['checks']['physical']['reasons']
assert r['selected']['checks']['FCL']['status']=='PASS'
result=dict(status='PASS' if not reasons else 'FAIL',index=i,reasons=reasons,FIT=checks,Q_interval=q,
    prediction_freeze_sha256=sha(T/'PREDICTION_FREEZE.json'),P2_sha256=sha(folder(i)/'P2.npz'),
    explanation='Original full FIT/Q gates executed before the FCL exception, but the exception serializer omitted their detailed receipts. Cache reuse during FCL repair did not restore those fields. Re-evaluate identical frozen geometry to recover the receipts; no geometry or selection changes.',
    prediction_changed=False,selection_changed=False,HOLDOUT_read=False,GT_read=False)
save(T/'evidence/NATIVE_RECEIPT_RECOVERY.json',result)
assert not reasons,reasons
print('FROZEN_NATIVE_RECEIPT_RECOVERY_PASS',i)
