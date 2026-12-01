"""Generate a review index and numerical tables from already-frozen/evaluated outputs."""
from solid019 import *
import argparse

def mdtable(headers,rows):
 return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']+['| '+' | '.join(map(str,row))+' |' for row in rows])+'\n'
def main(run,dest):
 S=read(run/'SUMMARY.json');freeze=read(run/'PREDICTION_FREEZE.json');cfg=read(run/'CONFIG.json');parts=[]
 parts.append('''# TASK-019 四例冻结 HERO 曲面实体拟合报告

四例试验已执行；正式预测均保留仅主体。四例均有闭合、单连通、朝向一致且非零体积的平面截底实体，但本轮**不通过全量扩展**：三例基底证据弱，Ip20 明显膨胀，所有尝试的连接都没有通过几何有效性检查。漂亮的闭合图不代表形状、覆盖或部署位姿正确。

本轮 4 枚物理息肉 / 4 配置 / 8 份 HERO 来源，56 FIT 帧、14 真正留出帧。预测可用 4/4，GT 形状可评价 4/4，GT 整体体积可评价 0/4。六个展示方向不计观测数。未启动全量，也未据缓存或 GT 可用性删减任何这四例。

## 四例审阅入口
''')
 conclusions=['低起伏主体包住大部分输入；GT 仍有明显未解释表面。','错层下有增厚，留出覆盖下降；采用弱基底回退。','头部外伸尚未解释；管体自交，GT 外伸缺失。','主体过厚、背景越界大，分离片仍在外；并集候选自交。']
 parts.append(mdtable(['病例','配置 / FIT–留出','图与真实网格','判断'],[[s['case'],f"{c['configuration']} / {s['FIT_N']}–{s['HOLDOUT_N']}",f"[六视图](run/{s['case']}/figures/SIX_VIEW_COMPARISON.png) · [真实剖面](run/{s['case']}/figures/SECTION.png) · [留出实拍](run/{s['case']}/figures/HELDOUT_RGB.png) · [最终 PLY](run/{s['case']}/delivery/final_solid.ply)",v] for s,c,v in zip(S,cfg['cases'],conclusions)]))
 parts.append('''完整小包见 `delivery/TASK-019_RESULTS.zip`；解压后打开 `INDEX.html` 可本地浏览四例图片和网格链接。每例还交付 `delivery/frozen_surface.ply`、`body_only.ply`、`gt_aligned.ply`、`SOURCE_MAPPING.npz`，失败管体/并集独立保留。正式 final 与 body 完全相同，不把失败并集冒充最终结果。

## 冻结与来源审计

从 TASK-018 的 `STITCH_FIRST_surface.npz` 逐点减去 `ESTIMATES.json` 的唯一公共平移一次。A 原位置、003 校正、B 相对轴向增量、原面/顶点 ID 均保留；逐点加回与原网格核对，最大恢复误差不超过 8.89e−16 mm。前三例用原批准 004 锚定系，Ip20 保留 005 VIDEO_LOCAL。来源原帧为 Is 005/507→004/378，IIa 005/0→005/452，Ip103 005/723→004/1015，Ip20 005/94→005/703。完整父帧、来源身份和增量见 [来源表](run/SOURCES.csv)、逐例 INPUT.json、A/B_SOURCE.json 与 SOURCE_MAPPING.npz。

本轮止于 A+B 粗试验；可选 C/D 未加入，未声称已经穷尽所有补充视角。8 个选源原帧均为运行 DXY 算法的帧，真正 DXY 冻结原帧为 0；逐帧标志已与 FRAMES.json 核对。所有选源父帧与留出交集为空。历史 018 在配对稳定区域选择时用过旧 P1，这项历史依赖保留；019 的主体初始化、损失、位姿及模型选择均不加载 P0/P1。

FIT 阶段用文件访问审计钩子禁止原留出 RGB/Mask/curves、GT、旧 P0/P1、BODY_FIRST 和 postfreeze 数据。源码单元检查包含实际拒读测试。先运行统一输入恢复、主体、连接，再冻结全部预测及代码哈希；之后才解码留出和打开 GT。没有用 GT 定柄、定基底、改阈值或选择预测。
''')
 parts.append(f"预测冻结代码提交：`{freeze['code_commit']}`；冻结时间 `{freeze['UTC']}`。冻结 {len(freeze['files'])} 个文件和 {len(freeze['code'])} 个核心源码；后续评价/图/交付脚本单独保存。基准提交 `227a4c3dbe7c753466ab9851993b0c177e8c3c67`。最终交付代码提交见 `delivery/PACKAGE_MANIFEST.json`，分支为 `exp/TASK-019-FROZEN-HERO-SOLID-FIT`。\n")
 parts.append('''## 所有病例共用的粗拟合规则

现有几何内核的组合和版本哈希见 [组合清单](ROUTE_COMPOSITION.md) 与 [KERNELS.json](run/KERNELS.json)。复用旧椭球解码、平面 RANSAC/截底封盖、B-spline/RMF 扫掠、Blender EXACT 实体并集、GT 表面采样/固定尺度刚体评价，以及 018 六视图渲染器；没有重新实现已有阶段。适配层仅负责 019 的冻结输入、统一 FIT 目标与选择、审计和图表。

从原面面积均匀抽样 4800 点，36 邻点二次局部曲面估计曲率，相机侧确定朝外符号。凸曲率种子阈值 0.025/mm；按邻域一致性传播。弱曲率、鞍形、噪声及来源冲突保留未知。可靠点沿内法向探入 0.25 mm。头部初始化取各源大连通面，作两轮 97% 稳健筛选；窄片未用于膨胀头部初始化，但仍留在完整原曲面面积分母中。

基底从选中两源原始背景点转换到批准公制系后，用 0.3 mm RANSAC；背景不施加息肉轴向校正。逐源平面差用于不确定性。支持比例、平面角度/偏移及前景侧不符则标弱；IIa 前景侧检查触发统一低分位前景回退。基底支持边界、残差与回退均保存于 BASE.json。支持平面允许闭合椭球切底；现实现先强制仅主体触底，因此高起头部也承受向下延伸压力，这是本轮的重要限制。

椭球 9 参数、两初值，最小二乘每初值最多 65 次评估；包含输入包容、内探占据、表面贴合、法向、FIT 轮廓、Ring 与额外膨胀约束。含入公差 0.15 mm；FIT 轮廓采样间隔 8 像素、Ring 附近 3 像素未知带。已知背景惩罚按已知前景像素归一化，避免空背景稀释。参数不按形态名称或标称大小分支；完整参数见 config.json 与 BODY_FIT.json。

主体外片按相邻距离连通聚类，面积至少 0.3 mm²、主轴长宽比至少 1.5，每例最多尝试两条管体。由观测侧壁估轴、截面和四站中心，增加嵌入头部的根部，复用可变椭圆 B-spline 扫掠。半侧不可见由椭圆先验补全，PROPOSAL.json 明示。用真实 Boolean 并集、同一平面封底；必须闭合、连通、非零体积、无非邻接面自交，完整样本覆盖增益至少 2 个百分点，背景增量/前景不超过 0.01，至少两 FIT 视角有充分可见前景证据。遮挡/未知与已知背景反证分列在 RESULT.json 的 visibility 中。

## 原曲面包容、内部与实体尺寸

以未经删减的原三角面面积为分母，每面 3 个对称重心积分点；低可靠或初始化剔除区域仍计入。外露均值按面积加权；外露 P95 为这些三角形积分点的等权分位数，不冒称面积加权 P95。内探只统计法向可靠部分，未知面积单列。高度相对所估平面，体积是预测实体体积，不是 GT 体积误差。
''')
 parts.append(mdtable(['病例','总面积 mm²','包住 %','外面积 mm²','外距 mean / P95 mm','内探 % / 可靠面积 mm²','未知面积 mm²','高 mm','体积 mm³'],[[s['case'],f"{s['total_input_area_mm2']:.3f}",f"{100*s['covered_fraction']:.2f}",f"{s['outside_area_mm2']:.3f}",f"{s['outside_distance_mean_mm']:.3f} / {s['outside_distance_p95_mm']:.3f}",f"{100*s['inward_occupancy_fraction']:.2f} / {s['probe_support_area_mm2']:.3f}",f"{s['probe_unknown_area_mm2']:.3f}",f"{s['height_above_base_mm']:.3f}",f"{s['volume_mm3']:.3f}"] for s in S]))
 parts.append('''四例正式网格复读后均闭合、朝向一致、单连通、无非邻接三角面自交。NPZ 底盖到平面的最大误差 ≤3.56e−15 mm，PLY 为浮点导出并以 1e−5 mm 容差核对原坐标。主体与最终相同，正式加柄体积变化为 0。预测几何有效不等于基底可信。
''')
 B=[read(run/s['case']/'prediction/BASE.json') for s in S]
 parts.append(mdtable(['病例','基底状态 / 回退','背景内点比例','背景残差 median / P95 mm','逐源偏移差 mm / 角差°'],[[s['case'],b['status']+' / '+str(b['weak_fallback']),f"{100*b['inlier_fraction']:.1f}%",f"{b['background_residual_median_mm']:.3f} / {b['background_residual_p95_mm']:.3f}",f"{b['offset_uncertainty_mm']:.3f} / {b['normal_uncertainty_deg']:.2f}"] for s,b in zip(S,B)]))
 parts.append('''### 连接候选的决定性失败

Is 的管体有 135 对非邻接面自交；Ip103 两个管体分别有 99、28 对，均未进入正式并集。IIa 无满足长宽比的可解释外伸。Ip20 两个管体本身通过，但 EXACT 并集后仍有 3、9 对非邻接面交叉，均在未截底并集内已出现、距离基底约 25 mm，并非封底浮点残差造成。失败网格全部保留。Ip103 余下小区和 Ip20 余下小区受统一两候选预算限制，未声称不存在其他解。

Ip20 候选00/02 在同批 FIT 面积抽样上的覆盖增益分别为 9.40/3.71 个百分点，体积为 7913.084/7870.387 mm³（较主体 +56.093/+13.396 mm³），背景增量/前景为 0.00733/0.00138，充分前景视角为 4/6；但几何自交优先否决。候选00仅因 FIT 覆盖增益较高进入展示，未用 GT 挑选。量表见 [CANDIDATES.csv](run/CANDIDATES.csv)。图中的 Is/Ip103 橙色管体是失败管体与主体的叠加，明确不是实体并集；Ip20 为未采用的真实 Boolean 结果。

### 冻结后的真实留出

所有状态重算于同一完整已知前景分母，和 018 的局部可见曲面评价域不混用。真实 Ring 深度遮挡、标签 Ring 膨胀带和未知标签独立处理。下表覆盖为冻结开放面→最终主体；像素数为各真实帧累加，不能作为独立病例数。
''')
 H=[read(run/s['case']/'evaluation/HELDOUT.json') for s in S]
 parts.append(mdtable(['病例','已知前景像素','覆盖 %：开放→最终','背景越界：开放→最终','最终 Ring 遮挡','最终未知'],[[s['case'],h['FINAL']['total']['foreground_N'],f"{100*h['FROZEN_OPEN']['total']['foreground_coverage']:.2f} → {100*h['FINAL']['total']['foreground_coverage']:.2f}",f"{h['FROZEN_OPEN']['total']['background_outside_N']} → {h['FINAL']['total']['background_outside_N']}",h['FINAL']['total']['ring_occluded_N'],h['FINAL']['total']['unknown_visible_N']] for s,h in zip(S,H)]))
 parts.append('''IIa 覆盖下降约 11.19 个百分点；Ip103 覆盖略降、背景增多。Ip20 前景覆盖提升伴随 9266 像素背景越界，相当于已知前景 18.97%，不能只看 97.72% 覆盖判成功。每例真实 RGB 选择最终背景/前景比例最高的留出帧（冻结后用于展示）；只投影本轮预测与 Ring，不把未知内镜位姿的 GT 投进去。

Ring 实体检查另见 [RING_COLLISION_AUDIT.csv](run/RING_COLLISION_AUDIT.csv)：IIa 未检出三角接触，Is/Ip103/Ip20 有接触或相交；3000 个面积均匀 Ring 点的最大穿入深度分别约 0.050/0.082/0.308 mm。点采样最大值不是严格全局上界，面接触计数也不是穿透体积。这说明 Ring 软约束没有严格消除碰撞。

## 原始 GT 固定尺度形状评价

GT 身份分别取 015 的 index 9/3/2/5，已逐一核对原 Blender 与公制导出 SHA，单位转换因子均为 1。GT 原件只读；原件路径、所有哈希与变换见逐例 evaluation/GT.json。复用历史采样与配准，6000 面积均匀样本，24 个旋转初值、60 迭代，尺度固定 1、禁止镜像/非刚性。历史独立评价源码哈希见 [GT_RUNTIME_HASHES.json](run/GT_RUNTIME_HASHES.json)。

共同摆位用 BODY_ONLY 的非推断底盖面，与 GT 的两轮 90% 马氏距离中心支持估计一次刚体。这个约占 GT 80% 的区域是无语义的几何头部代理，**不是作者标注的头部**；两种预测和候选用同一变换。评分保留完整 GT 面，而预测排除推断底盖。GT 没有可核验的材质/底盖面标签，所以 GT 本身可能含作者底盖，不能说双方都是同义纯组织面。共同头部残差、支持面 ID、24 初值及双向矩阵均保留。

共同头部摆位口径（单位 mm；0.5 mm 阈值）：
''')
 parts.append(mdtable(['病例','预测→GT mean / P95','GT→预测 mean / P95','GT 覆盖 %','预测精确 %'],[[s['case'],f"{s['GT_pred_to_GT_mean_mm']:.3f} / {s['GT_pred_to_GT_P95_mm']:.3f}",f"{s['GT_to_pred_mean_mm']:.3f} / {s['GT_to_pred_P95_mm']:.3f}",f"{s['GT_coverage_05mm']*100:.2f}",f"{s['prediction_precision_05mm']*100:.2f}"] for s in S]))
 G=[read(run/s['case']/'evaluation/GT.json') for s in S]
 parts.append('独立整形最佳刚体口径（同样固定尺度；不用于展示姿态或选模）：\n')
 parts.append(mdtable(['病例','预测→GT mean / P95','GT→预测 mean / P95','GT 覆盖 %','预测精确 %'],[[s['case'],f"{m['pred_to_GT']['mean_mm']:.3f} / {m['pred_to_GT']['p95_mm']:.3f}",f"{m['GT_to_pred']['mean_mm']:.3f} / {m['GT_to_pred']['p95_mm']:.3f}",f"{m['thresholds']['0.5']['GT_coverage']*100:.2f}",f"{m['thresholds']['0.5']['prediction_precision']*100:.2f}"] for s,g in zip(S,G) for m in [g['states']['FINAL']['independent_best']['independent']]]))
 parts.append('独立配准按历史对称 MSE 选初值，并非按表内 mean 选优，因此个别 mean 不保证低于共同头部口径。推断底盖另列如下，距离只描述该补面到完整 GT 的几何位置，不是底盖精度：\n')
 parts.append(mdtable(['病例','推断盖面积 mm²','盖→GT mean / P95 mm','整物体积误差 / IoU'],[[s['case'],f"{b['area_mm2']:.3f}",f"{b['to_GT_mean_mm']:.3f} / {b['to_GT_p95_mm']:.3f}",'NaN / NaN（底盖语义不可比）'] for s,g in zip(S,G) for b in [g['states']['FINAL']['inferred_bottom']]]))
 parts.append('''四例近最优（MSE 5% 内）旋转之间均有约 180° 的跨度；不是统计置信区间，也不是柄方向的可信范围。图可以揭示缺失/过厚，但不能据此声称解出了绝对柄朝向。Is/IIa 保留低起伏形态但有 GT 未覆盖区；Ip103 保留大体头部而缺失 GT 外伸；Ip20 大范围过厚/形状不符，独立摆位也未消除差距。GT 实际内镜摆位未知，上述是辅助形状评价，端到端位置仍由真实留出投影核查。

## 失败保留与停扩原因

第一次 FIT 轮廓损失按全部已知像素平均，大片空背景稀释了越界惩罚。通过“增加空背景不得改变归一化前景/越界损失”的反例定位后，统一改为已知前景归一化，并在打开 GT/留出前重跑四例。旧版代码、日志、四例预测均保留在 evidence/history 与 run/*/history/prediction_v1；不是静默覆盖。Ip20 体积从约 10302.29 降到 7856.99 mm³，仍明显异常；Ip103 从约 679.69 降到 475.78 mm³。

Boolean 初次截底遇到多边界环，定位为 Blender float32 把已有平面盖点偏离 4.6e−7～9.5e−7 mm。仅将距相同基底 ≤1e−5 mm 的顶点投回原平面，重新识别底盖并排除于组织面；有反例与修复测试。随后发现的非邻接真实自交独立保留并否决，未用平面修复掩盖。初版 connections 与失败结果另存历史。

[诊断](run/FIT_DIAGNOSIS.json) 显示 Ip103 初始头部离基底 2.37 mm，Ip20 为 17.13 mm；强制仅主体触底给出了明显向下延伸压力。Ip20 初始半轴 [9.08,6.11,3.35] mm 变为 [10.75,15.52,11.34] mm，未触及半轴上界。弱基底、单侧观察的内侧深度不可辨与该接触约束可能共同造成膨胀；这里没有因果消融，不能把问题唯一归因到某一项。仅主体必须触底的实现也未充分利用“高起头部可由柄触底”的自由度。应在新的 FIT-only 方案中解决这种结构耦合和扫掠自交，再按同一冻结评价规程检查；本轮不在已看 GT 后继续调预测。

因此 [扩展决定](run/EXPANSION_DECISION.json) 是 STOP_AFTER_FOUR_PILOT。四例试验与审阅交付完成，但实心主干路线的科学验收未通过，未进入现行全量清单或 012 回归子集。

## 图、验证和复现

所有新图从本轮实际导出的 PLY 渲染。六视图沿 A 相机 −Z/+Z/−X/+X/−Y/+Y，每例所有对象共用中心、视野及 mm/像素，边界包括 GT 与离散片。CAMERAS.json 记录轴、尺度、原渲染器路径/SHA及候选语义。剖面是实际三角形与平面的交线，实心填充用占据查询，包含基底、内法向箭头及体外来源片；不是手绘示意轮廓。

执行 `bash reproduce.sh --verify` 复核当前完整本地运行；`bash reproduce.sh /绝对路径/全新运行目录` 从同一真实接口重跑。脚本不覆盖冻结目录。需要本机已核验的旧源码、历史 git 对象、原始输入缓存、GT、Blender 和 env.sh 指定环境；ZIP 是可独立浏览的结果包，不冒充不带数据/依赖也可独立训练的环境。源码/外部资产的来源和哈希均记录；无需复制原实验视频或大环境。

最后重跑通过 8 项 TASK-019 合同测试和 11 项仓库边界测试，复现入口的 src 导入路径也已修正并保留初始失败日志。验证见 [VERIFICATION.json](run/VERIFICATION.json)、evidence 下测试与运行日志。检查冻结哈希、来源/父帧/DXY 身份、全部交付网格闭合/共面/坐标一致、真实 PNG 解码、同视野完整包围、GT 刚体矩阵和原件 SHA；科学失败仍保留。按任务要求单智能体逐条自审，未声称独立代码审查。新编交付验证器初次的重复 label 合并错误、VIDEO_LOCAL 标签误判已修正，失败日志保留，未修改冻结预测。原脏工作区状态计数保持不变，两个冻结旧项目均只读。
''')
 dest.mkdir(exist_ok=True,parents=True);(dest/'TECHNICAL_REPORT.md').write_text('\n'.join(parts))
 # Directly browsable offline index, relative paths also work in the ZIP.
 cards=[]
 for s,con in zip(S,conclusions):
  c=s['case'];cards.append(f'<article id="{c}"><h2>{c}</h2><p>{con}</p><p>包住 {s["covered_fraction"]*100:.2f}% · 内探 {s["inward_occupancy_fraction"]*100:.2f}% · 高 {s["height_above_base_mm"]:.3f} mm · 体积 {s["volume_mm3"]:.3f} mm³</p>')
  for title,name in [('六视角对照','SIX_VIEW_COMPARISON'),('真实网格剖面','SECTION'),('真实留出 RGB','HELDOUT_RGB')]:cards.append(f'<h3>{title}</h3><a href="run/{c}/figures/{name}.png"><img loading="lazy" src="run/{c}/figures/{name}.png" alt="{c} {title}"></a>')
  cards.append('<p>'+ ' · '.join(f'<a href="run/{c}/delivery/{name}.ply">{title} PLY</a>' for title,name in [('冻结曲面','frozen_surface'),('仅主体','body_only'),('最终实体','final_solid'),('已对齐 GT','gt_aligned')])+'</p></article>')
 html='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>TASK-019 四例审阅</title><style>body{font:17px/1.7 system-ui,sans-serif;max-width:1450px;margin:auto;padding:28px;color:#203040;background:#f5f7f8}article{background:white;border:1px solid #dce3e8;padding:20px;margin:30px 0}img{width:100%;height:auto}a{color:#1265a8}nav{display:flex;gap:24px;flex-wrap:wrap}h1{font-size:28px}</style><h1>TASK-019：冻结 HERO 曲面 → 实体 → 原始 GT</h1><p>四例完成试验；均保留仅主体。三例基底弱，Ip20 膨胀，连接候选未通过。未批准全量扩展。图中均为真实网格，GT 仅固定尺度刚体形状对照，实际内镜位姿未知。</p><p><a href="TECHNICAL_REPORT.md">完整技术报告</a> · <a href="run/SUMMARY.csv">指标 CSV</a> · <a href="run/SOURCES.csv">来源 CSV</a> · <a href="run/VERIFICATION.json">验证记录</a></p><nav>'''+''.join(f'<a href="#{s["case"]}">{s["case"]}</a>' for s in S)+'</nav>'+''.join(cards)+'</html>'
 (dest/'INDEX.html').write_text(html);print('REPORT AND OFFLINE INDEX READY',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,default=TASK/'run');p.add_argument('--dest',type=Path,default=TASK);a=p.parse_args();main(a.run,a.dest)
