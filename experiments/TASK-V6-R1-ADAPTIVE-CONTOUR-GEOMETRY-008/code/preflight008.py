"""Pooled P0-only projection/calibration checks. No optimization or GT."""
from bootstrap008 import *
from objective008 import Domain
from objective005 import Domain as RawDomain
from anchors007 import select_anchors
from gates008 import DenseGuard
import time
rows=[]
for i,item in enumerate(items()):
 start=time.monotonic();d=load(item);a=select_anchors(RawDomain(d));dm=Domain(d,a,CFG['objective008']);V=d['body']['V'];low=dm.evaluate(V);native=dm.evaluate(V,native=True)
 okay,why=dm.accept(low,low,low);oknative,whyn=dm.accept(native,native,native)
 guard=DenseGuard(d,d['body']);check,_=guard.inspect(d['body']);rows.append(dict(index=i,group=item['group'],configuration=item['configuration'],P0=asset(item['body']['path']),FIT_N=low['summary']['FIT_N'],HOLDOUT_N=sum(f['role']=='HOLDOUT'for f in d['frames']),all_FIT_retained=low['summary']['FIT_N']==sum(f['role']=='FIT'for f in d['frames']),FIT_weight_sum=low['summary']['FIT_weight_sum'],low_objective=low['objective'],native_objective=native['objective'],native_minus_low=native['objective']-low['objective'],identity_reasons=why+whyn+check['reasons'],dense=check['summary'],reliable_FIT_N=sum(f['role']=='FIT'and f['IoU']>=CFG['objective008']['reliable_iou']for f in native['frames']),native_frames=native['frames'],seconds=time.monotonic()-start))
 save(T8/'evidence/POOLED_PREFLIGHT.json',dict(GT_read=False,thresholds_changed_from_results=False,rows=rows));print('PREFLIGHT008',i,item['group'],item['configuration'],rows[-1]['identity_reasons'],round(rows[-1]['seconds'],1),flush=True)
 assert not rows[-1]['identity_reasons']and rows[-1]['all_FIT_retained']
