"""Freeze all scientific outputs before any held-out or GT evaluation."""
from context014 import *
import subprocess

def summary():
    rows=[];frames=[];natives=[]
    for i in range(11):
        out=folder(i);f=read(out/'FIRST.json');r=read(out/'RESULT.json');regions=read(out/'REGIONS.json')['regions'];h=f['HERO']
        selected=r['selected'];unique={c.get('candidate_path') for c in f['candidates'] if c['status']=='GENERATED' and c.get('candidate_path')}
        row=dict(index=i,group=r['group'],configuration=r['configuration'],physical_group=r['group'],FIT013=f['frames013'],FIT014=f['frames014'],directions013=f['directions013'],directions014=f['directions014'],
            roots013=f['roots013'],connected_patch_pool014=f['regions014'],supported_patch_pool014=f['supported_regions014'],selected_patch_N=len(regions),selected_supported_patch_N=sum(x['multiview_supported'] for x in regions),
            actual_geometry_N=len(unique),invalid_boolean_candidate_N=sum(c['status']=='CANDIDATE_ERROR' for c in f['candidates']),native_competitor_N=len(r['shortlisted']),status=r['status'],selected_arm=selected['arm'] if selected else 'P1',
            selected_region=selected['region'] if selected else '',decisive_reason=r['decisive_reason'],
            HERO_changed_regions=sum(x.get('changed',False) for x in h),HERO_no_coverage_regions=sum(x['status']=='NO_TRUSTED_LOCAL_GRADIENT' for x in h),
            HERO_conflict_regions=sum(x['status']=='CONFLICTING_HERO_SOURCES' for x in h),HERO_no_root_regions=sum(x['status'].endswith('NO_SUPPORTED_STALK_ROOT') for x in h),
            local_before_native_px=selected['local']['before_px'] if selected and finite_number(selected['local']['before_px']) else float('nan'),local_after_native_px=selected['local']['after_px'] if selected and finite_number(selected['local']['after_px']) else float('nan'),elapsed_seconds=r['elapsed_seconds'])
        rows.append(row);frames.extend(read(out/'FRAMES.json')['rows'])
        natives.extend(list(csv.DictReader((out/'NATIVE_WINDOWS.csv').open())))
    table(T/'evidence/RESULTS.csv',rows);table(T/'evidence/NATIVE_WINDOWS.csv',natives);table(T/'evidence/FRAME_DETAIL.csv',frames)
    fs=[]
    for i in range(11):
        ff=[r for r in frames if r['index']==i]
        for v in sorted({r['video'] for r in ff}):
            rr=[r for r in ff if r['video']==v];used=[r for r in rr if r.get('selected014')]
            fs.append(dict(index=i,video=v,original_FIT_N=sum(r['original_role']=='FIT' for r in rr),HOLDOUT_N=sum(r['original_role']=='HOLDOUT' for r in rr),
                actual_FIT014_N=len(used),DXY_original014_N=sum(r['dxy'] for r in used),DXY_algorithm014_N=sum(r.get('R1_DXY_algorithm',False) for r in used),
                HERO_reference014_N=sum(r['HERO_reference'] for r in used),HERO_support014_N=sum(r['HERO_support'] for r in used),directions014_N=len({r['bin014'] for r in used})))
    table(T/'evidence/FRAME_SUMMARY.csv',fs)
    return rows

def freeze():
    from verify014 import repair_ledger
    repair_ledger()
    from repair014 import repair
    repair()
    from audit014 import audit_depth_coverage
    audit_depth_coverage()
    mutable();summary();files=[dict(path=str(CODE_T/'PROTOCOL.json'),sha256=sha(CODE_T/'PROTOCOL.json'),bytes=(CODE_T/'PROTOCOL.json').stat().st_size)];results=[]
    for i in range(11):
        out=folder(i);r=read(out/'RESULT.json');src=read(out/'SOURCE.json');p1=dict(np.load(Path(src['source_folder'])/'P1.npz'));p2=dict(np.load(out/'P2.npz'))
        assert sha(out/'P2.npz')==r['P2_sha256'] and not r['GT_read'] and not r['HOLDOUT_used_for_selection']
        assert np.isfinite(p2['V']).all()
        if r['selected'] is None:
            for k in ('V','F','F_solid','inferred_base_faces'):assert np.array_equal(p1[k],p2[k])
        else:assert r['selected']['status']=='ACCEPTED' and r['selected']['checks']['FCL']['status']=='PASS'
        assert max([sum(x['region']==j for x in r['shortlisted']) for j in range(2)])<=3
        for f in sorted(out.rglob('*')):
            if f.is_file() and f.suffix in ('.npz','.json','.csv'):files.append(dict(path=str(f),sha256=sha(f),bytes=f.stat().st_size))
        results.append(dict(index=i,group=r['group'],configuration=r['configuration'],status=r['status'],P2_sha256=r['P2_sha256']))
    for name in ('HERO_COVERAGE_BEFORE_AFTER.json','LEDGER_REPAIR_AUDIT.json','FCL_TRIANGLE_REPAIR.json','CANDIDATE_ENGINEERING_REPAIR.json'):
        p=T/'evidence'/name
        if p.exists():files.append(dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size))
    imported=[]
    for m in list(sys.modules.values()):
        name=getattr(m,'__file__',None)
        if name:
            p=Path(name).resolve()
            if p.suffix=='.py' and 'ring_first' in str(p) and T not in p.parents and p.exists():imported.append(dict(path=str(p),sha256=sha(p)))
    save(T/'PREDICTION_FREEZE.json',dict(status='FROZEN',created_epoch=time.time(),commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=W,text=True).strip(),
        expected=results,files=files,code=[dict(path=str(p),sha256=sha(p)) for p in sorted((CODE_T/'code').glob('*.py'))],imported_code=imported,
        physical_groups_N=8,configurations_N=11,GT_accessed=False,HOLDOUT_used_for_prediction=False,source013_freeze_sha256=sha(T13/'PREDICTION_FREEZE.json')))
    print('014_FROZEN',sha(T/'PREDICTION_FREEZE.json'),len(files),flush=True)

def require_freeze():
    frozen=read(T/'PREDICTION_FREEZE.json')
    for r in frozen['files']+frozen['code']+frozen['imported_code']:assert sha(r['path'])==r['sha256'],r['path']
    return frozen

def evaluate():
    require_freeze()
    # Existing post013 evaluator already enforces identical original 150-frame pairing,
    # rigid shape-only GT, frozen P0 alignment and exact-P1 reuse. Redirect output only.
    import post013 as post
    post.T=T;post.W=W;post.folder=folder;post.source=source;post.save=save;post.table=table;post.require_freeze=require_freeze
    post.evaluate()
    for name,key in [('COMMON_FRAME_COMPARISON.csv','id'),('GT_COMPARISON.csv','index')]:
        path=T13/'evidence'/name
        committed=subprocess.check_output(['git','show','1537931678e1e58fc3207299b7a9a8012935a41e:'+str(path.relative_to(T13.parents[1]))],cwd=W)
        assert hashlib.sha256(committed).hexdigest()==sha(path)
        old={(r['index'],r[key]):r for r in csv.DictReader(path.open())}
        new=list(csv.DictReader((T/'evidence'/name).open()))
        for r in new:
            o=old[(r['index'],r[key])]
            for k,v in o.items():
                if k.startswith('P2_'):r['013_'+k]=v
        table(T/'evidence'/name,new)
    save(T/'evidence/PAIRED_013_RECEIPT.json',dict(source_commit='1537931678e1e58fc3207299b7a9a8012935a41e',prediction_freeze_sha256=sha(T/'PREDICTION_FREEZE.json'),comparison='verified committed 013 tables; same original frame identity'))

def evaluation_summary():
    native=list(csv.DictReader((T/'evidence/COMMON_FRAME_COMPARISON.csv').open()))
    rows=[]
    for role in ('FIT','HOLDOUT'):
        selected=[r for r in native if r['role']==role]
        row=dict(role=role,N=len(selected))
        for key in ('P1_IoU','013_P2_IoU','P2_IoU','P1_boundary_px','013_P2_boundary_px','P2_boundary_px'):
            values=np.array([float(r.get(key) or 'nan') for r in selected]);row[key]=float(np.mean(values));row[key+'_finite_N']=int(np.isfinite(values).sum())
        rows.append(row)
    gt=list(csv.DictReader((T/'evidence/GT_COMPARISON.csv').open()));groups=sorted({r['group'] for r in gt});gr=[]
    for key in gt[0]:
        if not key.startswith('P1_independent_'):continue
        suffix=key[len('P1_independent_'):]
        if not ('mean' in suffix or 'p95' in suffix):continue
        line=dict(metric=suffix,physical_groups_N=len(groups),configurations_N=len(gt))
        for prefix in ('P1_independent_','013_P2_independent_','P2_independent_'):
            values=[]
            for group in groups:
                vv=[float(r.get(prefix+suffix) or 'nan') for r in gt if r['group']==group];values.append(float(np.mean(vv)))
            line[prefix]=float(np.mean(values));line[prefix+'finite_groups_N']=sum(np.isfinite(values))
        gr.append(line)
    save(T/'evidence/EVALUATION_SUMMARY.json',dict(native_original_frame_means=rows,GT_equal_physical_group_means=gr,missing_values_not_dropped=True))
    return rows,gr

def report():
    require_freeze();rows=summary();native_summary,gt_summary=evaluation_summary()
    from visual014 import figures
    figs=figures()
    tablelines=['|配置|FIT 013→014|方向箱 013→014|013根→014入围共同区域|正式结果|HERO转向区域|','|---|---:|---:|---:|---|---:|']
    for r in rows:
        name=r['group'].removeprefix('GP_').replace('_closed_',' / ').replace('_single_refY','')+'/'+r['configuration']
        tablelines.append(f"|{name}|{r['FIT013']}→{r['FIT014']}|{r['directions013']}→{r['directions014']}|{r['roots013']}→{r['selected_supported_patch_N']}|{r['status']}|{r['HERO_changed_regions']}|")
    status={s:sum(r['status']==s for r in rows) for s in sorted({r['status'] for r in rows})};changed=[r for r in rows if r['status'] in ('BODY_SELECTED','STALK_SELECTED')]
    oldmissing=[r for r in rows if r['roots013']==0];recovered=[r for r in oldmissing if r['selected_supported_patch_N']>0]
    text='# TASK-014 技术报告\n\n'
    text+=f"本轮完成 **8 枚实体 / 11 配置**，全部 **120 FIT / 30 HOLDOUT** 身份不变。实际生成 {sum(r['actual_geometry_N'] for r in rows)} 个不同路径的候选网格，原生比较 {sum(r['native_competitor_N'] for r in rows)} 个入围候选（每区域最多3个）。正式结果：`{status}`；获选配置对应 {len({r['physical_group'] for r in changed})} 个实体。失败输出逐数组保留 P1。\n\n"
    text+=f"保留 {sum(r['invalid_boolean_candidate_N'] for r in rows)} 个真实并集失败候选（空/畸形并集），不计作有效网格，不补造替代结果。\n\n"
    text+='## 改选帧找回了什么\n\n'
    text+=f"013 的6个无根配置中，{len(recovered)}个在全部FIT和连通测地邻域汇集后获得不同视角的实测P缺口支持。计数是证据区域，不是已恢复解剖柄数，也不是下游接受数。旧013根为入围根，本表014同样列入围共同区域；完整池数量另见RESULTS.csv，区域可能边缘重叠。全部原FIT保留，同方向箱多帧用于确认持续缺口但均衡权重不增加。\n\n"
    text+='\n'.join(tablelines)+'\n\n'
    text+='Is4.8 的16个FIT合计仅4个实测P点，仍不足以确认共同柄根；Q的区间约束保留、X未知。本轮允许越界/可信深度提示生成主体候选，因此无柄根不等于无主体比较。DXY冻结原帧、R1上运行过DXY、HERO参考/支持分别记重叠身份，见帧统计，不另做来源图。\n\n'
    text+='## HERO实际改变哪个方向\n\n'
    text+=f"HERO实际转向 {sum(r['HERO_changed_regions'] for r in rows)} 个区域。严格复用007质量筛选与012候选可见新表面覆盖、Ring遮挡、局部不连续、同源支持折扣及冲突检查。无可信覆盖和来源冲突分列；两者均沿用轮廓几何，没有伪造深度方向。单侧斜率只提供有界软轴向修正。\n\n"
    hp=[]
    for i in range(11):
        f=read(folder(i)/'FIRST.json');a=read(folder(i)/'DIRECTION_AUDIT.json')
        for h in f['HERO']:
            if not h.get('changed'):continue
            pp=[x for x in a['HERO_matched_pairs'] if x['region']==h['region']]
            rr=[x for p in pp for x in p['FIT_rows'] if x['other_than_HERO_reference'] and x['local_visible'] and np.isfinite(x['delta_px'])]
            hp.append(dict(index=i,region=h['region'],angle_deg=h['angle_deg'],covered_native_N=h['overlap']['new_face_visible_anchor_N'],gradient_native_N=h['overlap']['local_gradient_anchor_N'],effective_sources=h['overlap']['effective_source_N'],
                actual_axis_angle_min_deg=min([x['actual_axis_angle_deg'] for x in pp] or [float('nan')]),actual_axis_angle_max_deg=max([x['actual_axis_angle_deg'] for x in pp] or [float('nan')]),matched_variant_N=len(pp),other_FIT_comparisons_N=len(rr),improved_N=sum(x['delta_px']<0 for x in rr),worsened_N=sum(x['delta_px']>0 for x in rr),mean_delta_192px=float(np.mean([x['delta_px'] for x in rr])) if rr else float('nan')))
    table(T/'evidence/HERO_DIRECTION_SUMMARY.csv',hp)
    for h in hp:text+=f"- 配置 {h['index']}，区域 {h['region']}：根部提议转向 {h['angle_deg']:.2f}°，实际变体轴向变化 {h['actual_axis_angle_min_deg']:.2f}–{h['actual_axis_angle_max_deg']:.2f}°，有效梯度原生像素 {h['gradient_native_N']}，来源 {h['effective_sources']}；匹配变体的其他可见FIT比较 {h['other_FIT_comparisons_N']} 次，其中改善 {h['improved_N']}、变差 {h['worsened_N']}。重复变体比较不是独立帧分母。\n"
    text+='\n修正前后可见原生覆盖与来源有效性逐变体记录在 `evidence/HERO_COVERAGE_BEFORE_AFTER.json`，包括并集失败的NOT_EVALUABLE；它是只读核查，未用于再调方向。逐变体真实控制点、中段/端点变化、来源深度路径与哈希、其余FIT逐帧核查见各配置 `DIRECTION_AUDIT.json`；原生入围结果见 `NATIVE_WINDOWS.csv`。其他FIT指不同于HERO参考原帧的真实观测，不据此宣称与HERO支持集统计独立。\n\n'
    text+='## 代表性反证\n\n'
    for fig in figs:
        text+=f"![{fig['caption']}]({fig['path']})\n\n{fig['caption']}\n\n"
    text+='## 裁决、冻结和限制\n\n'
    text+='共同起点逐例与013 SOURCE对账，继续采用003初始化与008 P1，013 P2只作历史配对。连通区域按网格边的测地距离汇集，不跨薄壁欧氏合并；跨视角支持须至少2真实FIT、最大根部视线夹角≥3°。方向线性解还记录奇异值比和拟合残差，不以共同区域存在替代三维方向确定。\n\n'
    text+='主体直接调用008的法向Chart，基底固定，局部平滑幅度±0.15/±0.30 mm。轮廓柄和HERO柄共享3个方向变体、宽度和1–3 mm提议长度，调用013嵌入扫掠及真实并集；不把控制线长度称暴露长度。每配置最多2区域，每区域每臂只入围1个，共同原生窗口在候选排名前按区域及允许运动包络固定。P1始终参照；全原生FIT/008目标、Q区间、Ring CAD、基底、网格及FCL决定是否可输出。相近可行误差（0.1原生像素）优先同拓扑主体。局部改善不抵消其他FIT的反证。\n\n'
    text+='本轮先完成一次全队列粗比较；随后在4个HERO区域进行一次坐标基工程修正，以原坐标基内的同一最小旋转替代会跳变的重建坐标基，最终每区域仍比较同样3个匹配变体。旧变体及首次收据完整保留在 history/PRE_CHART_CORRECTION，未参与修正后排名。该修正使用FIT，发生在全队列冻结及任何GT/HOLDOUT评价之前。没有无界搜索。对于局部轮廓不可评价的主体区域，保留NaN，用原007可信可见稀疏深度误差筛选主体候选，再按全部原生FIT和物理门限验收；没有把NaN当作0或改善。保留相近2D而3D不同的歧义、首个决定性拒因及未接受诊断候选。有限预算拒绝不能证明某形状永远不可表达。\n\n'
    text+=f"预测冻结 SHA256：`{sha(T/'PREDICTION_FREEZE.json')}`。冻结后复用既有评估入口，在原150帧配对P1、013 P2、014 P2；未变P1复用已核验同几何指标，其余实际计算。GT仅为毫米单位的形状辅助评价（独立刚体对齐及固定P0对齐），部署位姿未知；基底闭合语义不支持体积评价，保留NOT_EVALUABLE。详见COMMON_FRAME_COMPARISON.csv、GT_COMPARISON.csv。\n\n"
    text+='FCL原始失败收据保留在各配置 `history/FCL_PRE_BVH/`：当前trimesh自动把凸P1转换为Convex导致接触三角形ID=-1；任务适配层固定双方为原三角网格BVH，重用原比较阈值，重验保存候选后才冻结。见FCL_INVALID_FACE_DIAGNOSIS.json与FCL_TRIANGLE_REPAIR.json。\n\n003索引的原012路径运行时缺失，改引用003独立worktree中完全相同SHA256的冻结索引，未重跑或修改上游。环境复用task013_packages及原缓存，不新增训练/相机/全量数据。\n\n'
    text+='## 冻结后配对数值\n\n'
    for n in native_summary:
        text+=f"- {n['role']} 原帧 N={n['N']}：平均边界误差 P1 / 013 P2 / 014 P2 = {n['P1_boundary_px']:.4f} / {n['013_P2_boundary_px']:.4f} / {n['P2_boundary_px']:.4f} px；平均IoU = {n['P1_IoU']:.5f} / {n['013_P2_IoU']:.5f} / {n['P2_IoU']:.5f}。这是固定原帧均值，不替代方向均衡验收。\n"
    for g in gt_summary:
        text+=f"- GT {g['metric']}（8实体等权，各实体内配置平均）：P1 / 013 P2 / 014 P2 = {g['P1_independent_']:.5f} / {g['013_P2_independent_']:.5f} / {g['P2_independent_']:.5f}。仅刚体对齐后的形状辅助指标。\n"
    text+='\n'
    text+='## 复跑和收据\n\n```bash\nbash reproduce.sh first\nbash reproduce.sh finish\nbash reproduce.sh freeze\nbash reproduce.sh evaluate\nbash reproduce.sh report\n```\n\n已完成first/finish支持续跑；冻结后拒绝改预测。完整重算可设置 `TASK014_OUTPUT_ROOT=/tmp/task014_replay` 并按上述顺序执行全部阶段，使用同一代码和只读缓存，不能删除冻结证据。代码入口 `code/run014.py`；全队列表 `evidence/RESULTS.csv`；来源统计 `evidence/FRAME_SUMMARY.csv`。逐配置 `runs/<group>/<configuration>/` 保留 SOURCE、FRAMES、FRAME_PROJECTIONS、CORRESPONDENCES、REGIONS、FIRST、DIRECTION_AUDIT、NATIVE_WINDOWS、RESULT、P2；候选子目录保留真实网格、并集、映射、评分和NATIVE验收。\n'
    (T/'TECHNICAL_REPORT.md').write_text(text)
    print('014_REPORT',status,flush=True)
