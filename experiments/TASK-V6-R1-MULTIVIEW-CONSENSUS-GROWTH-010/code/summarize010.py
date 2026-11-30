"""Create compact postfreeze tables and one Chinese technical report."""
from pathlib import Path
import argparse
import csv
import json
import sys

T10=Path(__file__).resolve().parents[1]
INDEXES=(4,3,2,1)


def load(path):return json.loads(Path(path).read_text())


def table(path,rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    keys=list(dict.fromkeys(k for row in rows for k in row))
    with path.open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=keys,lineterminator='\n')
        writer.writeheader();writer.writerows(rows)


def report(source_root):
    source_root=Path(source_root).resolve()
    if not (T10/'PREDICTION_FREEZE.json').exists():
        raise ValueError('REPORT_REQUIRES_FROZEN_PREDICTIONS')
    t8=source_root/'experiments/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008'
    sys.path.insert(0,str(t8/'code'))
    import bootstrap008 as b8
    results=[];frames=[];directions=[];pixels=[];starts=[];post_steps=[];gt=[];accepted_details=[]
    for index in INDEXES:
        item=b8.items()[index];folder=T10/'runs/results'/item['group']/item['configuration']
        outcome=load(folder/'RESULT.json');growth=load(folder/'GROWTH.json');ev=load(folder/'EVALUATION.json')
        short=item['configuration'] if item['configuration']!='JOINT' else item['group'].split('_closed')[0]+'/JOINT'
        accepted=[a for a in growth['attempts'] if a.get('status')=='ACCEPTED']
        attempted=[a for a in growth['attempts'] if a.get('actual_post_topology_steps',0)>=12]
        selected=growth['attempts'][growth['selected_candidate']] if growth.get('selected_candidate') is not None else None
        reliable=selected['final']['direction']['frames'] if selected else []
        worst=min(reliable,key=lambda row:row['iou_delta'],default=None)
        best=min((a for a in growth['attempts'] if a.get('final')),
                 key=lambda a:(len(a['final']['reasons']),
                               a['final']['low']['objective']),default=None)
        result=dict(index=index,group=item['group'],configuration=item['configuration'],
                    label=short,status=outcome['status'],added_material_face_N=outcome['added_material_face_N'],
                    roots_N=len(load(folder/'SEEDS.json')['seeds']) if (folder/'SEEDS.json').exists() else 0,
                    candidate_N=len(growth['attempts']),actual_12step_candidates_N=len(attempted),
                    accepted_N=len(accepted),new_sweep_material_face_N=selected.get('new_material_face_N',0) if selected else 0,
                    worst_reliable_FIT_view=worst['id'] if worst else 'NOT_EVALUABLE',
                    worst_reliable_FIT_native_IoU_delta=worst['iou_delta'] if worst else 'NOT_EVALUABLE',
                    closest_candidate=best['label'] if best else 'NOT_EVALUABLE',
                    closest_remaining='; '.join(best['final']['reasons']) if best else 'NOT_EVALUABLE')
        results.append(result)
        if selected:
            f=selected['final'];d=f['direction']
            containing=next((x for x in d['direction_bins'] if worst['id'] in x['views']),None) if worst else None
            accepted_details.append(dict(label=short,selected=selected,worst=worst,
                                         containing=containing,physical=f['physical']))
        for domain in ('', '_NATIVE'):
            lookup={s:{x['id']:x for x in ev[s+domain]['frames']} for s in ('P0','P1','P2')}
            for uid,first in lookup['P0'].items():
                a,b=lookup['P1'][uid],lookup['P2'][uid]
                frames.append(dict(index=index,group=item['group'],configuration=item['configuration'],
                                   domain='native' if domain else '192',view=uid,role=first['role'],
                                   P0_IoU=first['IoU'],P1_IoU=a['IoU'],P2_IoU=b['IoU'],
                                   P0_Boundary_px=first['Boundary_MAE_px'],
                                   P1_Boundary_px=a['Boundary_MAE_px'],
                                   P2_Boundary_px=b['Boundary_MAE_px']))
        for number,attempt in enumerate(growth['attempts']):
            if 'final' in attempt:
                final=attempt['final'];d=final['direction']
                for binrow in d['direction_bins']:
                    directions.append(dict(index=index,group=item['group'],configuration=item['configuration'],
                                           candidate=number,label=attempt['label'],status=attempt['status'],
                                           bin=binrow['bin'],video=binrow['video'],views='|'.join(binrow['views']),
                                           supporting='|'.join(binrow['seed_support_views']),
                                           unsupported='|'.join(binrow['unsupported_views']),
                                           weight=binrow['weight'],net_fraction=binrow['net_fraction'],
                                           FN_reduction_fraction=binrow['fn_reduction_fraction'],
                                           FP_increase_fraction=binrow['fp_increase_fraction'],
                                           IoU_delta=binrow['iou_delta'],
                                           sensitivity_1pct=final['sensitivity']['0.01'],
                                           sensitivity_1p5pct=final['sensitivity']['0.015'],
                                           sensitivity_2pct=final['sensitivity']['0.02']))
                for view in d['frames']:
                    gross_target_gain=view['new_face_FN_recovered']+view['old_body_FN_recovered']
                    gross_background_gain=view['new_face_FP_added']+view['old_body_FP_added']
                    target_loss=gross_target_gain-view['FN_recovered']
                    background_loss=gross_background_gain-view['FP_added']
                    if target_loss<0 or background_loss<0 or target_loss+background_loss!=view['old_body_visibility_lost_N']:
                        raise ValueError('PIXEL_GAIN_LOSS_ATTRIBUTION_INCONSISTENT')
                    pixels.append(dict(index=index,group=item['group'],configuration=item['configuration'],
                                       candidate=number,label=attempt['label'],status=attempt['status'],
                                       view=view['id'],seed_support=view['seed_support'],
                                       target_N=view['target_N'],FN0=view['FN0'],FN_candidate=view['FN1'],
                                       FP0=view['FP0'],FP_candidate=view['FP1'],
                                       FN_recovered=view['FN_recovered'],FP_added=view['FP_added'],
                                       new_face_FN_recovered=view['new_face_FN_recovered'],
                                       new_face_FP_added=view['new_face_FP_added'],
                                       old_body_FN_recovered=view['old_body_FN_recovered'],
                                       old_body_FP_added=view['old_body_FP_added'],
                                       gross_target_prediction_gain=gross_target_gain,
                                       gross_background_prediction_gain=gross_background_gain,
                                       target_prediction_loss=target_loss,
                                       background_prediction_loss=background_loss,
                                       unknown_new_face_pixels=view['unknown_new_face_pixels'],
                                       net_fraction=view['net_fraction'],IoU_delta=view['iou_delta'],
                                       boundary_delta_px=view['Boundary_delta_px']))
        for path in folder.glob('root_*/INITIAL_GRID.json'):
            for row in load(path):
                starts.append(dict(index=index,group=item['group'],configuration=item['configuration'],
                                   root=path.parent.name,length_factor=row['start']['length_factor'],
                                   radius_factors=str(row['start']['radius_factors']),
                                   axis_angle_deg=row['start']['axis_angle_deg'],
                                   centerline_length_mm=row.get('dimensions',{}).get('centerline_length_mm','NOT_EVALUABLE'),
                                   semiaxis_min_mm=str(row.get('dimensions',{}).get('semiaxis_min_mm','NOT_EVALUABLE')),
                                   semiaxis_max_mm=str(row.get('dimensions',{}).get('semiaxis_max_mm','NOT_EVALUABLE')),
                                   direction_status=row.get('risk',{}).get('status','NOT_EVALUABLE'),
                                   error=row.get('error','')))
        for path in folder.glob('candidate_*/POST_TOPOLOGY_DIMENSIONS.json'):
            audit=load(path)
            for row in audit['steps']:
                post_steps.append(dict(index=index,group=item['group'],configuration=item['configuration'],
                                       candidate=path.parent.name,step=row['step'],stage=row['stage'],
                                       accepted=row['accepted'],centerline_length_mm=row['centerline_length_mm'],
                                       centerline_proxy_length_mm=row.get('centerline_proxy_length_mm','NOT_EVALUABLE'),
                                       axial_extent_mm=row.get('axial_extent_mm','NOT_EVALUABLE'),
                                       semiaxis_proxy_min_mm=str(row.get('semiaxis_proxy_min_mm','NOT_EVALUABLE')),
                                       semiaxis_proxy_max_mm=str(row.get('semiaxis_proxy_max_mm','NOT_EVALUABLE')),
                                       status=row['status'],accepted_state_sha256=row['accepted_state_sha256']))
        scorepath=folder/'GT_SHAPE.json'
        if scorepath.exists():
            score=load(scorepath)
            if score['status']=='EVALUATED_ALIGNED_SHAPE':
                for state in ('P0','P2'):
                    s=score['states'][state]
                    gt.append(dict(index=index,group=item['group'],configuration=item['configuration'],state=state,
                                   independent_mean_mm=s['independent']['symmetric_mean_mm'],
                                   independent_P95_mm=s['independent']['symmetric_p95_mm'],
                                   fixed_P0_mean_mm=s['fixed_P0']['metrics']['symmetric_mean_mm'],
                                   fixed_P0_P95_mm=s['fixed_P0']['metrics']['symmetric_p95_mm'],
                                   GT_coverage_0p5mm=s['independent']['thresholds']['0.5']['GT_coverage'],
                                   volume='NOT_EVALUABLE_CAP_SEMANTICS'))
    for name,rows in [('CONFIG_RESULTS.csv',results),('FRAME_PAIRED.csv',frames),
                      ('DIRECTION_BINS.csv',directions),('PIXEL_EVIDENCE.csv',pixels),
                      ('INITIAL_GRID.csv',starts),('POST_TOPOLOGY_DIMENSIONS.csv',post_steps),
                      ('GT_PAIRED.csv',gt)]:
        table(T10/'evidence'/name,rows)
    freeze=load(T10/'PREDICTION_FREEZE.json');science=load(T10/'SCIENCE_FREEZE.json')
    lines=['# TASK-V6-R1-MULTIVIEW-CONSENSUS-GROWTH-010 技术报告','',
           '## 范围与身份','',
           f"四配置、三物理息肉；Ip2.9 不纳入。010 预测冻结 SHA256：`{b8.sha(T10/'PREDICTION_FREEZE.json')}`；科学协议冻结 SHA256：`{b8.sha(T10/'SCIENCE_FREEZE.json')}`。源 009 预测冻结 SHA256：`{freeze['source_009_freeze_sha256']}`。P0/P1 经 008 代码 key、P0/P1/P2 哈希、003 Body/偏置和独立 verifier 逐例核验。源 009 候选按冻结哈希只读转入 provisional 分支。",'',
           '## 预定方法','',
           '已知目标像素域按 `g=(FN_P0−FN_c−FP_c+FP_P0)/目标像素数` 逐帧记账。同视频 15° 方向分箱取中位数，每视频内箱等权、视频等权；至少两个相隔 20° 的正向箱，视频均衡净收益为正，最差箱不低于 −1.5%，且新增已知背景 FP 不超过目标像素 4%。两独立负箱或严重 FP 硬拒绝；1%/2% 仅作敏感性臂。详见 [PROTOCOL.md](PROTOCOL.md) 和 [预检](evidence/THRESHOLD_PREFLIGHT.json)。', '',
           '两个合法 material disk 根部各做 18 个直接长度、方向、双半轴初值，最多两个进入 16 步参数 Adam；全组最多三个进入 12 步后拓扑联合修复。源 009 被拒分支均保留身份，不当作已接受 P2。GT 在预测冻结前不读取。008 Domain 会预加载并计算 HOLDOUT 帧，但 FIT 过滤的损失、种子、方向箱与接纳门不使用 HOLDOUT 指标；原 `HOLDOUT_read=false` 收据语义已在 [披露更正](evidence/HOLDOUT_DISCLOSURE_CORRECTION.json) 中更正。', '',
           '## 四配置实际结果','',
           '| 配置 | 状态 | 根 | 12 步候选 | 接受 | 净增材料面 / 新 sweep 面 | 最差可靠 FIT IoU Δ | 最接近候选与剩余冲突 |',
           '| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |']
    for row in results:
        lines.append(f"| {row['label']} | {row['status']} | {row['roots_N']} | {row['actual_12step_candidates_N']} | {row['accepted_N']} | {row['added_material_face_N']} / {row['new_sweep_material_face_N']} | {row['worst_reliable_FIT_native_IoU_delta']} | {row['closest_candidate']}: {row['closest_remaining']} |")
    for detail in accepted_details:
        view=detail['worst'];binrow=detail['containing'];phys=detail['physical']
        collision=', '.join(k+'='+str(v['FCL_collision']) for k,v in phys['independent014']['summary'].items())
        lines.append(f"\n{detail['label']} 接受候选的最差可靠帧 `{view['id']}`：IoU Δ={view['iou_delta']:.6f}，FN 恢复 {view['FN_recovered']}、FP 新增 {view['FP_added']}（目标像素比 {view['fp_increase_fraction']:.4%}），其中新 sweep 面 FP 新增 {view['new_face_FP_added']}；所属方向箱中位净收益 {binrow['net_fraction']:.6f}。独立 FCL 标志 {collision}；门控比较的是相对 P0/P1 的新增或加重碰撞，现存基线碰撞不等于无碰撞。")
    lines += ['', '逐 FIT/HOLDOUT 同 P0 的原/新分辨率见 [逐帧表](evidence/FRAME_PAIRED.csv)；逐方向正反证与敏感性臂见 [方向箱表](evidence/DIRECTION_BINS.csv)；失败帧 FN/FP、新 sweep 与原 Body 可见归因见 [像素证据表](evidence/PIXEL_EVIDENCE.csv)。归因列中的新面/旧面“恢复/新增”是**毛增**，净 FN/FP 另列；目标/背景预测丢失也单独列出，二者之差才是净变化。全部多起点及未运行错误见 [初值表](evidence/INITIAL_GRID.csv)。16 步参数控制点与双半轴详见各根 `PARAMETER_HISTORY.json`；12 步后拓扑真实网格的轴向长度和两横向半轴**几何代理**见 [逐步尺寸表](evidence/POST_TOPOLOGY_DIMENSIONS.csv)，Boolean 后原 spline 中心线已非参数化，精确中心线长度记 `NOT_EVALUABLE`。每例候选 `RESULT.json` 与冻结的 `reoptimize/history.json` 保留回退、接触修复、Ring、HERO/native 和失败原因。', '',
              '## 物理修复与限制','',
              'Ip12/004 的 009 Boolean 候选固定 CAD 探针先按原面原探针、实际 8×8 细分定位，在工程 smoke 中 10 次小幅法向校正后达到约 3.47×10⁻⁶ mm 的正安全余量，原固定探针门重新通过；正式候选的后续独立 014 密集 CAD/FCL 与全视角结论以逐候选收据为准。对基线已有 FCL 碰撞的配置，又逐接触面身份、CAD 面身份和穿透深度复核，且单独对新 sweep 子网格运行 FCL；详见 [接触审计](evidence/FCL_CONTACT_AUDIT.json)。首轮 smoke 因 008 Body 缺少派生 `boundary_vertex` 字段而在科学筛选前失败，已复用 007 `normalize_body` 修正并保留失败收据。`BOOLEAN_SELF_INTERSECTION` 是实际三角网格的硬几何失败，即使执行器把该异常记录为 `CANDIDATE_ERROR` 也不当作科研通过。所有“接受”只表示本轮预封存观测与物理门通过，不能直接称作解剖学柄部已复原。', '',
              '## 冻结后 GT 形状评价','',
              f"已评价 {len(gt)//2} 个配置、{len({x['group'] for x in gt})} 个独立物理息肉。尺度固定独立/固定 P0 SE(3) 双向 mean/P95、0.5 mm 覆盖与截面见 [GT 配对表](evidence/GT_PAIRED.csv) 和 [本地图集](gallery/index.html)。GT 真实形状可信，部署位姿未知；底盖语义不足，体积 IoU `NOT_EVALUABLE`。未通过 GT 选择候选或调阈值。", '',
              '## 可复现入口','',
              '`bash experiments/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008/code/python008.sh experiments/TASK-V6-R1-MULTIVIEW-CONSENSUS-GROWTH-010/code/run010.py --source-root /PATH/TO/FROZEN_009_WORKTREE --index 4`；其余索引 3、2、1 相同。预测完成先运行 `audit_dimensions010.py`、`audit_fcl010.py`、`correct_holdout010.py`、`freeze010.py`，再运行 `gt010.py`、`gallery010.py`、`summarize010.py`。源原始视频、大权重与旧实验资产没有复制进本任务。','']
    path=T10/'TECHNICAL_REPORT.md';path.write_text('\n'.join(lines),encoding='utf-8')
    return path


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source-root',required=True)
    print(report(p.parse_args().source_root))
