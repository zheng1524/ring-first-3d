"""Concise scientific tables and three representative morphology visuals only."""
from context013 import *
from post013 import require_freeze
import html


def fmt(x):
    return 'NaN' if x is None else f'{x:.3f}' if isinstance(x,float) else str(x)


def build():
    frozen=require_freeze();rows=[];all_results=[]
    for i in range(11):
        r=read(folder(i)/'RESULT.json');all_results.append(r);b=r.get('best') or {};a=r.get('acceptance') or {};loc=b.get('local') or {};nat=a.get('local_native') or {}
        before=loc.get('before_px');candidate=loc.get('after_px');accepted=r['status']=='ACCEPTED_CONNECTED_GROWTH'
        rows.append(dict(index=i,group=r['group'],configuration=r['configuration'],status=r['status'],
            original_P1_sha256=r['source_P1_sha256'],P2_sha256=r['P2_sha256'],root_N=r['root_N'],candidate_N=r['candidate_N'],
            local_before_192px=before,local_best_candidate_192px=candidate,local_final_P2_192px=candidate if accepted else before,
            local_before_native_px=nat.get('before_px'),local_best_candidate_native_px=nat.get('after_px'),
            local_final_P2_native_px=nat.get('after_px') if accepted else nat.get('before_px'),
            accepted_exposed_length_mm=r['accepted_exposed_length_mm'],accepted_semiaxes_mm=r['accepted_semiaxes_mm'],
            provisional_exposed_length_mm=b.get('exposure',{}).get('exposed_stalk_length_mm'),provisional_semiaxes_mm=b.get('section_semiaxes_mm'),
            rounds=r['rounds'],search_seconds=r['search_seconds'],acceptance_seconds=r['acceptance_seconds'],elapsed_seconds=r['elapsed_seconds'],
            stop_reason=r['stop_reason'],decisive_reasons=a.get('reasons',r['stop_reason']),
            candidate_acceptance_status=a.get('status','NO_CANDIDATE'),
            Q_interval_status='CHECKED' if a.get('Q_interval') else 'NOT_RUN_NO_CANDIDATE',
            FCL_status=a.get('FCL',{}).get('status','NOT_RUN_NO_CANDIDATE'),
            local_status='EVALUATED' if before is not None else 'NOT_EVALUABLE_NO_ATTACHMENT'))
    table(T/'evidence/RESULTS.csv',[{k:('NaN' if v is None else v) for k,v in r.items()} for r in rows])
    groups={r['group'] for r in rows};accepted=sum(r['status']=='ACCEPTED_CONNECTED_GROWTH' for r in rows)
    frame_summary=list(csv.DictReader((T/'evidence/FRAME_SUMMARY.csv').open()))
    F=sum(int(r['original_FIT_N']) for r in frame_summary);H=sum(int(r['original_HOLDOUT_N']) for r in frame_summary)
    unique=sum(int(r['actual_2D_unique_frames_N']) for r in frame_summary);dxy=sum(int(r['actual_2D_DXY_frames_N']) for r in frame_summary)
    added=sum(int(r['DXY_new_FIT_N']) for r in frame_summary)
    native_rows=list(csv.DictReader((T/'evidence/COMMON_FRAME_COMPARISON.csv').open()));gtrows=list(csv.DictReader((T/'evidence/GT_COMPARISON.csv').open()))
    def role_mean(i,role,key):
        rr=[float(r[key]) for r in native_rows if int(r['index'])==i and r['role']==role]
        return float(np.mean(rr)) if rr else None
    # Exactly three final representative case panels; no raw-frame gallery.
    pictures=[]
    from visual013 import preview
    from growth013 import evidence_for
    for i in (0,1,6):
        r=all_results[i];b=r.get('best')
        if not b:continue
        s,_=source(i);data=s[1];p1=s[4];fit=dict(data,frames=[f for f in data['frames'] if f['role']=='FIT'],body=p1)
        ev=evidence_for(fit,p1,native=True);root=read(folder(i)/'ROOTS.json')['roots'][b['root']]
        p2=dict(np.load(folder(i)/'P2.npz'));dest=T/'gallery'/f'FINAL_{i}.png'
        preview(i,p1,p2,root,Path(b['sweep_path']),ev,dest,final=True);pictures.append(dest)
        gt_panel(i,p1,p2,b)
        pictures.append(T/'gallery'/f'GT_{i}.png')
    md=['# TASK-V6-R1-HISTORICAL-STALK-GROWTH-013 技术报告','',
        f'完整覆盖 **8 枚物理息肉、11 个配置**；最终接受柄部生长 **{accepted}/11**。其余配置的正式 P2 与原 P1 几何精确一致。粗候选保留用于判断失败位置，不能作为恢复成功或精度改善。',
        '', '## 来源与执行', '',
        '独立分支从 `12a6448537c826124a2c92b8de2de55d56783230` 建立。11 个 P1 均通过 012 SOURCE.json、008 完成收据、P0/P1/ANCHORS SHA-256、003 初始化及坐标身份核验，无需补跑上游。VIDEO_LOCAL 分别运行，JOINT 沿用已核验变换；主体、相机、Ring CAD、HERO 与原 FIT/HOLDOUT 划分未改变。详细路径和哈希见 [SOURCES.csv](evidence/SOURCES.csv)。',
        '', '复用 011 的当前 P1 缺口/Jacobian 选根、012 的宽度和样条初始化，以及历史 embedded_sweep.prepare/EmbeddedSweep、union_mesh.union、lengths.measure。每例重新选根，没有历史第54种子或旧网格常数。所有候选都经过近端嵌入和精确布尔并集，保留材料/推断底盖与原顶点身份映射；首次穿出原 P1 后的弧长才计作外露。',
        '', '共同预算：最多3个空间分散且至少2视角支持的根，每根两个宽度因子0.7/1.0，首轮外伸比例0.5；之后只对最佳根按0.75、1.0再作最多两轮。长度初值是当前证据位移模长截取到1–4mm；不使用病例类型决策。停止条件是192px局部误差≤1px、少于2个改善方向箱、局部未改善、相对改善<1%或180秒搜索预算。原生验收耗时单列，不混入短轮搜索。',
        '', '局部指标为固定柄根/方向投影 ROI 内、已知像素上双向可见边界最近距离均值，单位px；按15°方向箱及视频等权。选根额外限制目标靠近实测P；Q沿用005单侧法向区间检查，X忽略，DXY拟合椭圆不作柄部真值。候选轮廓丢失不能从分母删除，记不可评价。192px指标用于短轮停止；原生指标及原008/011/012接受门用于最终验收。',
        '', '## 全队列结果', '',
        '| 序号 | 物理组 / 配置 | 根/候选 | 轮数 | 局部P1→候选（192px） | 正式P2局部 | 候选外露mm | 接受外露mm | 状态 |',
        '|---|---|---:|---:|---:|---:|---:|---:|---|']
    for r in rows:
        name=r['group'].removeprefix('GP_').replace('_closed_',' ').replace('_single_refY','')
        md.append(f"| {r['index']} | {name} / {r['configuration']} | {r['root_N']}/{r['candidate_N']} | {r['rounds']} | {fmt(r['local_before_192px'])}→{fmt(r['local_best_candidate_192px'])} | {fmt(r['local_final_P2_192px'])} | {fmt(r['provisional_exposed_length_mm'])} | {fmt(r['accepted_exposed_length_mm'])} | {r['status']} |")
    md+=['','[完整结果表](evidence/RESULTS.csv)记录原生局部误差、双半轴、每例实际轮数、搜索/验收耗时与决定性拒绝原因。NaN为不可评价或没有接受生长，不记成0mm。',
        '', '各配置决定性原因：','']
    for r in rows:md.append(f"- {r['index']} / {r['configuration']}: {r['decisive_reasons']}；停止={r['stop_reason']}，总耗时{r['elapsed_seconds']:.2f}s。")
    md+=['','## 帧来源统计', '',
        f'原划分合计 **FIT {F} / HOLDOUT {H}**。本轮实际进入二维选根的唯一帧 **{unique}**，其中DXY冻结原帧 **{dxy}**，合格新增FIT **{added}**；同一帧的P/Q观测条数单列，不增加帧分母。',
        '', '全组策略：每视频15°方向箱选一个有实测P的代表帧，优先DXY冻结原帧、再优先原FIT和较多P观测；各例数量差异来自现有相机方向覆盖、DXY原帧交集和P可用性。',
        '', 'DXY冻结清单与当前R1池有6个原帧交集，其中5个原FIT；Is4.8/004 raw252是未选的交集，但它与该组其他候选帧没有合格实测P，未作为新增FIT。其余DXY帧缺少当前可核验的同原帧相机；未用邻帧/插值相机替代，也未扩大为重新估计整段相机的实验。此限制可能影响柄根可观测性。',
        '', '“DXY冻结原帧”按视频+原帧号及R1提取记录关联，与“R1帧上运行过冻结DXY算法”分列，编码/分辨率不同不冒称图像SHA相同。HERO参考/支持角色可与二者重叠，计的是上游深度源角色；本轮新增HERO深度源及梯度实验均为0。仅用于验收的原FIT另列，其未参加根/候选优化。',
        '', '[逐帧明细](evidence/FRAME_DETAIL.csv) · [配置/视频汇总](evidence/FRAME_SUMMARY.csv)。仅交付统计，没有帧来源图册。',
        '', '## 冻结后配对评价', '',
        f'预测冻结 SHA-256：`{sha(T/"PREDICTION_FREEZE.json")}`。此后才读取012逐帧HOLDOUT和已有GT评价缓存；与012在原共同帧上配对。正式P2若精确等于同哈希P1，则复用已核验012同网格指标并标记EXACT_P1_REUSE，未伪称重新推理。',
        '', '| 序号 | P1 HOLDOUT IoU | 013 P2 HOLDOUT IoU | 012 B0 | 012 B1 | 012 B2 |','|---|---:|---:|---:|---:|---:|']
    for r in rows:
        i=r['index'];md.append('| '+' | '.join([str(i)]+[fmt(role_mean(i,'HOLDOUT',k)) for k in ['P1_IoU','P2_IoU','B0_IoU','B1_IoU','B2_IoU']])+' |')
    md+=['','[原共同帧配对表](evidence/COMMON_FRAME_COMPARISON.csv) · [GT形状配对表](evidence/GT_COMPARISON.csv)。GT为固定尺度的独立SE(3)与固定P0对齐形状评价，部署位姿未知；体积因底盖语义为NOT_EVALUABLE，不能当作端到端定位精度。8个物理组、11配置均沿用012的GT身份审计；Ip8.8依赖跨Ring同名原件身份，证据弱于直接R10对应，保留012限制。',
        '', '## 本地可视化、复跑与审查','',
        '[本地总览](gallery/index.html)，含3个代表配置的同视角P1柄根方向、连接前候选、最终P2，并附冻结后的已有GT形状对照。原图真实，三维轴单位mm；被拒候选用紫色，正式P2明确标注。首轮预览仅看FIT。','',
        '```bash','bash experiments/TASK-V6-R1-HISTORICAL-STALK-GROWTH-013/reproduce.sh first','bash experiments/TASK-V6-R1-HISTORICAL-STALK-GROWTH-013/reproduce.sh finish','bash experiments/TASK-V6-R1-HISTORICAL-STALK-GROWTH-013/reproduce.sh audit','bash experiments/TASK-V6-R1-HISTORICAL-STALK-GROWTH-013/reproduce.sh freeze','bash experiments/TASK-V6-R1-HISTORICAL-STALK-GROWTH-013/reproduce.sh evaluate','bash experiments/TASK-V6-R1-HISTORICAL-STALK-GROWTH-013/reproduce.sh report','```','',
        '这些命令是首次执行顺序；已有FIRST/RESULT跳过，已有冻结拒绝二次freeze。已有冻结后不要执行audit（会重写受保护明细）；直接查看产物，或在新任务目录复现。代码只读导入012/008/003冻结路径，reproduce.sh列出当前机器运行时位置。',
        '', '审查修复了固定局部分母、图外ROI裁剪、验收专用帧计数；[审查影响核验](evidence/REVIEW_FIX_AUDIT.json)逐项确认现有候选分数不变，没有新增候选轮次。首例绘图接口异常与修复前记录保留。首轮提交a6b81b7bf已实际推送；最终同步以远端SHA核验收据为准。']
    (T/'TECHNICAL_REPORT.md').write_text('\n'.join(md)+'\n')
    links=''.join(f'<figure><a href="{p.name}"><img src="{p.name}" loading="lazy"></a><figcaption>{p.name}</figcaption></figure>' for p in pictures)
    grid='<table><tr><th>配置</th><th>状态</th><th>候选局部px</th><th>接受外露mm</th></tr>'+''.join('<tr><td>'+html.escape(str(r['index'])+' '+r['group']+' / '+r['configuration'])+'</td><td>'+r['status']+'</td><td>'+fmt(r['local_best_candidate_192px'])+'</td><td>'+fmt(r['accepted_exposed_length_mm'])+'</td></tr>' for r in rows)+'</table>'
    (T/'gallery/index.html').write_text(f'<!doctype html><meta charset="utf-8"><title>013 柄部生长结果</title><style>body{{font-family:sans-serif;max-width:1400px;margin:32px auto;background:#f4f5f8;color:#17202b}}img{{max-width:100%}}table{{border-collapse:collapse;background:white;width:100%}}td,th{{border:1px solid #bbb;padding:8px;text-align:left}}figure{{background:white;padding:12px;margin:24px 0}}</style><h1>013 历史柄部生长</h1><p>8枚物理息肉 / 11配置；正式接受 {accepted}/11。粗候选不等于恢复成功。三维单位mm；GT仅用于冻结后的形状对齐，部署位姿未知。</p><p><a href="../TECHNICAL_REPORT.md">技术报告</a> · <a href="../evidence/RESULTS.csv">结果表</a> · <a href="../evidence/FRAME_SUMMARY.csv">帧来源统计</a></p>'+grid+links)
    print('013_REPORT_DONE',accepted,'accepted',flush=True)


def gt_panel(index,p1,p2,best):
    import matplotlib.pyplot as plt
    from gallery011 import show_mesh,equal_axes
    from gallery012 import rigid
    import gt008
    case=read(T/'postfreeze'/str(index)/'GT_SHAPE.json');entry=case['GT_identity']
    if not entry['status'].startswith('VERIFIED'):return
    assert sha(entry['mesh_path'])==entry['sha256']
    assert sha(entry['original_blend']['path'])==entry['original_blend']['sha256']
    _,_,load_gt=gt008._runtime();gt=load_gt(entry)
    # Historical GT loaders return a mesh mapping in native mm.
    gv=np.asarray(gt['V']);gf=np.asarray(gt.get('F_material',gt['F']))
    candidate=dict(np.load(best['candidate_path']));T1=np.asarray(case['states']['P1']['T']);T2=np.asarray(case['states']['P2']['T'])
    fig=plt.figure(figsize=(14,4.5))
    for j,(name,body,M) in enumerate([('P1 + GT',p1,T1),(('Accepted candidate' if read(folder(index)/'RESULT.json')['status']=='ACCEPTED_CONNECTED_GROWTH' else 'Rejected candidate')+' + GT (P1 transform)',candidate,T1),('Formal P2 + GT',p2,T2)]):
        ax=fig.add_subplot(1,3,j+1,projection='3d');v=rigid(body['V'],M)
        show_mesh(ax,gv,gf,'#bbbbbb',.22);show_mesh(ax,v,body['F'],'#c94caa' if j==1 else '#42aeca',.65)
        equal_axes(ax,[gv,v]);ax.set_title(name,fontsize=9);ax.view_init(elev=25,azim=-65)
    fig.suptitle(f'Config {index} | POST-FREEZE GT | mm | scale=1 rigid shape alignment; deployment pose UNKNOWN',fontsize=11)
    fig.tight_layout();fig.savefig(T/'gallery'/f'GT_{index}.png',dpi=145);plt.close(fig)


if __name__=='__main__':build()
