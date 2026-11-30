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
    results=[];frames=[];directions=[];starts=[];gt=[]
    for index in INDEXES:
        item=b8.items()[index];folder=T10/'runs/results'/item['group']/item['configuration']
        outcome=load(folder/'RESULT.json');growth=load(folder/'GROWTH.json');ev=load(folder/'EVALUATION.json')
        short=item['configuration'] if item['configuration']!='JOINT' else item['group'].split('_closed')[0]+'/JOINT'
        accepted=[a for a in growth['attempts'] if a.get('status')=='ACCEPTED']
        attempted=[a for a in growth['attempts'] if a.get('actual_post_topology_steps',0)>=12]
        best=min((a for a in growth['attempts'] if a.get('final')),
                 key=lambda a:(len(a['final']['reasons']),
                               a['final']['low']['objective']),default=None)
        result=dict(index=index,group=item['group'],configuration=item['configuration'],
                    label=short,status=outcome['status'],added_material_face_N=outcome['added_material_face_N'],
                    roots_N=len(load(folder/'SEEDS.json')['seeds']) if (folder/'SEEDS.json').exists() else 0,
                    candidate_N=len(growth['attempts']),actual_12step_candidates_N=len(attempted),
                    accepted_N=len(accepted),closest_candidate=best['label'] if best else 'NOT_EVALUABLE',
                    closest_remaining='; '.join(best['final']['reasons']) if best else 'NOT_EVALUABLE')
        results.append(result)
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
                      ('DIRECTION_BINS.csv',directions),('INITIAL_GRID.csv',starts),('GT_PAIRED.csv',gt)]:
        table(T10/'evidence'/name,rows)
    freeze=load(T10/'PREDICTION_FREEZE.json');science=load(T10/'SCIENCE_FREEZE.json')
    lines=['# TASK-V6-R1-MULTIVIEW-CONSENSUS-GROWTH-010 技术报告','',
           '## 范围与身份','',
           f"四配置、三物理息肉；Ip2.9 不纳入。010 预测冻结 SHA256：`{b8.sha(T10/'PREDICTION_FREEZE.json')}`；科学协议冻结 SHA256：`{b8.sha(T10/'SCIENCE_FREEZE.json')}`。源 009 预测冻结 SHA256：`{freeze['source_009_freeze_sha256']}`。P0/P1 经 008 代码 key、P0/P1/P2 哈希、003 Body/偏置和独立 verifier 逐例核验。源 009 候选按冻结哈希只读转入 provisional 分支。",'',
           '## 预定方法','',
           '已知目标像素域按 `g=(FN_P0−FN_c−FP_c+FP_P0)/目标像素数` 逐帧记账。同视频 15° 方向分箱取中位数，每视频内箱等权、视频等权；至少两个相隔 20° 的正向箱，视频均衡净收益为正，最差箱不低于 −1.5%，且新增已知背景 FP 不超过目标像素 4%。两独立负箱或严重 FP 硬拒绝；1%/2% 仅作敏感性臂。详见 [PROTOCOL.md](PROTOCOL.md) 和 [预检](evidence/THRESHOLD_PREFLIGHT.json)。', '',
           '两个合法 material disk 根部各做 18 个直接长度、方向、双半轴初值，最多两个进入 16 步参数 Adam；全组最多三个进入 12 步后拓扑联合修复。源 009 被拒分支均保留身份，不当作已接受 P2。预测及选模前不读取 GT/HOLDOUT。', '',
           '## 四配置实际结果','',
           '| 配置 | 状态 | 根 | 12 步候选 | 接受 | 新增材料面 | 最接近候选与剩余冲突 |',
           '| --- | --- | ---: | ---: | ---: | ---: | --- |']
    for row in results:
        lines.append(f"| {row['label']} | {row['status']} | {row['roots_N']} | {row['actual_12step_candidates_N']} | {row['accepted_N']} | {row['added_material_face_N']} | {row['closest_candidate']}: {row['closest_remaining']} |")
    lines += ['', '逐 FIT/HOLDOUT 同 P0 的原/新分辨率见 [逐帧表](evidence/FRAME_PAIRED.csv)；逐方向正反证与敏感性臂见 [方向箱表](evidence/DIRECTION_BINS.csv)；全部多起点及未运行错误见 [初值表](evidence/INITIAL_GRID.csv)。每例候选 `RESULT.json` 保留每步计数、接触修复、独立 CAD/FCL、Ring、HERO/native、失败原因。', '',
              '## 物理修复与限制','',
              'Ip12/004 的 009 Boolean 候选固定 CAD 探针先按原面原探针、实际 8×8 细分定位，在工程 smoke 中 10 次小幅法向校正后达到约 3.47×10⁻⁶ mm 的正安全余量，原固定探针门重新通过；正式候选的后续独立 014 密集 CAD/FCL 与全视角结论以逐候选收据为准。首轮 smoke 因 008 Body 缺少派生 `boundary_vertex` 字段而在科学筛选前失败，已复用 007 `normalize_body` 修正并保留失败收据。', '',
              '## 冻结后 GT 形状评价','',
              f"已评价 {len(gt)//2} 个配置、{len({x['group'] for x in gt})} 个独立物理息肉。尺度固定独立/固定 P0 SE(3) 双向 mean/P95、0.5 mm 覆盖与截面见 [GT 配对表](evidence/GT_PAIRED.csv) 和 [本地图集](gallery/index.html)。GT 真实形状可信，部署位姿未知；底盖语义不足，体积 IoU `NOT_EVALUABLE`。未通过 GT 选择候选或调阈值。", '',
              '## 可复现入口','',
              '`bash experiments/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008/code/python008.sh experiments/TASK-V6-R1-MULTIVIEW-CONSENSUS-GROWTH-010/code/run010.py --source-root /PATH/TO/FROZEN_009_WORKTREE --index 4`；其余索引 3、2、1 相同。预测完成先运行 `freeze010.py`，再运行 `gt010.py`、`gallery010.py`、`summarize010.py`。源原始视频、大权重与旧实验资产没有复制进本任务。','']
    path=T10/'TECHNICAL_REPORT.md';path.write_text('\n'.join(lines),encoding='utf-8')
    return path


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source-root',required=True)
    print(report(p.parse_args().source_root))
