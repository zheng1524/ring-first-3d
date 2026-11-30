"""Build compact postfreeze audit tables and the sole 011 technical report."""
import csv
import json
from pathlib import Path

from run011 import T11, sha


def read(path):
    return json.loads(Path(path).read_text())


def csv_file(name, rows):
    if not rows:
        raise ValueError('EMPTY_TABLE:'+name)
    dest=T11/'evidence'/name
    with dest.open('w', newline='') as out:
        writer=csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader();writer.writerows(rows)
    return dest


def metric(score,state,alignment,key):
    block=score['states'][state][alignment]
    if alignment=='fixed_P0':block=block['metrics']
    return block[key]


def role_mean(evaluation,state,role,key):
    values=[float(row[key]) for row in evaluation[state+'_NATIVE']['frames'] if row['role']==role]
    return sum(values)/len(values) if values else float('nan')


def md_table(headers, rows):
    return '| '+' | '.join(headers)+' |\n| '+' | '.join(['---']*len(headers))+' |\n'+''.join('| '+' | '.join(map(str,row))+' |\n' for row in rows)


def main():
    frozen=read(T11/'PREDICTION_FREEZE.json')
    if any(sha(r['path'])!=r['sha256'] for r in frozen['files']):
        raise ValueError('PREDICTION_FREEZE_HASH_MISMATCH')
    freeze_hash=sha(T11/'PREDICTION_FREEZE.json')
    fcl=read(T11/'evidence/FCL_CONTACT_AUDIT.json')
    fcl_by_index={row['index']:row for row in fcl['cases']}
    results=[];pixels=[];bins=[];gt_rows=[];cad=[];report_rows=[]
    for expected in frozen['expected']:
        i=expected['index'];folder=T11/'runs/results'/expected['group']/expected['configuration']
        result=read(folder/'RESULT.json');growth=read(folder/'GROWTH.json')
        a=read(folder/'A_CANDIDATES.json'); b=read(folder/'B_PROGRESS.json') if (folder/'B_PROGRESS.json').exists() else {'candidates':[]}
        evaluation=read(folder/'EVALUATION_POSTFREEZE.json');score=read(folder/'GT_SHAPE.json')
        if result['status']!=expected['status'] or sha(folder/'P2.npz')!=expected['P2_sha256']:
            raise ValueError('P2_IDENTITY_MISMATCH:'+str(i))
        if evaluation['prediction_freeze_sha256']!=freeze_hash or score['prediction_freeze_sha256']!=freeze_hash:
            raise ValueError('POSTFREEZE_IDENTITY_MISMATCH:'+str(i))
        attempts=growth['attempts'];chosen=attempts[growth['selected_candidate']] if growth['selected_candidate'] is not None else None
        provisional=attempts[growth['best_provisional']] if attempts and growth.get('best_provisional') is not None else None
        display=chosen or provisional
        direction=display['native_direction'] if display and 'native_direction' in display else None
        exposed=display['coarse_exposure']['exposed_stalk_length_mm'] if display and display['coarse_exposure']['status']=='EVALUATED_UNIQUE_FIRST_EXIT' else 'NOT_EVALUABLE'
        results.append(dict(index=i,group=expected['group'],configuration=expected['configuration'],status=result['status'],
            P2_sha256=result['P2_sha256'],distinct_roots_N=result['A_roots_N'],A_candidates_N=result['A_candidate_N'],
            B_candidates_N=result['B_candidate_N'],final_candidates_N=result['final_candidate_N'],
            selected_candidate=growth['selected_candidate'] if chosen else 'NONE',provisional_candidate=growth.get('best_provisional'),
            candidate_exposed_length_mm=exposed,accepted_exposed_length_mm=exposed if chosen else 'NOT_APPLICABLE',
            accepted_added_material_faces_N=result['added_material_face_N'],
            native_P1_to_candidate_video_balanced_net=direction['P1_video_balanced_net_fraction'] if direction else 'NOT_EVALUABLE',
            native_positive_new_face_bins_N=direction['positive_new_face_direction_bins_N'] if direction else 'NOT_EVALUABLE',
            projection_calls_N=result['projection_calls_N'],Boolean_calls_N=result['Boolean_calls_N'],
            elapsed_seconds=result['elapsed_seconds'],source_010_elapsed_seconds=result['source_010_elapsed_seconds'],
            A_projection_cache_hits_N=a['cache_hits_N'],A_error_N=sum(x['status']=='CANDIDATE_ERROR' for x in a['candidates'])))
        if direction:
            for x in direction['frames']:
                pixels.append(dict(index=i,configuration=expected['configuration'],candidate_status=display['status'],
                    frame_id=x['id'],video=x['video'],net_fraction=x['net_fraction'],
                    FN_recovered=x['FN_recovered'],FP_added=x['FP_added'],new_face_FN_recovered=x['new_face_FN_recovered'],
                    known_target_N=x['target_N']))
            for x in direction['direction_bins']:
                bins.append(dict(index=i,configuration=expected['configuration'],candidate_status=display['status'],
                    video=x['video'],bin=x['bin'],views_N=len(x['views']),net_fraction=x['net_fraction'],
                    fn_reduction_fraction=x['fn_reduction_fraction'],fp_increase_fraction=x['fp_increase_fraction'],
                    new_face_FN_median=x['new_face_FN_median'],support_state=x['support_state']))
        for state in ('P0','P1','P2'):
            for role in ('FIT','HOLDOUT'):
                gt_rows.append(dict(index=i,configuration=expected['configuration'],state=state,role=role,
                    native_mean_IoU=role_mean(evaluation,state,role,'IoU'),
                    native_mean_boundary_MAE_px=role_mean(evaluation,state,role,'Boundary_MAE_px')))
        for state in ('P0','P2'):
            for alignment in ('independent','fixed_P0'):
                block=score['states'][state][alignment]
                if alignment=='fixed_P0':block=block['metrics']
                gt_rows.append(dict(index=i,configuration=expected['configuration'],state=state,role='GT_'+alignment,
                    native_mean_IoU='',native_mean_boundary_MAE_px='',
                    symmetric_mean_mm=block['symmetric_mean_mm'],symmetric_p95_mm=block['symmetric_p95_mm'],
                    GT_coverage_at_0p5mm=block['thresholds']['0.5']['GT_coverage'],volume_status=block['volume']['status']))
        audit=fcl_by_index.get(i)
        for video in audit['per_video'] if audit else []:
            cad.append(dict(index=i,configuration=expected['configuration'],video=video['video'],status=video['status'],
                baseline_contacts_N=video['baseline_contacts_N'],candidate_contacts_N=video['candidate_contacts_N'],
                baseline_collision=video['baseline_collision'],candidate_collision=video['candidate_collision'],
                new_sweep_contacts_N=video['new_sweep_contacts_N'],new_spatial_contacts_N=video['new_spatial_contacts_N'],
                worsened_contacts_N=video['worsened_contacts_N'],baseline_max_depth_mm=video['baseline_max_depth_mm'],
                candidate_max_depth_mm=video['candidate_max_depth_mm']))
        report_rows.append((result,growth,display,score,evaluation,a,b))
    # Use one schema per table; records with unavailable fields stay explicitly blank.
    gt_keys=list(dict.fromkeys(k for row in gt_rows for k in row))
    gt_rows=[{k:row.get(k,'') for k in gt_keys} for row in gt_rows]
    for name,rows in [('RESULTS.csv',results),('PIXEL_EVIDENCE.csv',pixels),('DIRECTION_BINS.csv',bins),('GT_PAIRED.csv',gt_rows),('CAD_PAIRED.csv',cad)]:
        csv_file(name,rows)
    report=['# TASK-V6-R1-FAST-BROAD-ROOT-GROWTH-011 技术报告','',
        '## 范围与冻结','',
        '本轮为四个配置、三个独立物理组的 pilot；Ip12/005 与 Ip12/004 是同一物理组的不同观测配置。008 的 P0/P1、RAW 相机、Ring CAD、HERO 与 FIT/HOLDOUT 身份经原缓存核验。009/010 只读对照，没有用其候选网格热启动。预测选择只使用 FIT；HOLDOUT 与 GT 在预测冻结后评估。008 上游缓存核验可读取 HOLDOUT 元数据，但不向 011 选择器提供 HOLDOUT 证据。','',
        f'预测冻结 SHA-256：`{freeze_hash}`；源 008 冻结：`{frozen["source_008_freeze_sha256"]}`；源 009：`{frozen["source_009_freeze_sha256"]}`；源 010：`{frozen["source_010_freeze_sha256"]}`。冻结含 {len(frozen["files"])} 个本地文件哈希。','',
        '## 方法','',
        '从 FIT 已知缺口反投影得到 P1 材料附着邻域，合并空间等价根；不以 009 top-2 或 ≥4 视角作为入口硬门。每根四个参数化双半轴形状，A级最多五根/二十形状，128 px P1 投影缓存、已知区域 FN/FP 与真正新面补缺。B级最多两个不同根，按 35/70/100% 样条外伸试探；仅最终最多两名做原生 FIT 和完整物理。所有阈值在 HOLDOUT/GT 前写入 `PROTOCOL.md`。','',
        '净收益按 P1→候选计算，视频先均衡、每视频按 15° 独立方向箱汇总。通过要求两个相隔 ≥20° 且有新面补缺的正收益箱、整体净收益 >0、最差箱 ≥−0.02、可靠已知背景新增 FP ≤目标像素 4%，并通过原生 FIT 与 Ring/网格物理门。单帧轻微下降允许；方向箱的 `UNSUPPORTED_UNCERTAIN` 专指原根点种子视角支持不足，真实投影产生的 FN/FP 与新面补缺仍单独记录，不把它当作反证。外露长度用冻结 Body SDF 上样条首次出界后的弧长，出口不可唯一判定时记 `NOT_EVALUABLE`。','',
        '## 结果总表','',
        md_table(['配置','P2 状态','根/A/B/最终','候选外露 mm','接受外露 mm','新面','投影/Boolean','秒（010 秒）'],[
            [f"{x['configuration']} ({x['index']})",x['status'],f"{x['distinct_roots_N']}/{x['A_candidates_N']}/{x['B_candidates_N']}/{x['final_candidates_N']}",
             f"{x['candidate_exposed_length_mm']:.3f}" if isinstance(x['candidate_exposed_length_mm'],float) else x['candidate_exposed_length_mm'],
             f"{x['accepted_exposed_length_mm']:.3f}" if isinstance(x['accepted_exposed_length_mm'],float) else x['accepted_exposed_length_mm'],
             x['accepted_added_material_faces_N'],f"{x['projection_calls_N']}/{x['Boolean_calls_N']}",
             f"{x['elapsed_seconds']:.1f} ({x['source_010_elapsed_seconds']:.1f})"] for x in results]),
        '每配置预算按 FIT 视频数 ×1200 秒计；各例均未触及时间上限。上表时间含输入缓存核验和阶段检查，010 为其冻结结果记录的原运行耗时，工作量不同，仅供计算成本参考。A级投影缓存命中及每候选参数见 `evidence/RESULTS.csv`、各例 `A_CANDIDATES.json`/`B_PROGRESS.json`。','',
        '## 每例判定与独立评价','']
    for (result,growth,display,score,evaluation,a,b),summary in zip(report_rows,results):
        i=result['index'];status=result['status'];chosen=growth['selected_candidate'] is not None
        report += [f"### {result['group']} / {result['configuration']}（索引 {i}）",'',
            f"P2=`{status}`；A 根 {result['A_roots_N']}、形状 {result['A_candidate_N']}，B {result['B_candidate_N']}、最终 {result['final_candidate_N']}；P2 新材料面 {result['added_material_face_N']}。"]
        if display:
            direction=display['native_direction'];exposure=display['coarse_exposure']
            report += [f"{'接受' if chosen else '最佳 PROVISIONAL'} 候选：根 {display['root']}，首次出界外露 {exposure.get('exposed_stalk_length_mm','NOT_EVALUABLE'):.3f} mm；原生 FIT P1→候选视频均衡净收益 {direction['P1_video_balanced_net_fraction']:+.5f}，正向新面方向箱 {direction['positive_new_face_direction_bins_N']}，最差箱 {direction['worst_bin_net_fraction']:+.5f}；候选判定原因 {display['reasons'] or '无'}。"]
            if display.get('physical'):
                report += [f"物理门原因 {display['physical']['reasons'] or '无'}；Boolean 调用 {display['topology']['Boolean_calls_N']}。"]
        else:
            strongest=a['candidates'][0]
            report += [f"A级最强候选净收益 {strongest.get('net',float('nan')):+.5f}；没有正向新面独立方向证据，停止 B 级。P2=P1；不得把两个弱根写成零种子。"]
        audit=fcl_by_index.get(i)
        if audit:
            report += [f"独立 FCL 审计 `{audit['status']}`；新增 sweep 接触 {sum(v['new_sweep_contacts_N'] for v in audit['per_video'])}，新增空间接触 {sum(v['new_spatial_contacts_N'] for v in audit['per_video'])}；既有碰撞仍按原值记录，不宣称无 Ring 接触。"]
        p0=score['states']['P0']['independent'];p2=score['states']['P2']['independent']
        fixed=score['states']['P2']['fixed_P0']['metrics']
        report += [f"GT 固定尺度独立刚体对齐：P0→P2 对称均值 {p0['symmetric_mean_mm']:.4f}→{p2['symmetric_mean_mm']:.4f} mm，P95 {p0['symmetric_p95_mm']:.4f}→{p2['symmetric_p95_mm']:.4f} mm，0.5 mm GT 覆盖 {p0['thresholds']['0.5']['GT_coverage']:.4f}→{p2['thresholds']['0.5']['GT_coverage']:.4f}。P2 固定 P0 位姿均值 {fixed['symmetric_mean_mm']:.4f} mm；体积 `{p2['volume']['status']}`。",
                   f"原生 FIT 平均 IoU P1→P2 {role_mean(evaluation,'P1','FIT','IoU'):.5f}→{role_mean(evaluation,'P2','FIT','IoU'):.5f}；HOLDOUT {role_mean(evaluation,'P1','HOLDOUT','IoU'):.5f}→{role_mean(evaluation,'P2','HOLDOUT','IoU'):.5f}。",'']
    report += ['## 解读与失败保留','',
        'Ip12/005 与 /004 各接受一段约 1.3 mm 外露生长，原生 FIT 与 HOLDOUT 轮廓有小幅增益；两者为同一物理组，不能计作两组独立成功。005 固定 P0 位姿 GT 均值略变差；004 独立对齐 P95 变差，故不能宣称 GT 全面改善或完整解剖柄恢复。Ip10.3 两段视频的最终候选因独立新面方向不足、净收益或可靠 P0 地板未过而保留 PROVISIONAL，P2=P1。IIa4.5 有两个弱根但 A 级证据均不成立，保留 A_ONLY 结果。','',
        '源 008/009/010 的 GT 是 Blender 真形状参考，部署相机/Ring 位姿未知。刚体对齐指标仅测形状；固定 P0 对齐也不是视频级端到端位姿精度。Cap/solid 语义不一致的体积记 `NOT_EVALUABLE_CAP_SEMANTICS`。不以 GLB 美观代替精度、覆盖或 CAD。','',
        '工程失败：初次 B 级调用缺少旧接口 `r9` 别名，失败完整账保留在 `evidence/ENGINEERING_FAILURE_R9_CONTRACT.json`，修正后重跑；初次冻结缺 `parent_freeze_sha256`，GT 适配器在读取 GT 前拒绝，旧冻结保留 `evidence/INVALID_FREEZE_SCHEMA.json`，修正后预测冻结并完成 GT。没有把失败写作零改善。','',
        '## 文件与重跑','',
        '`gallery/index.html` 提供每例 A 概览、候选多视角及对齐 GT 图。`evidence/RESULTS.csv`、`PIXEL_EVIDENCE.csv`、`DIRECTION_BINS.csv`、`GT_PAIRED.csv`、`CAD_PAIRED.csv` 给出精确数值。每例 `ROOTS.json`、`A_CANDIDATES.json`、`B_PROGRESS.json`、`GROWTH.json`、`RESULT.json` 是审查入口。完整预测网格 NPZ 与原始大资产仅保留本地；精选图和小表提交。','',
        '在同一来源与环境下重跑（以下 `$SRC` 是只读 008/009 冻结 worktree）：','',
        '```bash',
        'PY=experiments/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008/code/python008.sh',
        'C=experiments/TASK-V6-R1-FAST-BROAD-ROOT-GROWTH-011/code',
        'bash "$PY" "$C/run011.py" --source-root "$SRC" --index 3 --stage A',
        'bash "$PY" "$C/run011.py" --source-root "$SRC" --index 3 --stage B',
        'bash "$PY" "$C/run011.py" --source-root "$SRC" --index 4 --stage A',
        'bash "$PY" "$C/run011.py" --source-root "$SRC" --index 4 --stage B',
        'bash "$PY" "$C/run011.py" --source-root "$SRC" --index 2 --stage A',
        'bash "$PY" "$C/run011.py" --source-root "$SRC" --index 2 --stage B',
        'bash "$PY" "$C/run011.py" --source-root "$SRC" --index 1 --stage A',
        'bash "$PY" "$C/run011.py" --source-root "$SRC" --index 1 --stage B',
        'bash "$PY" "$C/audit011.py" --source-root "$SRC"',
        'bash "$PY" "$C/freeze011.py" --source-root "$SRC"',
        'bash "$PY" "$C/gt011.py" --source-root "$SRC"',
        'bash "$PY" "$C/holdout011.py" --source-root "$SRC"',
        'bash "$PY" "$C/postgallery011.py" --source-root "$SRC"',
        'bash "$PY" "$C/summarize011.py"',
        '```','',
        '已有结果上重跑会触发防覆盖保护；需在全新 011 输出目录或独立 worktree 运行。预测冻结后不得修改预测代码与冻结文件。']
    (T11/'TECHNICAL_REPORT.md').write_text('\n'.join(report)+'\n')
    print('011_REPORT',T11/'TECHNICAL_REPORT.md',len(results),len(pixels),len(bins),len(cad))


if __name__=='__main__':main()
