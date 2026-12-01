"""Generator-only process: existing geometry/renderers, declared conditional controls."""
from context016 import *
import importlib.util,cv2,shutil
from ring_first_3d.sim.scene import synthesize
from objective008 import resize_K

VIRTUAL=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-VIRTUAL-REG-001/experiments/TASK-V6-VIRTUAL-POLYP-REGISTRATION-001')

def write_scene(name,p1,target,cad,views,template,condition,initialization,design):
    root=T/'controls'/name
    assert not (root/'OBSERVATION_FREEZE.json').exists(),'FROZEN_CONTROL'
    for d in ['public','private']:(root/d).mkdir(parents=True,exist_ok=True)
    np.savez_compressed(root/'public/P1.npz',**p1);np.savez_compressed(root/'public/RING.npz',**cad)
    np.savez_compressed(root/'private/TARGET.npz',**target);save(root/'private/DESIGN.json',design)
    save(root/'public/TEMPLATE.json',template)
    rows=[]
    for v in views:
        dest=root/'public'/v['case'];dest.mkdir(exist_ok=True);K,C=np.asarray(v['K']),np.asarray(v['C'])
        if v.get('existing_observation'):
            obs=dict(np.load(v['existing_observation']));reuse=True
        else:
            obs,_,_=synthesize(target['V'],target['F'],cad['V'],cad['F'],K,C);reuse=False
        rgb=dest/(v['id']+'.png');mask=dest/(v['id']+'_mask.png');dep=dest/(v['id']+'_depth.npz')
        cv2.imwrite(str(rgb),obs['RGB'][:,:,::-1]);cv2.imwrite(str(mask),obs['labels']);np.savez_compressed(dep,depth_mm=obs['depth_axial_mm'])
        rows.append(dict(v,RGB=str(rgb),Mask=str(mask),native_depth=str(dep),ring_radius_mm=5.6,observations_reused=reuse,RGB_sha256=sha(rgb),Mask_sha256=sha(mask),depth_sha256=sha(dep),foreground_N=int((obs['labels']==1).sum()),ring_N=int((obs['labels']==2).sum())))
    save(root/'public/SCENE.json',dict(name=name,condition=condition,initialization=initialization,frames=rows,shape_identity=design['shape_identity'],placement=design['placement'],GT_path_available_to_predictor=False,depth_kind='SYNTHETIC_IDEAL_AXIAL_MM_NOT_REAL_HERO'))
    files={str(p.relative_to(root)):sha(p) for p in sorted(root.rglob('*')) if p.is_file()}
    save(root/'OBSERVATION_FREEZE.json',dict(status='GENERATOR_FROZEN_BEFORE_PREDICTOR',files=files,generator=str(Path(__file__)),generator_sha256=sha(Path(__file__)),existing_render_function='ring_first_3d.sim.scene.synthesize',GT_access_role='generator only; predictor loads public FIT arrays',condition=condition))
    print('016_CONTROL_GENERATED',name,len(rows),flush=True)

def generate_controls():
    spec=importlib.util.spec_from_file_location('handoff_pilot',T/'handoff/pilot/pilot.py');pilot=importlib.util.module_from_spec(spec);spec.loader.exec_module(pilot)
    _,data,fit,_,p1,_,_,_=real(6)
    # Exact cameras/CAD from a declared virtual camera condition, not asserted real pose truth.
    cad=next(iter(fit['video_cads'].values()));cad={k:cad[k] for k in ['V','F']}
    views=[]
    for case in sorted({f['case'] for f in fit['frames']}):
        fs=[f for f in fit['frames'] if f['case']==case]
        for j,f in enumerate(fs):
            h,w=cv2.imread(f['Mask'],0).shape
            views.append(dict(id=f['id'],case=case,index=f['index'],raw_frame=int(f['id'].split('_')[-1]),original_id=case+'/'+f['id'],role='FIT' if j<len(fs)-2 else 'HOLDOUT',K=resize_K(f['K'],(h,w),(360,640)),C=f['C'],real_source_role='FIT',synthetic_split='last two per video reserved before generation'))
    initial=dict(np.load(old(6)/'P2.npz'));plus,minus,faces,center,N=pilot.body_control(initial)
    template={k:data[k] for k in ['record','base','item']}
    for sign,delta in [('PLUS',plus),('MINUS',minus)]:
        target=dict(initial,V=delta['V'])
        write_scene('BODY_IP88_'+sign,initial,target,cad,views,template,'known signed local body displacement','CONDITIONAL_KNOWN_INITIAL_015_P2; not new003→008 end-to-end',dict(shape_identity=dict(initial_path=str(old(6)/'P2.npz'),initial_sha256=sha(old(6)/'P2.npz'),deformation_entry=str(T/'handoff/pilot/pilot.py')),placement=dict(R=np.eye(3),t_mm=[0,0,0],physical_placement_ID='IP88_A'),center_vertex=center,moved_vertex_N=N,target_displacement=target['V']-initial['V'],target_face_mask=faces,amplitude_mm=.3 if sign=='PLUS' else -.3,region_rule='original handoff pilot: argmaxX vertex,2mm geodesic quadratic falloff; fixed before predictor'))
    hist=c15.previous.T13/'runs'/data['item']['group']/data['item']['configuration'];target0=dict(np.load(hist/'P2.npz'));mapping=read(hist/'candidate_01/MAPPING.json')
    for name,R in [('A',np.eye(3)),('B',np.diag([-1.,-1.,1.]))]:
        pp=dict(p1,V=p1['V']@R.T);target=dict(target0,V=target0['V']@R.T)
        temp=dict(template,base=dict(template['base']))
        if 'plane' in temp['base']:temp['base']['plane']=np.r_[R@np.asarray(temp['base']['plane'])[:3],np.asarray(temp['base']['plane'])[3]]
        write_scene('STALK_IP88_'+name,pp,target,cad,views,temp,'same archived connected shape, two physical placements','CONDITIONAL_ROTATED_008_P1; same transform as target; no target used for predictor fitting',dict(shape_identity=dict(target_path=str(hist/'P2.npz'),target_sha256=sha(hist/'P2.npz'),P1_source_sha256=sha(Path(read(old(6)/'SOURCE.json')['source_folder'])/'P1.npz'),anatomical_identity=False),placement=dict(R=R,t_mm=[0,0,0],physical_placement_ID='IP88_'+name,rotation_about='fixed common origin, Z axis; Ring and camera trajectory unchanged'),stalk_material_face_ids=mapping['new_sweep_material_face_ids'],mapping=mapping,historical_candidate_dir=str(hist/'candidate_01')))
    # Existing author's Ip12 virtual deployment: all observations reused exactly.
    oldinit=Path('/home/liu/ring_first_3d_workspace/assets/retained_sources/ring_first_3d_structured_body_002/experiments/TASK-E4-STRUCTURED-BODY-UPDATE-002/runs/PILOT_002/attempts/0005-G1_G01-cece802a/G01/DEFORM_SWEEP/INITIAL.npz')
    init=dict(np.load(oldinit));target=dict(np.load(VIRTUAL/'inputs/virtual_GT.npz'));ring=dict(np.load(VIRTUAL/'inputs/canonical_ring.npz'));vv=[];sources=read(VIRTUAL/'inputs/VIEW_SOURCES.json')
    for j,r in enumerate(sources['selected']+sources['HOLDOUT']):
        cid='raw_%06d'%j
        vv.append(dict(id=cid,case='VIRTUAL_IP12_'+r['video'],index=j,raw_frame=j,original_id=r['view_id'],role=r['role'],K=r['K'],C=r['Camera_to_Ring'],existing_observation=str(VIRTUAL/'runs/RUN_001/public/observations'/(r['view_id']+'.npz'))))
    temp=dict(record={},base=dict(apply=False,plane=[0,0,-1,0]),item=dict(group='VIRTUAL_IP12',configuration='JOINT'))
    write_scene('VIRTUAL_IP12',init,target,ring,vv,temp,'original existing author mesh and virtual deployment','NAMED_HISTORICAL_INITIAL_G01; conditional, not recomputed003→008',dict(shape_identity=dict(target_path=str(VIRTUAL/'inputs/virtual_GT.npz'),target_sha256=sha(VIRTUAL/'inputs/virtual_GT.npz'),initial_path=str(oldinit),initial_sha256=sha(oldinit)),placement=dict(physical_placement_ID='IP12_EXISTING',note='exact archived virtual_GT in canonical Ring coordinates; one placement, two videos'),anatomical_part_labels='UNAVAILABLE'))
