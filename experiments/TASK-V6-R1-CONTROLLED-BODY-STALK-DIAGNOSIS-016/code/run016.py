from context016 import *
import argparse

def inspect():
    x=real(6);item,data,fit,p0,p1,receipt,ev,anchors=x
    print('DATA_KEYS',list(data),'FIT_KEYS',list(fit),'BIAS',fit.get('bias'))
    print('FRAME', {k:(list(v) if isinstance(v,dict) else np.asarray(v).shape if isinstance(v,np.ndarray) else v) for k,v in fit['frames'][0].items() if k not in ('source014','DXY_record')})
    print('SOURCE_KEYS',list(fit['sources'][0]));print('SOURCE_META',fit['sources'][0]['meta']);print('ANCHORS_KEYS',list(anchors));print('ANCHOR',anchors['selected'][0]);print('STRICT',STRICT_BOUNDARY)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage');p.add_argument('--index',type=int);p.add_argument('--case');a=p.parse_args()
    if a.stage=='inspect':inspect()
    elif a.stage=='inventory':
        from inventory016 import inventory
        inventory()
    elif a.stage=='replay':
        from replay016 import replay
        replay(a.index)
    elif a.stage=='generate-controls':
        from generate016 import generate_controls
        generate_controls()
    elif a.stage=='control':
        from controlled016 import controlled
        controlled(a.case)
    elif a.stage=='policy':
        from policy016 import policy_cohort
        policy_cohort()
    elif a.stage=='audit-controls':
        from audit016 import audit_controls
        audit_controls()
    elif a.stage=='body-ablation':
        from body_ablation016 import body_ablation
        body_ablation(a.case)
    elif a.stage=='inject':
        from injection016 import injection
        injection(a.case)
    elif a.stage=='evaluate':
        from evaluate016 import evaluate
        evaluate()
    elif a.stage=='selection-replay':
        from final_selection016 import selection_replay
        selection_replay()
    elif a.stage=='figures':
        from figures016 import figures
        figures()
    elif a.stage=='collect':
        from collect016 import collect
        collect()
    elif a.stage=='freeze':
        from evaluate016 import freeze_predictions
        freeze_predictions()
    elif a.stage=='verify':
        from verify016 import verify
        verify()
    else:raise ValueError(a.stage)
