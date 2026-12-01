from context016 import *
from collections import Counter

def inventory():
    idx=read(T/'handoff/asset_index/known_assets.json');assets=[]
    for r in idx['virtual_scene_receipts']:
        p=r['source'];assets.append(dict(kind='existing_virtual',path=p,expected=r['sha256'],actual=sha(p),status='MATCH' if sha(p)==r['sha256'] else 'MISMATCH'))
    for r in idx['author_meshes']:
        for pk,hk in [('author_blend','author_sha256'),('mesh_mm','mesh_sha256')]:
            p=r[pk];assets.append(dict(kind=pk,group=r['group'],path=p,expected=r[hk],actual=sha(p),status='MATCH' if sha(p)==r[hk] else 'MISMATCH'))
    assert all(a['status']=='MATCH' for a in assets)
    save(T/'evidence/AVAILABLE_ASSET_HASHES.json',assets)
    rows=[]
    for i in range(11):
        d=old(i);r=read(d/'RESULT.json');s=read(d/'SOURCE.json');f=read(d/'FIRST.json');p=read(d/'POSE.json')
        assert sha(d/'P2.npz')==r['P2_sha256']
        assert sha(Path(s['source_folder'])/'P1.npz')==s['P1_sha256']
        hist=c15.previous.T13/'runs'/r['group']/r['configuration'];h=read(hist/'RESULT.json')
        rows.append(dict(index=i,group=r['group'],configuration=r['configuration'],FIT_N=s['FIT_N'],HOLDOUT_N=s['HOLDOUT_N'],P1_sha256=s['P1_sha256'],P2_015_sha256=r['P2_sha256'],status015=r['status'],selected015=r['selected']['id'] if r['selected'] else None,status013=h['status'],historical013_mesh_in015_pool=any(c.get('candidate_sha256')==h['P2_sha256'] for c in f['candidates']),HERO_status=f['HERO']['status'],conflicting_candidate_N=sum(c.get('direction_overlap',{}).get('status')=='CONFLICTING_HERO_SOURCES' for c in f['candidates']),generated_candidate_N=sum(c['status']=='GENERATED' for c in f['candidates']),coordinate_chain=p['status'],coordinate_frame=s['coordinate_frame']))
    assert sum(r['FIT_N'] for r in rows)==120 and sum(r['HOLDOUT_N'] for r in rows)==30
    table(T/'evidence/HISTORICAL_REGRESSION_11.csv',rows)
    save(T/'evidence/REAL_INPUT_BOUNDARY.json',dict(strict=STRICT_BOUNDARY,original015_scientific_commit='c4ba833ab78cf84c0f2a3577be371f602d643147',real_predictor_input='FIT-only strict entry installed before first source load; metadata-only HOLDOUT identity',HOLDOUT_observations_loaded=False,GT_geometry_loaded=False,configuration_N=11,physical_groups_N=8))
    print('016_INVENTORY_PASS',len(assets),'assets',len(rows),'configurations',flush=True)
