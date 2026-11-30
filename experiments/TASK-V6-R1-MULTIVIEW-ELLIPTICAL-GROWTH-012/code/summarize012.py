"""Compact paired tables and the single required 012 technical report."""
from collections import defaultdict
from pathlib import Path
import csv
import json
import math
import statistics

import numpy as np

from cohort012 import T12, sha
from posteval012 import require_freeze, arm_folder
from run012 import read


def csv_file(name,rows):
    path=T12/'evidence'/name
    path.parent.mkdir(parents=True,exist_ok=True)
    keys=sorted(set().union(*(row.keys() for row in rows))) if rows else []
    with path.open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=keys,lineterminator='\n')
        writer.writeheader();writer.writerows(rows)
    return path


def role_mean(frames,role,key):
    values=[float(frame[key]) for frame in frames if frame['role']==role and frame.get(key) is not None]
    return float(np.mean(values)) if values else float('nan')


def widths(attempt,arm):
    if attempt is None:return None
    if arm=='B0':
        logits=attempt.get('dimensions',{}).get('radii_logits')
        if logits is None:return None
        axes=np.logaddexp(0.,np.asarray(logits,float))
        return dict(root=axes[0].tolist(),middle=axes[2].tolist(),tip=axes[-1].tolist())
    return attempt.get('generator',{}).get('section_semiaxes_mm')


def shape_metrics(score,name,alignment):
    state=score.get('states',{}).get(name)
    if state is None:return dict(mean_mm=float('nan'),p95_mm=float('nan'),coverage_0p5=float('nan'))
    block=state[alignment]
    if alignment=='fixed_P0':block=block['metrics']
    return dict(mean_mm=block['symmetric_mean_mm'],p95_mm=block['symmetric_p95_mm'],
                coverage_0p5=block['thresholds']['0.5']['GT_coverage'])


def md(headers,rows):
    return '| '+' | '.join(headers)+' |\n| '+' | '.join(['---']*len(headers))+' |\n'+''.join(
        '| '+' | '.join(str(x) for x in row)+' |\n' for row in rows)


def fmt(value,digits=3):
    if isinstance(value,(int,float,np.number)):
        return f'{value:.{digits}f}' if math.isfinite(value) else 'NaN'
    return str(value)


def group_medians(rows,arm,key):
    grouped=defaultdict(list)
    for row in rows:
        if row['arm']==arm and math.isfinite(row[key]):grouped[row['group']].append(row[key])
    per_group=[statistics.mean(values) for values in grouped.values()]
    return len(per_group),statistics.median(per_group) if per_group else float('nan')


def build():
    frozen=require_freeze();freeze_hash=sha(T12/'PREDICTION_FREEZE.json')
    b0_fcl=read(T12/'evidence/B0_FCL_AUDIT.json')
    fcl_by_index={row['index']:row for row in b0_fcl['cases']}
    p1_replay=read(T12/'evidence/P1_REPLAY_PROGRESS.json')
    replay_time={(row['group'],row['configuration']):row['seconds'] for row in p1_replay}
    results=[];direction=[];hero_sources=[];report_rows=[]
    for case in frozen['expected']:
        index=case['index'];group=case['group'];conf=case['configuration']
        post=T12/'runs/postfreeze'/group/conf
        fit=read(post/'FIT_HOLDOUT.json');gt=read(post/'GT_SHAPE.json')
        if fit['prediction_freeze_sha256']!=freeze_hash or gt['prediction_freeze_sha256']!=freeze_hash:
            raise ValueError('POSTFREEZE_IDENTITY_MISMATCH')
        p1_gt=shape_metrics(gt,'P1','independent')
        for arm in ('B0','B1','B2'):
            folder=arm_folder(case,arm)
            result=read(folder/'RESULT.json');growth=read(folder/'GROWTH.json')
            if result['status']!=case['arms'][arm]['status'] or sha(folder/'P2.npz')!=case['arms'][arm]['P2_sha256']:
                raise ValueError('PREDICTION_IDENTITY_MISMATCH')
            selected=growth.get('selected_candidate')
            candidate=(growth['attempts'][selected] if selected is not None else
                       growth['attempts'][growth['best_provisional']]
                       if growth.get('best_provisional') is not None and growth.get('attempts') else None)
            accepted=selected is not None
            exposure=(candidate or {}).get('coarse_exposure',{})
            length=exposure.get('exposed_stalk_length_mm') if exposure.get('status')=='EVALUATED_UNIQUE_FIRST_EXIT' else float('nan')
            dimension=widths(candidate,arm)
            native=(candidate or {}).get('native_direction',{})
            hero=(candidate or {}).get('final_HERO',(candidate or {}).get('coarse_HERO',{})) if arm=='B2' else {}
            if arm=='B2' and not hero:
                progress=folder/'B_PROGRESS.json'
                candidates=read(progress)['candidates'] if progress.exists() else []
                seen=[x.get('HERO',{}) for x in candidates if x.get('HERO')]
                hero=max(seen,key=lambda x:x.get('overlap_sample_N',0),default={})
            for source in hero.get('sources',[]):
                hero_sources.append(dict(index=index,group=group,configuration=conf,arm=arm,
                                         candidate_status='ACCEPTED' if accepted else 'PROVISIONAL',**source))
            for bin_row in native.get('direction_bins',[]):
                direction.append(dict(index=index,group=group,configuration=conf,arm=arm,
                                      candidate_status='ACCEPTED' if accepted else 'PROVISIONAL',
                                      video=bin_row['video'],bin=bin_row['bin'],
                                      net_fraction=bin_row['net_fraction'],
                                      FN_reduction_fraction=bin_row['fn_reduction_fraction'],
                                      FP_increase_fraction=bin_row['fp_increase_fraction'],
                                      new_face_FN_median=bin_row['new_face_FN_median'],
                                      support_state=bin_row['support_state']))
            score=shape_metrics(gt,arm,'independent');fixed=shape_metrics(gt,arm,'fixed_P0')
            source=read(T12/'runs/source'/group/conf/'SOURCE.json')
            row=dict(index=index,group=group,configuration=conf,arm=arm,
                     source_kind=case['source_kind'],coordinate_status=case['coordinate_status'],
                     source_003_review_flags=source.get('source_003_review_flags',[]),
                     SCREEN=case['SCREEN'],FIT_N=source['FIT_N'],HOLDOUT_N=source['HOLDOUT_N'],
                     source_P1_sha256=case['P1_sha256'],status=result['status'],
                     accepted=accepted,selected_candidate=selected if accepted else 'NONE',
                     provisional_candidate=growth.get('best_provisional'),
                     accepted_exposed_length_mm=length if accepted else float('nan'),
                     provisional_exposed_length_mm=length if not accepted else float('nan'),
                     root_axes_mm=dimension['root'] if dimension else 'NOT_EVALUABLE',
                     middle_axes_mm=dimension['middle'] if dimension else 'NOT_EVALUABLE',
                     tip_axes_mm=dimension['tip'] if dimension else 'NOT_EVALUABLE',
                     native_P1_to_candidate_net=native.get('P1_video_balanced_net_fraction',float('nan')),
                     positive_new_face_direction_bins_N=native.get('positive_new_face_direction_bins_N',0),
                     worst_direction_bin_net=native.get('worst_bin_net_fraction',float('nan')),
                     HERO_status=hero.get('status','NOT_IN_ARM' if arm!='B2' else 'NO_TRUSTED_LOCAL_GRADIENT'),
                     HERO_fallback=result.get('HERO_fallback','NONE'),
                     HERO_effective_source_N=hero.get('effective_source_N',0),
                     HERO_overlap_sample_N=hero.get('overlap_sample_N',0),
                     HERO_quality_pass_native_N=hero.get('quality_pass_native_N',0),
                     HERO_source_conflicts_N=len(hero.get('source_conflicts',[])),
                     FCL_status=fcl_by_index[index]['status'] if arm=='B0' else
                                (candidate or {}).get('FCL',{}).get('status','NOT_EVALUABLE'),
                     projection_calls_N=result.get('projection_calls_N',0),
                     Boolean_calls_N=result.get('Boolean_calls_N',0),
                     growth_elapsed_seconds=result['elapsed_seconds'],
                     upstream_P1_replay_seconds=replay_time.get((group,conf),0.),
                     FIT_P1_native_IoU=role_mean(fit['P1_NATIVE']['frames'],'FIT','IoU'),
                     FIT_P2_native_IoU=role_mean(fit['arms'][arm]['P2_NATIVE']['frames'],'FIT','IoU'),
                     HOLDOUT_P1_native_IoU=role_mean(fit['P1_NATIVE']['frames'],'HOLDOUT','IoU'),
                     HOLDOUT_P2_native_IoU=role_mean(fit['arms'][arm]['P2_NATIVE']['frames'],'HOLDOUT','IoU'),
                     GT_status=gt['status'],P1_GT_independent_mean_mm=p1_gt['mean_mm'],
                     P2_GT_independent_mean_mm=score['mean_mm'],
                     P2_GT_independent_P95_mm=score['p95_mm'],
                     P2_GT_independent_coverage_0p5=score['coverage_0p5'],
                     P2_GT_fixed_P0_mean_mm=fixed['mean_mm'],
                     P2_GT_fixed_P0_P95_mm=fixed['p95_mm'],
                     P2_GT_fixed_P0_coverage_0p5=fixed['coverage_0p5'],
                     volume_status='NOT_EVALUABLE_CAP_SEMANTICS',
                     failure_reasons=(candidate or {}).get('reasons',[]))
            results.append(row)
            report_rows.append((str(index),group.replace('GP_',''),conf,arm,result['status'],
                                fmt(row['accepted_exposed_length_mm']),fmt(row['P2_GT_independent_mean_mm']),
                                fmt(row['P2_GT_independent_P95_mm']),fmt(row['HOLDOUT_P2_native_IoU'])))
    csv_file('RESULTS.csv',results);csv_file('DIRECTION_BINS.csv',direction)
    csv_file('HERO_SOURCES.csv',hero_sources)
    status_counts={arm:sum(row['arm']==arm and row['accepted'] for row in results) for arm in ('B0','B1','B2')}
    aggregate=[]
    for arm in ('B0','B1','B2'):
        n_mean,m_mean=group_medians(results,arm,'P2_GT_independent_mean_mm')
        n_p95,m_p95=group_medians(results,arm,'P2_GT_independent_P95_mm')
        n_len,m_len=group_medians(results,arm,'accepted_exposed_length_mm')
        aggregate.append((arm,status_counts[arm],n_len,fmt(m_len),n_mean,fmt(m_mean),fmt(m_p95)))
    p1_count=len({row['group'] for row in results if row['GT_status']=='EVALUATED_ALIGNED_SHAPE'})
    report='''# TASK-V6-R1-MULTIVIEW-ELLIPTICAL-GROWTH-012 技术报告

预测已在读取 HOLDOUT 和原始 Blender GT 前冻结。固定分母为 8 个物理息肉、11 个配置；004/005 属同一物理息肉，不重复算独立样本。三臂在每配置使用相同 P1、相机与 FIT。Ip12 的 004/005 均为 VIDEO_LOCAL，分别拟合。

## 来源与方法

RAW→003 P0→008 P1→012；五项缺失 008 P1 的配置独立补跑同一 008 MAIN，并核验代码 key、003 输入与 SCREEN。003 CAD flag 只作记录，以共同 SCREEN 的严重结果决定硬停。B0 使用原 011 算法；前四项复用冻结 011 预测，新项从其新 P1 运行相同代码。B1 在空间覆盖根上以真实缺口横向宽度和公制局部 Jacobian 生成细/宽椭圆初值，逐项叠加轴方向、弯曲、长度和根/中/末双半轴。B2 用 007 质量合格 native HERO 像素在新可见面重叠处提供来源均衡的相对深度斜率软证据；缺席和来源冲突显式记录。实际网格由历史 BSplineSweep.generate/body 生成。A 至多 24、B 加 A 至多 96 个 128px 候选，最终至多两项经原生 FIT、物理、Ring、自交、FCL 门；每 FIT 视频生长预算 1200 s。

SDF 首次出界弧长是外露长度。GT 仅用于冻结后固定尺度形状评价：独立 SE(3) 与固定 P0 SE(3) 都已计算；部署位姿未知，体积因 cap 语义标为 NOT_EVALUABLE。Ip20、Ip8.8、Ip5.6 若无核验原始三维模型保持 NO_VERIFIED_3D_GT。完整每方向 FN/FP、HERO 来源、源哈希、失败原因与预算见 CSV 与 JSON 收据。

## 配对结果

'''
    report+=md(['臂','接受配置/11','有接受外露的物理组','外露中位 mm','有 GT 物理组','独立对齐均值中位 mm','P95 中位 mm'],aggregate)+'\n'
    report+='GT 行以每物理组先平均配置、再取组中位数；仅 '+str(p1_count)+' 个有核验 GT 的物理组进入 GT 聚合。接受外露中位数也先按物理组聚合。绝不以这组中位数代替逐配置配对结果。\n\n'
    report+=md(['序号','组','配置','臂','状态','接受外露 mm','独立 GT 均值 mm','独立 GT P95 mm','HOLDOUT IoU'],report_rows)+'\n'
    paired={(row['index'],row['arm']):row for row in results}
    comparisons=[]
    for arm in ('B1','B2'):
        jointly=[(paired[(i,'B0')],paired[(i,arm)]) for i in range(11)
                 if paired[(i,'B0')]['accepted'] and paired[(i,arm)]['accepted']]
        longer=sum(new['accepted_exposed_length_mm']>base['accepted_exposed_length_mm']
                   for base,new in jointly)
        evaluable=[paired[(i,arm)] for i in range(11)
                   if math.isfinite(paired[(i,arm)]['P1_GT_independent_mean_mm'])]
        better_mean=sum(row['P2_GT_independent_mean_mm']<row['P1_GT_independent_mean_mm']
                        for row in evaluable)
        better_p95=sum(row['P2_GT_independent_P95_mm']<
                        paired[(row['index'],'B0')]['P2_GT_independent_P95_mm']
                        for row in evaluable)
        comparisons.append((arm,len(jointly),longer,len(evaluable),better_mean,better_p95))
    report+='## 是否更长且更接近原始形状\n\n'
    report+=md(['臂','与 B0 同时接受配置','其中外露更长','有 GT 配置','独立均值优于 P1','独立 P95 优于 B0'],comparisons)+'\n'
    report+='长度比较只在两臂都通过最终门且 SDF 外露可评价的配对配置上进行；无接受生长不记作零长度。形状比较为冻结后独立对齐，P95 与均值须分别查看，不能以轮廓增益推定原始形状改善。B2 无可信局部梯度时精确复用 B1；这类配置不能归因为 HERO 的收益。\n\n'
    report+='''## 评价与限制

- 每配置的 P1→P2 独立/固定 P0 均值、P95、0.5 mm 覆盖和原生 FIT/HOLDOUT 指标在 `evidence/RESULTS.csv`；B0/B1/B2 按相同 P1 配对。
- 每方向箱净增益、FN 恢复、FP 增加与新面补缺在 `evidence/DIRECTION_BINS.csv`；HERO 有效独立来源、范围、冲突在 `evidence/HERO_SOURCES.csv` 与逐候选 JSON。
- `evidence/B0_FCL_AUDIT.json` 保存 B0 的 Ring/FCL 变化；B1/B2 的最终候选 FCL 在各 `GROWTH.json`。未接受候选保留 PROVISIONAL，P2 保持 P1。
- 预测冻结清单 `PREDICTION_FREEZE.json` 包含源、代码、P1/P2、投影和物理收据的哈希；原始 008、011 冻结资产只读。所有 GT 指标仅为形状对齐，不证明部署位姿精度。
'''
    (T12/'TECHNICAL_REPORT.md').write_text(report,encoding='utf-8')
    save=T12/'evidence/SUMMARY.json'
    save.write_text(json.dumps(dict(configurations_N=11,physical_groups_N=8,
                                    GT_physical_groups_N=p1_count,accepted_by_arm=status_counts,
                                    aggregate=aggregate,prediction_freeze_sha256=freeze_hash),
                               ensure_ascii=False,indent=2)+'\n')
    return results


if __name__=='__main__':build()
