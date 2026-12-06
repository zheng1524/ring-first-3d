"""Generate Chinese result report and offline figure index from measured tables."""
import html
import json
from pathlib import Path

TASK=Path(__file__).resolve().parents[1]
read=lambda name:json.loads((TASK/name).read_text())

def fmt(x,n=2):return 'NA' if x is None else f'{x:.{n}f}'
def pct(x):return 'NA' if x is None else f'{100*x:.2f}%'
def table(headers,rows):
    return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']+['| '+' | '.join(map(str,row))+' |' for row in rows])

def main():
    config=read('config.json');cases=config['cases'];rows=read('metrics/ALL_METHODS.json')
    by={(r['case'],r['method']):r for r in rows};depth={r['case']:r for r in read('metrics/DEPTH_CHECKS.json')}
    pose={c:read('local_results/poses/'+c+'/RESULT.json') for c in cases}
    inputs=read('provenance/FROZEN_INPUTS.json');frozen={x['case']:x for x in inputs['cases']}
    lines=['# TASK-AB-RING-HERO-001｜五对冻结帧 Ring/SIFT 与 HERO/平面对照',
    '\n日期：2026-12-06。工作区 `/home/liu/ring_first_3d_ab_ring_hero_001`；分支 `exp/AB-RING-HERO-001`；起始提交 `a105ccc36d05dff40ae41cffe93645027b63f474`。原工作区、DXY 和历史缓存只读；共享 Git 对象的独立稀疏 clone，新增数据全部在本任务目录。',
    '\n## 直接回答',
    '\n- **哪条能解？** 冻结 Ring-first 位姿五例可用；新跑 RGB-only 多视图 SIFT 只有 Ip20、Ip56 通过 A/B 与固定 A 侧尺度锚点的统一门限，公制成功 **2/5**。二维 SIFT 单应 **1/5** 通过。失败保留 NA，不用零误差代替。',
    '- **哪条投得准？** 在唯一可比较的二维 Ip20，Ring 单应覆盖率/IoU 高于 SIFT；共同像素 RGB MAE 略差。1B 两个公制成功例，Ring 的覆盖率/IoU 均较高；Ip20 的 RGB 误差也较低，Ip56 则 SIFT 的 RGB 误差更低。不能概括为所有指标都优胜。',
    '- **HERO 的局部起伏有贡献吗？** 以共同 A 支持域为主，HERO 对平移平面的覆盖率在 3/5 例提高、2/5 降低；IoU 在 4/5 提高，Is48 降低。共享 B 像素 MAE 仅 2/5 改善。整体高度与局部起伏的作用均依病例和指标变化。',
    '- **Is48 能否对齐？** 冻结 Ring 配准可用于投影，但两曲面剖面仍有错层。SIFT 外观匹配图连通不等于几何成功：44 个原帧、64 条原跨视频候选边、109 个 F 内点；最终 16/44 相机注册、8/44 通过门限，指定 A/B 均未注册，因此无合格跨视频位姿、无共同放置和公制评分。',
    '- **仍无法辨别什么？** 无经核验且未用于求解的独立非环对应点，无独立目标深度/部署位姿 GT。这里只评价既有五个展示病例的条件投影与表面一致性，不能推断总体显著性、独立三维精度或纯 SIFT 端到端重建。',
    '\n## 冻结身份与复现',
    '\n实际依赖：R1 `29874fe61f59c429fb83d2377ab707c847992ef8`；M4 `80d00ad3530abfd782e27a2c1981a272bf9739e`；BASE-FIRST `01561e9144447205ae9598b61733146006326ed6`；发布入口 DXY `e42c759caa9296485d1b2e47406f1fcf02bade26`。复用原加载器、原可信面和原始顶点编号、原渲染及评分函数。模型权重、帧清单、清理阈值、HERO 深度未调整。',
    '\n[冻结输入清单](provenance/FROZEN_INPUTS.json) 包含原视频/图片/Mask 的 SHA-256、原帧号、父帧、K、c2w、坐标约定、A/B CAD、可信面/顶点索引；六个实际原视频均重新核验摘要。[历史核对](metrics/HISTORICAL_REPLAY.csv) 包含所有 15 项 A→A、B→B、A→B 的历史与新数值，**全部精确一致**。五张历史六面板均重画；验收使用整数计数与浮点数值，不依赖字体导致的 PNG 字节差异。',
    table(['病例','A → B 原帧','共享父帧','基线 mm','光轴角 °'],[[c,f"{frozen[c]['A']['video'].split('_')[-1]}/{frozen[c]['A']['target_raw']} → {frozen[c]['B']['video'].split('_')[-1]}/{frozen[c]['B']['target_raw']}",', '.join(f'{v.split("_")[-1]}/{i}' for v,i in frozen[c]['shared_parent_frames']) or '无',fmt(by[c,'2_HERO']['camera_baseline_mm']),fmt(by[c,'2_HERO']['optical_axis_angle_deg'])] for c in cases]),
    '\nIp20 的目标 B 本帧 005/703 进入 A 的 HERO 父集。其余共享关系如上；四个同视频对和一个跨视频对分别解释，不能作为五个独立三维精度样本。光轴角是旋转，不能当成平移视差。',
    '\n## 实验 1A｜同两帧、同 A 支持域、同二维映射器',
    '\n原 RGB 输入 SIFT6000、互向 ratio 0.72；RANSAC 3 px，固定种子，至少 8 内点、内点比例 0.15、两侧凸包面积至少 100 px²。SIFT 不接收环/息肉 Mask、CAD 或位姿。两支用同一 A 可信可见像素域与原图双线性纹理，同一逆向映射，无目标 CAD 遮挡；二维结果不画毫米尺。Ring 单应和射线交 A 环平面后投 B 的最大偏差小于 1e-7 px。',
    table(['病例','SIFT 匹配/内点','Ring 交集/B → 覆盖','SIFT 交集/B → 覆盖','Ring / SIFT IoU','共同区 MAE Ring / SIFT'],[[c,f"{read('metrics/homography/'+c+'.json')['matches']}/{read('metrics/homography/'+c+'.json')['inliers']}",f"{by[c,'1A_ring_H']['common_pixels']}/{by[c,'1A_ring_H']['target_Polyp_pixels']} → {pct(by[c,'1A_ring_H']['target_coverage'])}",'NA' if by[c,'1A_SIFT_H']['status']!='SUCCESS' else f"{by[c,'1A_SIFT_H']['common_pixels']}/{by[c,'1A_SIFT_H']['target_Polyp_pixels']} → {pct(by[c,'1A_SIFT_H']['target_coverage'])}",fmt(by[c,'1A_ring_H']['IoU'],4)+' / '+fmt(by[c,'1A_SIFT_H']['IoU'],4),fmt(by[c,'1A_ring_H'].get('shared_RGB_MAE_0_255'))+' / '+fmt(by[c,'1A_SIFT_H'].get('shared_RGB_MAE_0_255'))] for c in cases]),
    '\nIIa14、Is48、Ip62 未通过统一内点/分布门限，Ip56 少于四个匹配；[逐例匹配及原因](metrics/homography/)与真实匹配图保留。单应只支持二维解释，不能声称 6DoF 或三维跨视频配准成功。',
    '\n## 实验 1B｜仅换相对位姿',
    '\n每个同视频病例沿用 R1 的 22 张原定位帧、59 条原候选边；Is48 44 张、182 条边，其中 64 条来自 M4 原有跨视频候选。独立复核 M4 16 个原选帧的 120 个全配对候选，未经过 Ring 角度/距离预筛。原 Ring-first 自身也使用 SIFT，但有环/类别过滤、环初始化、环残差和公制时间先验；RGB-only 去掉这些不适用项，保留固定 K、通用匹配/几何阈值、soft-L1 重投影与 BA 60 次上限。详见 [POSE_NOTES](provenance/POSE_NOTES.md)。',
    '\n尺度锚点统一为 A 视频已选帧中排除目标 B 后的最早/最晚帧；只借用二者一条冻结基线，整个解一次缩放，并固定 A 为原点。无 B 位姿兜底、无 HERO ICP。所有 BA 都达到 60 次上限，优化器 success=false；以下两例是**预算到限、通过独立设置的 RGB 几何门限的估计**，不是已收敛 BA。留出轨迹不参与 seed/PnP/BA，但共享 F-RANSAC 预处理，故不是独立非环标注。',
    table(['病例','注册/验证/尝试相机','尺度锚点原帧','A 基线 mm / 比例 mm每单位','状态'],[[c,f"{pose[c]['frames_registered']}/{pose[c]['frames_validated']}/{pose[c]['frames_attempted']}",str([x['raw_frame'] for x in pose[c]['scale_anchor_frames']]),fmt(pose[c]['frozen_A_baseline_mm'],4)+' / '+fmt(pose[c]['scale_mm_per_unit'],4),pose[c]['reason'] or '借用 A 侧尺度，可评估'] for c in cases]),
    table(['病例','Ring 交集/B → 覆盖','SIFT 交集/B → 覆盖','Ring / SIFT IoU','共享 B 像素','共享区 MAE Ring / SIFT'],[[c,f"{by[c,'1B_Ring_no_CAD']['common_pixels']}/{by[c,'1B_Ring_no_CAD']['target_Polyp_pixels']} → {pct(by[c,'1B_Ring_no_CAD']['target_coverage'])}",'NA' if by[c,'1B_SIFT_A_scale_no_CAD']['status']!='SUCCESS' else f"{by[c,'1B_SIFT_A_scale_no_CAD']['common_pixels']}/{by[c,'1B_SIFT_A_scale_no_CAD']['target_Polyp_pixels']} → {pct(by[c,'1B_SIFT_A_scale_no_CAD']['target_coverage'])}",fmt(by[c,'1B_Ring_no_CAD']['IoU'],4)+' / '+fmt(by[c,'1B_SIFT_A_scale_no_CAD']['IoU'],4),by[c,'1B_SIFT_A_scale_no_CAD'].get('shared_common_pixels','NA'),fmt(by[c,'1B_Ring_no_CAD'].get('shared_RGB_MAE_0_255'))+' / '+fmt(by[c,'1B_SIFT_A_scale_no_CAD'].get('shared_RGB_MAE_0_255'))] for c in cases]),
    '\n两支统一关闭目标 CAD，避免 SIFT 使用历史 B 位姿放置遮挡物。全部五例保留原始无尺度相机、匹配图、内点、分量和失败原因。不同可用病例不能做非配对平均。',
    '\n## 实验 2｜固定相机，只换 A 射线深度',
    '\nA 环平面是 A 视频 LOCAL z=0 经一次冻结变换后的平面，绝不使用 B 视频的平面替代。偏移由 A 有效息肉像素对应 HERO 点到环平面的有符号距离中位数得到，每像素等权；三支共用原连接、纹理、相机与 B 视频 CAD 首交规则。全部条件无非正深度顶点或不可投影三角形。',
    '\n原始浮点三角形的射线栅格化在 A 中出现边界支持差异。保留原始行，同时以三者共同 A 像素域补充配对：每个 B 首交点投回 A，并按最近整数像素检查同一个共同域。不会改变原 B Mask 分母。以下主表使用该共同 A 域；原始 HERO 行能精确返回历史结果。',
    table(['病例','偏移 mm','原 HERO A像素 / 共同A像素','环 / 平移 / HERO 覆盖','环 / 平移 / HERO IoU'],[[c,fmt(depth[c]['median_offset_mm'],4),f"{depth[c]['A_support_pixels']['2_HERO']} / {depth[c]['common_A_pixels']}",' / '.join(pct(by[c,m+'_common_A']['target_coverage']) for m in ['2_ring_plane','2_shifted_plane','2_HERO']),' / '.join(fmt(by[c,m+'_common_A']['IoU'],4) for m in ['2_ring_plane','2_shifted_plane','2_HERO'])] for c in cases]),
    table(['病例','整体偏移 Δ覆盖百分点','局部起伏 Δ覆盖百分点','局部起伏 ΔIoU','三者共享 B像素','共享 MAE 环 / 平移 / HERO'],[[c,fmt(100*(by[c,'2_shifted_plane_common_A']['target_coverage']-by[c,'2_ring_plane_common_A']['target_coverage'])),fmt(100*(by[c,'2_HERO_common_A']['target_coverage']-by[c,'2_shifted_plane_common_A']['target_coverage'])),fmt(by[c,'2_HERO_common_A']['IoU']-by[c,'2_shifted_plane_common_A']['IoU'],4),by[c,'2_HERO_common_A']['shared_common_pixels'],' / '.join(fmt(by[c,m+'_common_A']['shared_RGB_MAE_0_255']) for m in ['2_ring_plane','2_shifted_plane','2_HERO'])] for c in cases]),
    '\n同视频四对：HERO 对平移平面的 IoU 四例均提高，覆盖率三例提高；Ip56 的覆盖下降但越界显著减少，不能只看覆盖率。跨视频 Is48：平移平面的覆盖率与 IoU 均优于 HERO，环平面的共享 RGB MAE 最低，未观察到 HERO 局部起伏的优势。RGB 本身受纹理、照明、反光影响，不能替代几何精度。',
    '\n## Is48 局部源与同剖面',
    '\n从各视频原 LOCAL 网格取同一批原始顶点和可信面，调用冻结 `apply_axial` 加回历史偏移，以该视频 native 相机转成相机局部坐标。COMMON 变换只用于验证恢复误差（小于 3e-14 mm），不进入 SIFT 共同放置。历史偏移本身仍来自 Ring 条件，不是纯 RGB 重建。两支固定同视角、同一 A-camera Y 剖面、同范围和等比例坐标；SIFT 不合格栏保留 NA。',
    '\n![Is48 同视角与同位置剖面](figures/Is48_R5/CROSS_VIDEO_SECTION.png)',
    '\n## 全部原始计数与图索引',
    '\n[50 行逐病例逐条件 CSV](metrics/ALL_METHODS.csv) · [JSON](metrics/ALL_METHODS.json) · [原始/共同 A 配对差值](metrics/PAIRED_DELTAS.csv) · [位姿配对差值](metrics/POSE_DELTAS.csv)。表中均含成功/失败、目标/预测/交集/漏投/越界、覆盖率、越界率、IoU、各自与共享像素 MAE。预测先保存到 `local_results/predictions/`，再用 B Mask 评分；置换 B Mask 后重算三种深度的预测支持哈希不变。',
    table(['病例','原始/共同A六面板并排预览','位姿对照预览','匹配诊断'],[[c,f'[预览](figures/{c}/ALL_CONDITIONS_PREVIEW.png)',f'[位姿](figures/{c}/POSE_COMPARISON_PREVIEW.png)',f'[2D](figures/{c}/1A_SIFT_matches.png) / [多视图](local_results/poses/{c}/MATCH_DIAGNOSTIC.png)'] for c in cases]),
    '\n各独立六面板在 `figures/<case>/<method>.png`；本机另留无缩放宽幅 `ALL_CONDITIONS.png` 和 `POSE_COMPARISON.png`。发布包含全部单条件六面板与五例预览，宽幅重复拼图只留本机。灰色为 A 不支持，绿/黄/红为交集/漏投/越界，误差范围固定 0–80；公制条件有 5 mm 尺，二维单应没有。历史六面板保留原背景；对照六面板不加显示背景，B Mask 不裁剪预测。',
    '\n## 一键复现、验证与改动范围',
    '\n```bash\ncd /home/liu/ring_first_3d_ab_ring_hero_001\nbash experiments/TASK-AB-RING-HERO-001/run.sh all\nbash experiments/TASK-AB-RING-HERO-001/run.sh test\n```',
    '\n另支持 `replay / controls / poses / pose_render / audit`。依赖原机器只读缓存；未发布视频、权重、虚拟环境或原点云。Python 可通过 `AB_HERO_PYTHON` 指定。`MPLCONFIGDIR`、`TMPDIR` 与测试缓存均位于新工作区，关闭 `.pyc` 写入。',
    '\n**原主线函数改动为零。** 新增边界函数：`adapters.intersect_plane/plane_homography/warp_prediction`；`run.freeze/controls` 编排；`sift_pose.inventory/matching/training_seed/reconstruct/metric_scale`；`pose_render.local_surfaces/cross_figure`。渲染和评分仍调用原 `render/evaluate`，六面板复用原 `figure` 后仅调整方法说明。',
    '\n[最终审计](metrics/AUDIT.json) 重新检查计数恒等式、预测哈希、全部成功行评分与失败行齐全性、共同A差值及图。测试 7 项通过。独立复核发现并修复共同 A 图/差值遗漏和审计提前通过问题；开发期 seed 使用留出轨迹的问题已修复、全五例重跑，旧开发输出仅留本机并明确排除。',
    '\n任务完成意味着实验、失败证据与交接完成，不表示新方法或冻结主线已获 PM 科学验收。上传状态与提交 SHA 以实际 Git 交接回执为准。']
    (TASK/'TECHNICAL_REPORT.md').write_text('\n\n'.join(lines)+'\n')
    cards=[]
    for c in cases:
        images=''.join(f'<figure><figcaption>{html.escape(m)}</figcaption><a href="figures/{c}/{m}.png"><img loading="lazy" src="figures/{c}/{m}.png"></a></figure>' for m in ['historical','1A_ring_H','1A_SIFT_H','2_ring_plane','2_shifted_plane','2_HERO','2_ring_plane_common_A','2_shifted_plane_common_A','2_HERO_common_A','1B_Ring_no_CAD','1B_SIFT_A_scale_no_CAD'])
        cards.append(f'<section><h2>{c}</h2>{images}</section>')
    (TASK/'index.html').write_text('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>五对冻结帧 Ring/HERO 对照</title><style>body{font:16px system-ui;margin:2rem;max-width:1500px}img{width:100%}figure{margin:1rem 0}section{border-top:1px solid #bbb}a{color:#1466a0}</style><h1>五对冻结帧 Ring/HERO 对照</h1><p>15/15 历史核对一致；SIFT 单应 1/5，借用 A 侧尺度的 SIFT 位姿 2/5 可评估。HERO 对平移平面并非所有病例/指标更好。GT 未使用，无独立三维精度结论。</p><p><a href="TECHNICAL_REPORT.md">中文技术报告</a> · <a href="metrics/ALL_METHODS.csv">全部逐对指标</a></p>'+''.join(cards)+'<h2>Is48 同位置剖面</h2><img src="figures/Is48_R5/CROSS_VIDEO_SECTION.png"></html>')
    print('REPORT_WRITTEN',TASK/'TECHNICAL_REPORT.md')

if __name__=='__main__':main()
