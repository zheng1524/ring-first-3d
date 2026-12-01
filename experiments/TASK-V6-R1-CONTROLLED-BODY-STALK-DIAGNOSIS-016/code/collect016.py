"""Compact auditable delivery; dense inputs/receipts stay local with hashes."""
from context016 import *
import shutil

def compact(c):
    if not c:return None
    checks=c.get('checks',{})
    gate=checks.get('contour_tie_depth_gate');gate=None if not gate else dict(gate,depth={k:v for k,v in gate['depth'].items() if k!='rows'})
    return dict(id=c['id'],arm=c['arm'],status=c.get('status'),reasons=c.get('reasons',[]),candidate_path=c['candidate_path'],candidate_sha256=c.get('candidate_sha256'),local=c.get('local'),exposure=c.get('exposure'),HERO={k:v for k,v in c.get('HERO',{}).items() if k not in ['rows','sources','points']},rank_hero=c.get('rank_hero'),checks=dict(physical=checks.get('physical'),FCL=checks.get('FCL'),positive_evidence=checks.get('positive_evidence'),visibility=checks.get('visibility'),contour_tie_depth_gate=gate))

def collect():
    manifest=[];stages=[];oracle=[];proposal=[]
    def copy(src,dest):
        dest=T/'delivery'/dest;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dest);assert sha(src)==sha(dest);manifest.append(dict(original=str(src),delivered=str(dest.relative_to(T)),sha256=sha(src),bytes=dest.stat().st_size))
    def result(src,dest):
        r=read(src);out=dict(r,selected=compact(r['selected']),shortlisted=[compact(c) for c in r['shortlisted']]);save(T/'delivery'/dest,out);manifest.append(dict(original=str(src),original_sha256=sha(src),delivered=str(Path('delivery')/dest),sha256=sha(T/'delivery'/dest),treatment='compact receipt; all rejection reasons retained; dense source rows omitted, original stays local'))
        return r
    for root in sorted((T/'controls').iterdir()):
        if not (root/'BLIND_FREEZE.json').exists():continue
        name=root.name
        for rel in ['public/P1.npz','public/RING.npz','public/SCENE.json','public/TEMPLATE.json','private/TARGET.npz','private/DESIGN.json','adapted/INPUT_MAPPING.json','blind/015/P2.npz','blind/STAGE_TRACE.json','BLIND_FREEZE.json','OBSERVATION_FREEZE.json']:
            copy(root/rel,Path('controls')/name/rel)
        r=result(root/'blind/015/RESULT.json',Path('controls')/name/'BLIND_RESULT.json');first=read(root/'blind/015/FIRST.json')
        target=dict(np.load(root/'private/TARGET.npz'));equal=[]
        for c in first['candidates']:
            if c['status']!='GENERATED':continue
            mesh=dict(np.load(c['candidate_path']))
            if np.array_equal(mesh['V'],target['V']) and np.array_equal(mesh['F'],target['F']):equal.append(c['id'])
        stages.append(dict(case=name,known_target_in_blind_pool=equal,coarse_generated_N=sum(c['status']=='GENERATED' for c in first['candidates']),shortlisted_N=len(r['shortlisted']),accepted_N=sum(c['status']=='ACCEPTED' for c in r['shortlisted']),selected=r['selected']['id'] if r['selected'] else 'P1',HERO_status=first['HERO']['status'],parent_groups_N=first['HERO']['disjoint_parent_groups_N'],note='conditional initial mesh; ideal axial depth; not independent cases per frame'))
        for mode in ['OFF','ON']:
            src=root/'oracle'/mode/'RESULT.json'
            if src.exists():
                rr=result(src,Path('controls')/name/('ORACLE_'+mode+'.json'));copy(src.parent/'P2.npz',Path('controls')/name/('ORACLE_'+mode+'_P2.npz'))
                for c in rr['shortlisted']:
                    gate=c['checks'].get('contour_tie_depth_gate',{});depth=gate.get('depth',{})
                    oracle.append(dict(case=name,mode=mode,candidate=c['id'],status=c['status'],reasons=c['reasons'],selected=bool(rr['selected'] and rr['selected']['id']==c['id']),before_px=c['local']['before_px'],after_px=c['local']['after_px'],depth_before_mm=depth.get('before_mm'),depth_after_mm=depth.get('after_mm'),depth_tie_allowed=gate.get('allowed'),GT_injected_pool=True))
        if r['selected']:
            c=next(c for c in first['candidates'] if c['id']==r['selected']['id']);proposal.append(dict(case=name,id=c['id'],proposal=c.get('proposal'),section_semiaxes_mm=c.get('section_semiaxes_mm'),control_mm=c.get('generator_control_mm'),exposure=c.get('exposure'),mapping_path=c.get('mapping_path')))
        if name.startswith('STALK_'):
            design=read(root/'private/DESIGN.json');hist=Path(design['historical_candidate_dir']);h=read(hist.parent/'RESULT.json')['best'];embedding=read(hist/'EMBEDDING.json')
            proposal.append(dict(case=name,id='KNOWN_CONDITIONAL_TARGET',GT_diagnostic=True,section_semiaxes_mm=h['section_semiaxes_mm'],exposure=h['exposure'],control_mm=np.asarray(embedding['generator']['control_mm'])@np.asarray(design['placement']['R']).T,source_path=str(hist.parent/'RESULT.json'),source_sha256=sha(hist.parent/'RESULT.json')))
    for i in [5,6]:
        root=T/'real/replay'/str(i);r=result(root/'native_diagnosis/RESULT.json',Path('real')/str(i)/'NATIVE_RESULT.json')
        for rel in ['BASELINE_COMPARISON.json','POOL_COMPARISON.json','REPLAY_SUMMARY.json']:
            src=root/rel
            if not src.exists():continue
            if rel=='REPLAY_SUMMARY.json':copy(src,Path('real')/str(i)/rel)
            else:
                rr=read(src);rr['HERO']={k:v for k,v in rr['HERO'].items() if k!='sources'}
                if 'P1' in rr['HERO']:rr['HERO']['P1']={k:v for k,v in rr['HERO']['P1'].items() if k not in ['sources','relative_gradient_guard']}
                rr['candidates']=[dict(id=c['id'],arm=c['arm'],status=c['status'],candidate_path=c.get('candidate_path'),candidate_sha256=c.get('candidate_sha256'),rank_contour=c.get('rank_contour'),rank_hero=c.get('rank_hero'),local={k:v for k,v in c.get('local',{}).items() if k!='rows'},HERO={k:v for k,v in c.get('HERO',{}).items() if k not in ['sources','relative_gradient_guard']},direction_overlap_status=c.get('direction_overlap',{}).get('status')) for c in rr['candidates']]
                dest=Path('delivery/real')/str(i)/rel;save(T/dest,rr);manifest.append(dict(original=str(src),original_sha256=sha(src),delivered=str(dest),sha256=sha(T/dest),treatment='fixed scores and ranks; dense native pixels and source rows retained in local original'))
        for c in r['shortlisted']:
            if c['status']=='ACCEPTED':copy(c['candidate_path'],Path('real')/str(i)/(c['id']+'.npz'))
        first=read(old(i)/'FIRST.json');chosen=next(c for c in first['candidates'] if c['id']==r['selected']['id']);proposal.append(dict(case='REAL_'+str(i),id=chosen['id'],proposal=chosen.get('proposal'),section_semiaxes_mm=chosen.get('section_semiaxes_mm'),control_mm=chosen.get('generator_control_mm'),exposure=chosen.get('exposure')))
    copy(T15/'evidence/FRAME_SUMMARY.csv',Path('real')/'FRAME_SUMMARY_015_IDENTITY.csv')
    stats=list(csv.DictReader((T15/'evidence/FRAME_SUMMARY.csv').open()));sums={k:sum(int(r[k]) for r in stats) for k in ['all_original_frame_N','DXY_original_all_N','DXY_algorithm_only_all_N','FIT_N','HOLDOUT_N','DXY_original_FIT_N','DXY_algorithm_only_FIT_N','HERO_reference_FIT_N','HERO_support_FIT_N']}
    save(T/'evidence/FRAME_SOURCE_STATISTICS.json',dict(source_path=str(T15/'evidence/FRAME_SUMMARY.csv'),source_sha256=sha(T15/'evidence/FRAME_SUMMARY.csv'),rows_N=len(stats),sums=sums,physical_entity_N=8,configurations_N=11,distinct_video_N=len({r['video'] for r in stats}),meaning='identity accounting inherited from frozen015; source flags overlap; all11 ranking replay uses frozen scores; new real full native replay only indices5,6; raw FIT sources never promote held frames'))
    table(T/'evidence/STAGE_SUMMARY.csv',stages);table(T/'evidence/ORACLE_GATE_SUMMARY.csv',oracle);save(T/'evidence/ACTUAL_GEOMETRY_PARAMETERS.json',proposal);save(T/'evidence/DELIVERY_MANIFEST.json',dict(files=manifest,large_local_directories=['controls','real'],all_failure_receipts_preserved_locally=True))
    print('016_COLLECTED',len(manifest),flush=True)

if __name__=='__main__':collect()
