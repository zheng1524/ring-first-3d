"""Corrected independent-HERO results, with unchanged cohort denominators."""
import html
from collections import Counter
from parity_common import TASK,OLD,read,save,sha
from render import table,summaries

def fmt(x):return 'NA' if x is None else f'{x:.4f}' if isinstance(x,float) else str(x)
def mdtable(headers,rows):return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']+['| '+' | '.join(map(fmt,r))+' |' for r in rows])
def main():
    pairs=read(TASK/'provenance/PAIRS.json');rows=read(TASK/'metrics/PAIR_METRICS.json');diffs=read(TASK/'metrics/DIFFERENCES.json')
    groups=read(OLD/'provenance/GROUPS.json');graphs=read(OLD/'metrics/GRAPH_RESULTS.json');maximum=read(TASK/'metrics/MAXIMA.json')
    summaries.validate_pair_rows(pairs,rows)
    gs=summaries.group_summary(groups,pairs,rows,diffs,graphs);rank=summaries.group_ranking(gs,pairs,rows,diffs)
    agg=summaries.aggregate(groups,pairs,rows,gs,diffs);table('GROUP_SUMMARY',gs);table('GROUP_RANKING',rank);save(TASK/'metrics/AGGREGATE.json',agg)
    cohorts={}
    for name,fn in [('全部',lambda p:True),('新增采集组',lambda p:p['new_group']),('旧五组新增B',lambda p:p['old_group'] and not p['historical_pair']),('同视频',lambda p:not p['cross_video']),('跨视频',lambda p:p['cross_video']),('独立B',lambda p:p['independent_B']),('父帧完全分离',lambda p:p['parent_disjoint'] is True)]:
        cohorts[name]=summaries.cohort_summary([p for p in pairs if fn(p)],rows,diffs)
    save(TASK/'metrics/COHORTS.json',cohorts)
    success={r['pair_id'] for r in rows if r['method']=='SIFT' and r['render_status']=='SUCCESS'}&{r['pair_id'] for r in rows if r['method']=='Ring_first' and r['render_status']=='SUCCESS'}
    old=read(OLD/'metrics/PAIR_METRICS.json');no=read(TASK/'metrics/NO_CAD_SENSITIVITY.json');change=[]
    no_rank=sorted([d for d in read(TASK/'metrics/NO_CAD_DIFFERENCES.json') if d['D_image'] is not None],key=lambda d:(-d['D_image'],d['pair_id']))
    table('NO_CAD_RANKING',no_rank)
    save(TASK/'metrics/NO_CAD_MAXIMUM.json',dict(sample_count=len(no_rank),maximum=no_rank[0] if no_rank else None))
    for label,data in [('002固定Ring曲面、无CAD',old),('003独立曲面、无CAD敏感性',no),('003独立曲面、主线CAD主结果',rows)]:
        for method in ['Ring_first','SIFT']:
            selected=[r for r in data if r['pair_id'] in success and r['method']==method]
            change.append(dict(setting=label,method=method,paired_denominator=len(selected),IoU_mean=summaries.mean([r['IoU'] for r in selected]),coverage_mean=summaries.mean([r['target_coverage'] for r in selected])))
    table('PAIRED_OLD_NEW',change)
    hero=read(TASK/'metrics/HERO_RESULTS.json');freeze=read(TASK/'provenance/INPUT_FREEZE.json');new=cohorts['新增采集组'];top=[r for r in rank if r['cross_joint_render_pairs']>0][:3]
    by={(r['pair_id'],r['method']):r for r in rows};maxpair=maximum['overall']['maximum'];pid=maxpair['pair_id'] if maxpair else None
    text=['# TASK-AB-RING-SIFT-PARITY-003 修正报告','',
        '## 新结果',
        f"- 真正新增34组、{new['denominator']}对：Ring冻结公制位姿 {new['methods']['Ring_first']['metric_pose']} 对，主线曲面渲染 {new['methods']['Ring_first']['render']} 对；SIFT公制位姿 {new['methods']['SIFT']['metric_pose']} 对，独立HERO后渲染 {new['methods']['SIFT']['render']} 对。",
        '- 跨视频独立曲面共同渲染前三：'+ '；'.join(f"{r['group']} {r['cross_joint_render_pairs']}/{r['cross_denominator']}" for r in top)+'。',
        f"- 最大分歧：`{pid}`，D_image={fmt(maxpair['D_image']) if maxpair else 'NA'}；真实B IoU：Ring={fmt(by[pid,'Ring_first']['IoU']) if pid else 'NA'}，SIFT={fmt(by[pid,'SIFT']['IoU']) if pid else 'NA'}。",
        '', '## 修正内容与复用边界',
        'Ring结果直接读取冻结R1/M4主线，不重新推理。取消旧五例单独读取带轴向修正展示曲面的分支。SIFT不再共享Ring深度、网格或可信面片，而用自己的相机重新调用原HERO入口；两法各自的曲面可有不同深度、顶点及可信面片数量。',
        '复用原run_mvs005_supported.main、官方loader和相同权重；fp16、refine1、fast_cost_volume=False、K主点+0.5、mm到m均不变。原生352行深度按主线线性映射回360行，调用原v6_common.depth_mesh，再调用R1快照mapped_input_for_source和classify_native，取原F[state==0]。纹理取HERO参考帧A的真实RGB，B图仅在预测保存后评分；不借用Ring曲面的纹理采样位置。',
        '主结果恢复原renderer的CAD首次命中规则。两法使用同一冻结世界CAD，仅相机不同；不再将B CAD反变换到B相机后贴回每个方法。跨视频CAD在M4冻结共同坐标中转换，是显式共同几何先验。无CAD结果单独作为敏感性，不能称为完整主线。',
        '保持002原2698配对、62个A、原四帧支持身份、SIFT图和接受门限。相机仍是上一轮冻结SIFT解；它和Ring解算法不同是保留的相机路线差异。每对一个A侧基线尺度与一次全图A坐标规约，无逐视频定尺度、B位姿校正或ICP。',
        '', '## 主线复现与HERO新执行',
        f"预冻结 {freeze['unique_HERO_jobs']} 个独立HERO元组，对应 {freeze['eligible_pairs']}/2698 对；662对原SIFT公制位姿中其余48对原支持相机未通过，保留NOT_EVALUABLE，不重选支持。执行结果：{dict(Counter(r['status'] for r in hero))}。",
        'Ring元组只作适配器smoke：新推理native深度逐元素exact，raw mesh拓扑和float32顶点exact，Trusted原面片编号exact；正式Ring仍读取旧冻结产物。见[smoke](metrics/HERO_SMOKE.json)、[HERO逐任务](metrics/HERO_RESULTS.json)、[输入冻结](provenance/INPUT_FREEZE.json)。',
        '', '## 完整分母与阶段',
        mdtable(['子集','配对分母','Ring公制','SIFT公制','Ring渲染','SIFT独立曲面渲染','共同渲染','D可评'],[[n,c['denominator'],c['methods']['Ring_first']['metric_pose'],c['methods']['SIFT']['metric_pose'],c['methods']['Ring_first']['render'],c['methods']['SIFT']['render'],c['joint_render'],c['D_evaluable']] for n,c in cohorts.items()]),
        '', '全部39组、79去重视频；无合格A的4组继续留在组覆盖分母，35个有A组用于组内比例平均。帧对不是独立实物，26个命名物理设计不代表26个已核实独立样本。Ring为历史可用，Q1严格子集与主可用性分开；BA达预算不等于收敛。失败原因保留在[逐对指标](metrics/PAIR_METRICS.csv)和[组汇总](metrics/GROUP_SUMMARY.csv)。',
        '', mdtable(['方法','39组至少1渲染','跨视频组/39','有A组等权渲染率'],[[m,agg['group_coverage'][m]['any_render_groups'],f"{agg['group_coverage'][m]['cross_render_groups']}/39",summaries.mean([g[m+'_render_fraction'] for g in gs if g['pair_denominator']])] for m in ['Ring_first','SIFT']]),
        '', '## 独立B主分析：相同配对与公共像素',
        mdtable(['指标','共同分母','Ring均值','SIFT均值','Ring较优','SIFT较优','相同','缺失'],[[k,v['paired_denominator'],v['Ring_first_mean'],v['SIFT_mean'],v['Ring_first_wins'],v['SIFT_wins'],v['ties'],v['missing_joint_pairs']] for k,v in cohorts['独立B']['true_B']['metrics'].items()]),
        '', '## 与上轮在同一批成功帧对上的比较',
        mdtable(['条件','方法','共同帧对数','IoU均值','覆盖均值'],[[r['setting'],r['method'],r['paired_denominator'],r['IoU_mean'],r['coverage_mean']] for r in change]),
        '', '这张表将独立曲面变化和恢复CAD规则分开显示；旧五例还取消了非R1的轴向展示修正。不能把所有数值变化都归因于SIFT定位本身。']
    if pid:
        text+=['','## 最大分歧与可视化',f"A={maxpair['A_video']}/{maxpair['A_raw']} → B={maxpair['B_video']}/{maxpair['B_raw']}。B未进入A父帧={maxpair['independent_B']}；A/B父帧完全分离={maxpair['parent_disjoint']}；U/I={maxpair['union_pixels']}/{maxpair['intersection_pixels']}；轮廓/纹理贡献={fmt(maxpair['contour_contribution'])}/{fmt(maxpair['texture_contribution'])}。",
            mdtable(['方法','预测像素','交集/目标像素','IoU','越界','本法交集RGB MAE','两法公共RGB MAE'],[[m,by[pid,m]['prediction_valid_pixels'],f"{by[pid,m]['common_pixels']}/{by[pid,m]['target_Polyp_pixels']}",by[pid,m]['IoU'],by[pid,m]['predicted_outside_target_pixels'],by[pid,m]['RGB_MAE_0_255'],by[pid,m]['shared_B_RGB_MAE_0_255']] for m in ['Ring_first','SIFT']])]
    images=[]
    if (TASK/'metrics/FIGURE_INDEX.json').exists():
        for image in read(TASK/'metrics/FIGURE_INDEX.json'):
            text+=['',f"[{image['method']}完整六宫格：{image['pair_id']}]({image['figure']})"]
            images.append((image['method']+' | '+image['pair_id'],image['figure']))
    for name,entry in maximum.items():
        p=entry['maximum'];text+=['',f"{name}：样本{entry['sample_count']}；最大 `{p['pair_id'] if p else 'NA'}`；D={fmt(p['D_image']) if p else 'NA'}。"]
    text+=['','主排名包含恢复的主线CAD可见性影响，不能将名次变化仅归因于HERO或相机。002的原D定义对应无CAD敏感性，本次也单独完整计算。']
    if no_rank:text+=['',f"无CAD敏感性最大（{len(no_rank)}对）：`{no_rank[0]['pair_id']}`，D={fmt(no_rank[0]['D_image'])}；见[无CAD完整排名](metrics/NO_CAD_RANKING.csv)。"]
    text+=['','[全部D排名](metrics/D_IMAGE_RANKING.csv) · [Top10](metrics/TOP10.csv) · [形状排名](metrics/SHAPE_RANKING.csv) · [全部39组跨视频排名](metrics/GROUP_RANKING.csv)','', '## 配准与限制']
    reg=TASK/'metrics/REGISTRATION_FIGURES.json'
    if reg.exists():
        for r in read(reg):
            path=r.get('figure')
            if path:
                counts=r['source_counts'];numerator=sum(x['eligible'] for x in counts.values());denominator=sum(x['total'] for x in counts.values())
                failures=Counter(s['reason'] for s in r['source_audit'] if s.get('reason'))
                text+=['',f"[{r['group']}：各自独立曲面的配准与剖面]({path})。共同来源身份 {numerator}/{denominator}，但几何分别由各自HERO生成；同一个A局部Y={r['section_y_mm']:.4f} mm剖面。排除原因：{dict(failures)}。"]
                images.append((r['group'],path))
    text+=['','SIFT使用独立HERO深度和主线清理，但尺度仍借用A侧冻结基线，CAD及原样本/支持选择带有Ring先验。没有未参与求解的独立真实3D位姿/形状或非环组织标注，故只能报告条件重建/投影和跨视图一致性。没有训练、GT调参、ICP兜底或删除失败样本。',
        '', '## 运行与交付',f"工作区 `{TASK.parents[1]}`；分支 `exp/AB-RING-SIFT-PARITY-003`。单命令：`bash experiments/TASK-AB-RING-SIFT-PARITY-003/run.sh all`。最终commit与远端验证在交付回执记录。",
        '', '[原实验报告](../TASK-AB-RING-SIFT-EXPAND-002/TECHNICAL_REPORT.md) · [本地图表总览](index.html)']
    (TASK/'TECHNICAL_REPORT.md').write_text(__import__('re').sub(r'(?m)^(#{1,3} .+)\n(?!\n)',r'\1\n\n','\n'.join(text)+'\n'))
    cards=''.join(f'<h2>{html.escape(label)}</h2><a href="{path}"><img src="{path}" style="width:100%"></a>' for label,path in images)
    (TASK/'index.html').write_text('<!doctype html><meta charset="utf-8"><title>Ring frozen / SIFT independent HERO</title><body style="max-width:1600px;margin:32px auto;font:18px sans-serif"><h1>冻结Ring主线 / SIFT独立HERO修正结果</h1><p><a href="TECHNICAL_REPORT.md">中文报告</a>；所有深度与曲面来源分别审计，灰色为未知。</p>'+cards+'</body>')
    save(TASK/'metrics/REPORT_COMPLETE.json',dict(report_sha256=sha(TASK/'TECHNICAL_REPORT.md'),group_count=len(gs),pair_rows=len(rows),group_ranking_sha256=sha(TASK/'metrics/GROUP_RANKING.json')))
    print('REPORT',len(gs),'GROUPS',len(rows),'METHOD ROWS',flush=True)

if __name__=='__main__':main()
