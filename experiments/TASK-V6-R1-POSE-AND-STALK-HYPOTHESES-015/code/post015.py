"""Frozen prediction accounting, paired evaluation and concise scientific reporting."""
from context015 import *
import subprocess

def annotate():
    mutable();rows=[];frames=[];candrows=[];frame_detail=[];repairs=[]
    for i in range(11):
        out=folder(i);first=read(out/'FIRST.json');r=read(out/'RESULT.json');pose=read(out/'POSE.json');src=read(out/'SOURCE.json');sources=first['HERO']['sources']
        components=[{j} for j in range(len(sources))]
        for j,a in enumerate(sources):
            for k,b in enumerate(sources[:j]):
                if a['video']==b['video'] and set(a['parent_ids'])&set(b['parent_ids']):
                    aa=next(g for g in components if j in g);bb=next(g for g in components if k in g)
                    if aa is not bb:aa.update(bb);components.remove(bb)
        first['HERO']['disjoint_parent_groups_N']=len(components);first['HERO']['parent_groups']=[[sources[j]['source_id'] for j in sorted(g)] for g in components]
        result,_=source(i);fit=result[2];p1=result[4];view={f['case']+'/'+f['id']:f for f in fit['frames']}
        ledger_by={(x['video'],x.get('frame_id')):x for x in read(out/'FRAMES.json')['rows'] if x.get('selected014')}
        fit_ids={(f['case'],int(ledger_by[(f['case'],f['id'])]['raw_frame'])) for f in fit['frames']}
        for h in sources:
            parents={(h['video'],int(v)) for v in h['parent_ids']};h['shared_with_proposal_FIT_raw_N']=len(parents&fit_ids);h['independent_of_proposal_raw_frames']=not bool(parents&fit_ids)
        first['HERO']['disjoint_parent_groups_independent_of_FIT_N']=sum(all(sources[j]['independent_of_proposal_raw_frames'] for j in g) for g in components)
        from context005 import scene,cast,rays
        sc=scene(p1['V'],p1['F_solid']);expanded=[c for c in first['candidates'] if c['arm']=='EXPANDED'];hidden=0;lengths=[]
        for c in expanded:
            p=c['proposal'];v=view[p['support_view']];X=p1['V'][p1['F'][np.asarray(p['root']['patch'],int)]].mean(1);uv=project_world(X,v['K'],v['C']);z=((X-v['C'][:3,3])@v['C'][:3,:3])[:,2];firstz=cast(sc,rays(uv,v['K'],v['C']))[0];fraction=float(np.mean(firstz<z-.05));p['root_hidden_from_support']=fraction>=.75;p['root_patch_occluded_fraction']=fraction;p['root_visibility_geometry']='actual material patch face barycenters; >=75% occluded by P1, 0.05mm tolerance';p['root_depth_mm']=float(np.mean(z));p['support_first_body_depth_mm']=float(np.mean(firstz));hidden+=p['root_hidden_from_support']
            if c['status']=='GENERATED':
                cp=np.asarray(c['generator_control_mm']);actual=np.linalg.norm(cp[-1]-cp[0]);assert abs(actual-p['length_mm'])<1e-5
                lengths.append(c['exposure'].get('exposed_stalk_length_mm'))
            else:assert 'INWARD_SWEEP' not in c['error'] and 'SWEEP_PARAMETER_BOUNDS' not in c['error'],c['error']
        for c in first['candidates']:
            if c['status']=='GENERATED':c['contour_rank_status']='EVALUATED' if c['local']['after_px'] is not None else 'NOT_EVALUABLE_ZERO_WEIGHT_FOR_DEPTH_ONLY_RANKING'
        first['HERO']['contour_ranking_evaluable']=any(c['status']=='GENERATED' and c['local']['after_px'] is not None for c in first['candidates'])
        first['HERO']['meaningful_contour_order_changed']=first['HERO']['contour_ranking_evaluable'] and first['HERO']['order_changed']
        first['HERO']['depth_only_tie_break']=not first['HERO']['contour_ranking_evaluable'] and first['HERO']['order_changed']
        save(out/'FIRST.json',first)
        feasible=[c for c in r['shortlisted'] if c['status']=='ACCEPTED'];ambiguity=[]
        for j,a in enumerate(feasible):
            for b in feasible[:j]:
                va=a['local']['after_px'];vb=b['local']['after_px']
                if va is not None and vb is not None and abs(va-vb)<=.1:ambiguity.append(dict(candidate_a=a['id'],candidate_b=b['id'],native_boundary_difference_px=abs(va-vb),status='SIMILAR_2D_PHYSICALLY_FEASIBLE_ALTERNATIVES'))
        if r['selected']:
            a=r['selected'];before=a['local']['before_px'];after=a['local']['after_px']
            if before is not None and after is not None and before-after<=.1:ambiguity.append(dict(candidate_a='P1',candidate_b=a['id'],native_boundary_difference_px=before-after,status='NEAR_P1_SMALL_2D_EFFECT_NOT_ANATOMICAL_EVIDENCE'))
        r['ambiguity']=ambiguity;r['direction_verified_by_HERO']=False if first['HERO']['status']!='DIRECTION_DISCRIMINATING' else 'CANDIDATE_SPECIFIC_RECEIPTS_REQUIRED';r['anatomical_stalk_identity_verified']=False
        save(out/'RESULT.json',r)
        nativeby={c['id']:c for c in r['shortlisted']}
        for c in first['candidates']:
            p=c.get('proposal',{});local=c.get('local',{});rr=local.get('rows',[]);worst=max(rr,key=lambda x:x['new_background_px'],default={});n=nativeby.get(c['id'],{});exp=c.get('exposure') or {}
            candrows.append(dict(index=i,candidate=c['id'],arm=c['arm'],status=c['status'],root_mm=p.get('root',{}).get('root_mm'),axis=p.get('direction'),control_length_mm=p.get('length_mm'),exposed_length_mm=exp.get('exposed_stalk_length_mm'),exposure_status=exp.get('status'),root_hidden_from_support=p.get('root_hidden_from_support'),normal_dot=p.get('normal_dot'),coarse_boundary_px=local.get('after_px'),worst_background_frame=worst.get('id'),worst_new_background_px=worst.get('new_background_px'),native_status=n.get('status','NOT_SHORTLISTED'),exclusion_layer='GEOMETRY' if c['status']=='CANDIDATE_ERROR' else 'NATIVE' if n else 'FIXED_COARSE_BUDGET',decisive_reason=c.get('error') or n.get('decisive_reason') or 'NOT_SELECTED_WITHIN_FIXED_BUDGET',HERO_direction_status=c.get('direction_overlap',{}).get('status'),HERO_fixed_pixel_N=c.get('HERO',{}).get('fixed_pixel_N'),HERO_new_surface_first_N=c.get('HERO',{}).get('new_stalk_first_N'),HERO_body_first_N=c.get('HERO',{}).get('body_first_N'),candidate_path=c.get('candidate_path'),receipt_path=str(Path(c['candidate_path']).parent/'RECEIPT.json') if c.get('candidate_path') else ''))
        for fr in read(out/'FRAMES.json')['rows']:
            x=dict(fr,actual_contour015=fr.get('selected014',False));rawid=(fr['video'],int(fr['raw_frame']))
            x['actual_HERO015_reference']=any(rawid==(h['video'],int(h['raw_target'])) for h in sources)
            x['actual_HERO015_parent']=any(fr['video']==h['video'] and int(fr['raw_frame']) in h['parent_ids'] for h in sources);frame_detail.append(x)
        for video in sorted(set(f['case'] for f in fit['frames'])):
            ff=[f for f in fit['frames'] if f['case']==video];ledger=read(out/'FRAMES.json')['rows'];rr=[x for x in ledger if x['video']==video];used=[x for x in rr if x.get('selected014')]
            frames.append(dict(index=i,video=video,all_original_frame_N=len({x['original_frame_ID'] for x in rr}),DXY_original_all_N=sum(x['dxy'] for x in rr),DXY_algorithm_only_all_N=sum(x.get('R1_DXY_algorithm',False) and not x['dxy'] for x in rr),HERO_reference_all_N=sum(x['HERO_reference'] for x in rr),HERO_support_all_N=sum(x['HERO_support'] for x in rr),FIT_N=len(ff),HOLDOUT_N=sum(x['original_role']=='HOLDOUT' for x in rr),direction_N=len({x['bin014'] for x in used}),DXY_original_FIT_N=sum(x['dxy'] for x in used),DXY_algorithm_only_FIT_N=sum(x.get('R1_DXY_algorithm',False) and not x['dxy'] for x in used),HERO_reference_FIT_N=sum(x['HERO_reference'] for x in used),HERO_support_FIT_N=sum(x['HERO_support'] for x in used),used_for='All FIT: contour/visibility/proposal and native verification; HERO native pixels have separate source identities',overlap_identity='Original raw frame dedup; flags overlap, do not sum'))
        edges=pose['registration_edges'];reg=[dict(A_to_B=e['methods']['M4']['bidir']['A_to_B'],B_to_A=e['methods']['M4']['bidir']['B_to_A'],denominators=e['methods']['M4']['bidir']['denominators'],warnings=e['warnings']) for e in edges]
        lens=[x for x in lengths if x is not None];rows.append(dict(index=i,group=r['group'],configuration=r['configuration'],coordinate_chain=pose['status'],numeric_max_error=pose['numeric_max_error'],registration_evidence=pose['independent_registration'],registration_details=reg,upstream_conflict=pose['upstream_conflict'],FIT_N=src['FIT_N'],HOLDOUT_N=src['HOLDOUT_N'],new_hypotheses_N=len(expanded),hidden_root_proposals_N=hidden,new_valid_mesh_N=sum(c['status']=='GENERATED' for c in expanded),invalid_union_N=sum(c['status']=='CANDIDATE_ERROR' for c in expanded),exposed_min_mm=min(lens) if lens else None,exposed_max_mm=max(lens) if lens else None,native_N=len(r['shortlisted']),HERO=first['HERO']['status'],HERO_source_N=len(sources),HERO_disjoint_parent_groups_N=len(components),HERO_parent_groups_disjoint_from_proposal_FIT_N=first['HERO']['disjoint_parent_groups_independent_of_FIT_N'],HERO_meaningful_contour_order_changed=first['HERO']['meaningful_contour_order_changed'],HERO_depth_only_tie_break=first['HERO']['depth_only_tie_break'],HERO_order_changed=first['HERO']['order_changed'],HERO_top_changed=first['HERO']['top_changed'],status=r['status'],selected=r['selected']['id'] if r['selected'] else 'P1',reason=r['decisive_reason'],P2_sha256=r['P2_sha256']))
    table(T/'evidence/RESULTS.csv',rows);table(T/'evidence/FRAME_SUMMARY.csv',frames);table(T/'evidence/CANDIDATES.csv',candrows);table(T/'evidence/FRAME_DETAIL.csv',frame_detail)
    save(T/'evidence/ENGINEERING_AUDIT.json',dict(status='PASS',baseline_reconciliation='Ip10.3 initial coarse-best BODY rejected; formal014 BODY baseline replaces it under same shortlist budget. Old result is archived; final RESULT written only after local table completion.',initial_Ip103_gate='13 INWARD_SWEEP receipts retained in history/INITIALIZER_GATE; same18 targets regenerated after neutral initializer adapter; no parameter search expansion',archive_path_semantics='Historical receipts retain original logical paths; moved mesh bytes reside under history/INITIALIZER_GATE with frozen manifest hashes',length='Model012 6mm validation and initializer normal gate adapted explicitly; actual final generator controls verified against scale-bounded requested length',degenerate_boundary_repair='Two IIa4.5 candidate meshes replayed unchanged after explicit empty-boundary adapter; original exception receipts retained, regression test passed',HERO='Fixed native pixel denominator. Missing prediction receives worst finite competitor error +0.30mm at that pixel; no disappearance reward. Raw PCA cross-source slope conflicts are diagnostics only; original012 actual candidate-axis source conflict guard controls eligibility.',source_groups='Connected components of shared raw parent frames within video, not assumed independent anatomical evidence',metadata_reconciliation='After coarse run, root visibility uses actual patch face barycenters (not the potentially embedded loop centroid), and parent-group counts are uniformly added; geometry/ranking unchanged'))
    return rows

def freeze():
    import accept015,hero015,pose015
    mutable();annotate();files=[];expected=[]
    for i in range(11):
        out=folder(i);r=read(out/'RESULT.json');src=read(out/'SOURCE.json');a=dict(np.load(Path(src['source_folder'])/'P1.npz'));b=dict(np.load(out/'P2.npz'))
        assert sha(out/'P2.npz')==r['P2_sha256'];assert not r['GT_read'] and not r['HOLDOUT_used_for_selection']
        if r['selected'] is None:
            for k in ('V','F','F_solid','inferred_base_faces'):assert np.array_equal(a[k],b[k])
        else:assert r['selected']['checks']['FCL']['status']=='PASS' and not r['selected']['reasons']
        for p in out.rglob('*'):
            if p.is_file() and p.suffix in ('.json','.csv','.npz'):files.append(dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size))
        expected.append(dict(index=i,status=r['status'],P2_sha256=r['P2_sha256']))
    for p in [CODE_T/'PROTOCOL.json',T/'evidence/ENGINEERING_AUDIT.json']:files.append(dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size))
    imported=[]
    for m in list(sys.modules.values()):
        name=getattr(m,'__file__',None)
        if name:
            p=Path(name).resolve()
            if p.exists() and p.suffix=='.py' and 'ring_first' in str(p) and CODE_T not in p.parents:imported.append(dict(path=str(p),sha256=sha(p)))
    save(T/'PREDICTION_FREEZE.json',dict(status='FROZEN',created_epoch=time.time(),commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=W,text=True).strip(),files=files,expected=expected,code=[dict(path=str(p),sha256=sha(p)) for p in sorted((CODE_T/'code').glob('*.py'))],imported_code=imported,source014_freeze_sha256=sha(T14/'PREDICTION_FREEZE.json'),physical_groups_N=8,configurations_N=11,GT_accessed=False,HOLDOUT_used_for_prediction=False))
    print('015_FROZEN',sha(T/'PREDICTION_FREEZE.json'),len(files),flush=True)

def require_freeze():
    frozen=read(T/'PREDICTION_FREEZE.json')
    for r in frozen['files']+frozen['code']+frozen['imported_code']:assert sha(r['path'])==r['sha256'],r['path']
    return frozen

def evaluate():
    require_freeze();import post013 as post
    post.T=T;post.W=W;post.folder=folder;post.source=source;post.save=save;post.table=table;post.require_freeze=require_freeze
    post.evaluate()
    for name,key in [('COMMON_FRAME_COMPARISON.csv','id'),('GT_COMPARISON.csv','index')]:
        p=T14/'evidence'/name;blob=subprocess.check_output(['git','show',BASE+':'+str(p.relative_to(T14.parents[1]))],cwd=W);assert hashlib.sha256(blob).hexdigest()==sha(p)
        old={(r['index'],r[key]):r for r in csv.DictReader(p.open())};rows=list(csv.DictReader((T/'evidence'/name).open()))
        for r in rows:
            o=old[(r['index'],r[key])]
            for k,v in o.items():
                if k.startswith('P2_'):r['014_'+k]=v
        table(T/'evidence'/name,rows)
    boundary_audit()

def boundary_audit():
    from projection_gate import target_boundary
    from scipy.ndimage import binary_dilation
    from ring_first_3d.synthetic.raster import ray_map
    import cv2
    old={(r['index'],r['id']):r for r in csv.DictReader((T14/'evidence/NATIVE_BOUNDARY_STATUS.csv').open())};rows=list(csv.DictReader((T/'evidence/COMMON_FRAME_COMPARISON.csv').open()));audit=[];cache={}
    for r in rows:
        prev=old[(r['index'],r['id'])];status=prev['boundary_status'];count=None
        if status=='EVALUATED' and float(r['P2_boundary_px'])>=100:
            i=int(r['index'])
            if i not in cache:cache[i]=source(i)[0][1]
            d=cache[i];f=next(f for f in d['frames'] if f['case']+'/'+f['id']==r['id']);lab=cv2.imread(f['Mask'],0);known=~binary_dilation(lab==2,iterations=3);body=dict(np.load(folder(i)/'P2.npz'));cad=d['video_cads'][f['case']];cz=ray_map(cad['V'],cad['F'],f['K'],f['C'],lab.shape)['z'];rm=ray_map(body['V'],body['F_solid'],f['K'],f['C'],lab.shape);pred=rm['valid']&(rm['z']>0)&(rm['z']<cz-.05);boundary,_,_=target_boundary(pred.astype(int),100000);count=int(known[boundary[:,1].astype(int),boundary[:,0].astype(int)].sum())
            if not count:status='NOT_EVALUABLE_015_KNOWN_PREDICTED_BOUNDARY_MISSING'
        a=dict(index=r['index'],id=r['id'],role=r['role'],boundary_status=status,new_known_predicted_boundary_N=count)
        for key in ('P1_boundary_px','014_P2_boundary_px','P2_boundary_px'):a[key]=float(r[key]) if status=='EVALUATED' else float('nan')
        audit.append(a)
    table(T/'evidence/NATIVE_BOUNDARY_STATUS.csv',audit);summary=[]
    for role in ('FIT','HOLDOUT'):
        allr=[r for r in rows if r['role']==role];valid=[r for r in audit if r['role']==role and r['boundary_status']=='EVALUATED'];entry=dict(role=role,original_N=len(allr),common_boundary_N=len(valid),NOT_EVALUABLE_N=len(allr)-len(valid))
        for key in ('P1_boundary_px','014_P2_boundary_px','P2_boundary_px'):entry[key]=float(np.mean([r[key] for r in valid]))
        for key in ('P1_IoU','014_P2_IoU','P2_IoU'):entry[key]=float(np.mean([float(r[key]) for r in allr]))
        summary.append(entry)
    gt=list(csv.DictReader((T/'evidence/GT_COMPARISON.csv').open()));groups=sorted({r['group'] for r in gt});gr=[]
    for metric in ('symmetric_mean_mm','symmetric_p95_mm'):
        line=dict(metric=metric,physical_N=len(groups),config_N=len(gt))
        for prefix in ('P1_','014_P2_','P2_'):
            key=prefix+'independent_'+metric;line[prefix]=float(np.mean([np.mean([float(r.get(key) or 'nan') for r in gt if r['group']==g]) for g in groups]))
        gr.append(line)
    save(T/'evidence/EVALUATION_SUMMARY.json',dict(native=summary,GT_equal_physical=gr,legacy_640px_penalties_preserved_in_raw_table=True,GT_scope='Rigid shape-only; deployment pose unknown; volume NOT_EVALUABLE'))

def report():
    require_freeze();from visual015 import figures
    figures();rows=list(csv.DictReader((T/'evidence/RESULTS.csv').open()));summary=read(T/'evidence/EVALUATION_SUMMARY.json');ip=read(folder(2)/'POSE.json');figure=read(T/'evidence/FIGURE_RECEIPTS.json');lines=['# TASK-015 技术报告','', '完成 **8 实体 / 11 配置，120 FIT / 30 HOLDOUT**。STALK_SELECTED只表示条件于冻结相机、通过本轮可见性与物理门限的连续外伸网格，不表示解剖柄身份恢复，也不自动表示HERO方向确认。输入逐例与014 SOURCE核对，P1统一来自003/008。模型执行方式经用户确认：当前模型、单智能体。','', '## 相机链与真实观测','', '11配置从原始冻结R1相机/CAD独立重算，经002/003每视频变换恰好一次，与实际渲染入口的相机中心、完整旋转、光轴、原生/工作内参、P1投影、Ring中心/法向/尺寸一致。两个真实视角有限差分验证小位移方向，未动顶点、相机与Ring固定。逐项误差、原帧与哈希见各配置POSE.json。','', 'Ring弧段使用真实FIT原图中冻结的ring_heldout像素核验，独立于候选形状；这些图像参与过上游相机恢复，不能称全新独立相机测试。圆环不确定绕轴旋转。JOINT另复用冻结的非对称图像轨迹重投影记录，明确原分母和无效观测；其曾用于上游准入，不是015端到端测试。所有形状结论均条件于冻结相机。']
    for e in ip['registration_edges']:
        b=e['methods']['M4']['bidir'];lines.append(f"Ip10.3：冻结独立于形状的双侧DLT轨迹 {b['denominators']['two_sided_DLT_tracks']}/{b['denominators']['all_held_tracks']}；A→B/B→A有效投影 {b['A_to_B']['finite']}/{b['A_to_B']['N']}、{b['B_to_A']['finite']}/{b['B_to_A']['N']}，条件中位误差 {b['A_to_B']['conditional_median']:.3f}/{b['B_to_A']['conditional_median']:.3f} px。警告：{e['warnings']}。低条件中位数不掩盖无效观测和长尾。")
    lines+=['','![相机、Ring与主体核查](figures/015_相对几何核查.png)','','## 根、方向与长度搜索','', '全部合格FIT参与提出与反证；不声称这些FIT独立于提出。每帧两个空间不同的P缺口射线，以主体包围盒对角线定义深度范围；24个空间分散根加旧可见根，连通一环附着且排除基底。沿射线的点只作投影可行性诊断：每配置最多18个实际扫掠/并集候选（12个空间分散根及6个长度/深度替代）。这是有限粗搜索，未生成/未入围的组合不被宣称几何不可行。逐候选排除层、反证帧、根/轴/有效长度见evidence/CANDIDATES.csv。无前两区域、可见面、外法向或小角度准入；旧6mm绝对限被显式尺度限替代。长度为真实交界至末端测量，不能以控制线长冒充。','', 'Ip10.3 首次13个INWARD_SWEEP失败保留于history/INITIALIZER_GATE；发现历史初始化器隐式拦截后，使用其合法拓扑初始化，再由原model012写入完整目标控制点，同一18个目标重新生成。失败并集不补造、不删除；所有最终控制端点和请求长度核对。','', '可见新表面分别记录补回息肉、占背景、轮廓内首交可见、被主体/Ring遮住和未知。遮挡方向不再要求补回外轮廓；几何相容而正证据不足者记录方向未定，不能作为恢复解剖柄。全FIT/Q/物理/FCL门限保留。全帧共同窗口在排名前固定；Ip10.3另外完整保留014两个原生固定局部窗口及其余FIT。','', '## 11配置结果','', '|配置|坐标链|新网格/提议|遮挡根提议|HERO|主体/柄/P1|未采纳首因|','|---|---|---:|---:|---|---|---|']
    for r in rows:lines.append(f"|{r['group'].removeprefix('GP_').replace('_closed_','/').replace('_single_refY','')} {r['configuration']}|{r['coordinate_chain']}|{r['new_valid_mesh_N']}/{r['new_hypotheses_N']}|{r['hidden_root_proposals_N']}|{r['HERO']}|{r['status']}|{r['reason']}|")
    lines+=['','## HERO是否判别方向','', '同批粗网格分别保存轮廓排序与加入HERO后的排序，未先选二维赢家。007合格原生像素按所有候选影响区域并集固定，每来源至多32个空间分散像素。所有候选含P1使用同一观测；首交主体深度用于前后次序，不给被挡柄段领取主体证据。局部轮廓NaN仍保留；无可评价轮廓时排序轮廓项权重为零，仅比较可评价深度，不把零当边界误差。固定空间剖面误差与绝对深度各半；缺覆盖按该像素所有候选最大有限误差再加0.30mm惩罚，避免靠躲开观测获益。','', '来源局部PCA方向用于同像素共同剖面比较，不能直接把不同位置PCA斜率用于来源冲突。方向冲突/覆盖仍用012沿每候选实际根到端点的可见新表面原生检查；所有原始诊断保留。合格深度差每0.30mm相当于1原生像素排序代价，须达到0.05mm可辨差。FIRST_HIT_DISCRIMINATING表示首交表面/前后次序可辨，不等于中心轴被深度确认；冲突或不可评价时保持轮廓排序。','', f"可评价轮廓排序被HERO改变的配置：{sum(r['HERO_meaningful_contour_order_changed']=='True' for r in rows)}；轮廓不可评价而由深度解除枚举平局的配置：{sum(r['HERO_depth_only_tie_break']=='True' for r in rows)}。后者不是已定义轮廓排序的反转，也不是柄方向确认。每来源原帧、共享父帧、原生像素、观测/预测、实际轴向覆盖与排序见FIRST.json的HERO和候选direction_overlap。共享原始父帧的连通分组另列；来源数不是独立实体数。HERO未用于生成根/方向，但这些深度曾参与上游主体恢复，因此只称条件比较。",'','![旧短柄与扩大假设](figures/015_Ip103候选反证.png)','',figure[1]['caption'],'','## 冻结后共同评价','',f"预测冻结SHA256：`{sha(T/'PREDICTION_FREEZE.json')}`。全部11配置冻结后才读取HOLDOUT观测与GT。原150帧身份配对P1、014、015；空已知边界保留NOT_EVALUABLE/NaN，旧640px兼容惩罚仍在原表，不称实测轮廓误差。"]
    for r in summary['native']:lines.append(f"- {r['role']}：完整{r['original_N']}帧，共同边界可评价{r['common_boundary_N']}，不可评价{r['NOT_EVALUABLE_N']}；P1/014/015边界均值 {r['P1_boundary_px']:.4f}/{r['014_P2_boundary_px']:.4f}/{r['P2_boundary_px']:.4f} px；完整原帧IoU {r['P1_IoU']:.5f}/{r['014_P2_IoU']:.5f}/{r['P2_IoU']:.5f}。")
    for r in summary['GT_equal_physical']:lines.append(f"- GT {r['metric']}，8实体等权：P1/014/015 = {r['P1_']:.5f}/{r['014_P2_']:.5f}/{r['P2_']:.5f}。仅刚体对齐形状辅助，部署位姿未知，体积NOT_EVALUABLE。")
    lines+=['','## 复跑与交付','', '统一入口 `reproduce.sh`，阶段依次 `pose`、`first`、`finish`、`freeze`、`evaluate`、`report`、`verify`。`--index`仅用于单配置诊断；原生验收要求全队列粗跑完成。完整复跑可设置 `TASK015_OUTPUT_ROOT=/tmp/task015_replay`，不得覆盖冻结产物。','', '结果表：evidence/RESULTS.csv；帧来源统计：evidence/FRAME_SUMMARY.csv；逐配置SOURCE/FRAMES/POSE/PROPOSALS/FIRST/RESULT/P2及native/*/NATIVE.json。Ip10.3完整局部表：runs/GP_Ip_10.3mm_closed_R5_single_refY/JOINT/IP103_FIXED_WINDOWS.csv。所有帧、候选、来源均可追溯；仅两张解释图，无网页/动画/图册。精选交付清单另列，完整搜索诊断与冻结哈希本地保留。']
    (T/'TECHNICAL_REPORT.md').write_text('\n'.join(lines)+'\n')
