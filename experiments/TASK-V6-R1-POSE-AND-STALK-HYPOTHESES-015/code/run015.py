from context015 import *
import argparse
p=argparse.ArgumentParser();p.add_argument('stage');p.add_argument('--index',type=int);args=p.parse_args()
if args.stage=='inspect':
    item,data,fit,p0,p1,receipt,ev,anchors=prepare(2,write=False)
    print('ENV',list(ENV));print('DATA_KEYS',list(data));print('RECORD',json.dumps(data.get('record',{}))[:3500]);print('FRAME', {k:(list(v.shape) if hasattr(v,'shape') else str(v)[:120]) for k,v in fit['frames'][0].items()});print('SOURCE', {k:(list(v.shape) if hasattr(v,'shape') else str(v)[:250]) for k,v in fit['sources'][0].items()});print('P1',[(k,v.shape) for k,v in p1.items()]);print('ANCHOR',anchors['selected'][0]);print('VIEW',list(ev.gates[0].views[0]));print('CAD',list(fit['video_cads'].values())[0].keys())
elif args.stage=='pose':
    from pose015 import audit,reproduce_old
    for i in ([args.index] if args.index is not None else [2,0,1,3,4,5,6,7,8,9,10]):audit(i)
    if args.index in (None,2):reproduce_old()
elif args.stage=='first':
    from hypotheses015 import first
    for i in ([args.index] if args.index is not None else [2,0,1,3,4,5,6,7,8,9,10]):first(i)
elif args.stage=='finish':
    from accept015 import finish
    for i in ([args.index] if args.index is not None else [2,0,1,3,4,5,6,7,8,9,10]):finish(i)
elif args.stage=='repair':
    from repair015 import repair
    repair()
elif args.stage in ('freeze','evaluate','report'):
    import post015
    getattr(post015,args.stage)()
elif args.stage=='verify':
    from verify015 import verify
    verify()
else:raise ValueError(args.stage)
