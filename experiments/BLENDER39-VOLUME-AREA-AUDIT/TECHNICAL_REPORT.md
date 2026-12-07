# BLENDER39-VOLUME-AREA-AUDIT 技术报告

日期：2026-12-06。人工任务书：[原文](inputs/TASK.md)。交付分支：`exp/BLENDER39-VOLUME-AREA-AUDIT`。

本次独立复算确认 39 个原始采集组、25 个作者 Blender 设计。所有组均有冻结 DXY-MID；35 组有冻结 HERO 高度。Ip20 和 Ip4.7 原始网格非流形，正式体积为 NaN。统一主比较为 **34 组、23 个设计**；加入 HERO 后设计等权体积 MAE 下降 72.58%，面积 MAE 下降 72.15%。简明结论见[一页中文结论](CONCLUSION_ZH.md)。

## 1. 来源、冻结与覆盖

直接读取下列 Git 对象，而非当前工作树中的同名表。实际读取 commit 与任务书完全相同；blob ID、SHA256、路径见 [source_manifest.json](inputs/source_manifest.json)。

| 输入 | 实际读取提交 | 文件 |
|---|---|---|
| DXY-MID | `75d58ca5b643fb4d8e0eb887b45ad0f056b0bb95` | `mainline/tables/group_results.csv` |
| HERO 组级高度及配置核对 | `e42c759caa9296485d1b2e47406f1fcf02bade26` | `research/hero_scene/results/GROUP_HEIGHT_COMPARISON.csv`、`CONFIGURATION_HEIGHT_COMPARISON.csv` |
| 旧 GT，仅交叉检查 | `82d7ca7e6642419a7c6bb81c15f1d0b68ac0bde4` | `experiments/TASK-024-REGISTERED-HERO-HEIGHT/GT_HEIGHTS.json` |

原始目录 `/home/liu/polyp_research/smart_endoscope_20260805/raw` 独立扫描获得 39 个 `GP_*_single_refY` 原始组名，包含 79 个 MP4、120 个 JPG。无组名的“分割”视频不作为新增组。先从文件名去除末尾序号取得组名，再与冻结表做完整集合比较；不从旧 GT 表生成采集组清单。见 [raw_groups.csv](inputs/raw_groups.csv)、[199 个文件 SHA256](inputs/raw_files.csv)。

两套作者目录独立扫描到 84 个 `.blend`，其中 31 个名为 `息肉.blend` 的作者息肉候选；负模、教程文件保留在清单但不作为息肉 GT。31 个候选均直接打开测量，最后 25 个设计绑定到本批采集组。目录根和相对路径见 [local_roots.json](inputs/local_roots.json)、[blend_inventory.csv](inputs/blend_inventory.csv)。同一设计的 R5/R10、不同视频不增加设计分母。

原名完整连接，显示名另存。39 行均保留 Dxy 源 CSV 行号（表头为第 1 行）、提交与 SHA256，以及 HERO 配置、有效配置行和组级高度。所有有限组级高度均核对等于冻结配置表的最大有效 `height_mm`。未重算点云高度、未把逐来源高度取中位数、未重训网络。保留基底上下点的跨度及冻结离群点规则，见 [HEIGHT_POLICY](inputs/hero_policy.json)。35 个有限高度中 31 个为 `WEAK_BASE_DIAGNOSTIC`、4 个为 `SUPPORTED_BASE`；主 34 组中为 30/4，来源状态原样保留。

| 覆盖层级 | 组数 | Blender 设计数 |
|---|---:|---:|
| 全部独立清单、Dxy、原件、H_GT、S_GT | 39 | 25 |
| 有 HERO 高度 | 35 | 24 |
| 有正式 V_GT | 37 | 23 |
| 体积和面积统一主配对样本 | 34 | 23 |
| 全部有 HERO 的面积补充分析 | 35 | 24 |

无 HERO 的四组按原名核实：`GP_Ip_2.9mm_closed_R5_single_refY`、`GP_Ip_4.7mm_closed_R5_single_refY`、`GP_Is_10.5mm_closed_R5_single_refY`、`GP_Is_14.0mm_closed_R10_single_refY`。四组均保留；HERO 预测及对应误差为 NaN。另排除 Ip20/R10 的正式体积，使主共同样本从 35 组降为 34 组。精确原因见 [COVERAGE.json](results/COVERAGE.json)。

## 2. 身份核对及独立性边界

逐组依据见 [design_bindings.csv](inputs/design_bindings.csv)，采集/建模记录摘录、原件副本哈希见 [identity_evidence.json](inputs/identity_evidence.json)。所有结果表示**设计级匹配得到佐证**，并非重新建立了硅胶实体追踪链。物理实体身份统一记为 `NOT_VERIFIED`；不得把 39 组或 25 设计称作 39/25 个独立患者或已证实实体。

| 问题 | 独立检查及判定 |
|---|---|
| Is6.5 → IIa6.5 | 冻结数据模型记载人工更名；历史 `newdata/single_view_measurements.csv` 中存在 IIa6.5 采集记录；其建模 `voxel_meta/02a-6.5.json` 尺寸 5.200000712×6.500000367×1.430000179 mm 与新版原件实测 5.200000812×6.500000359×1.430000144 mm 一致。旧版 `02a-6.5-1.3` 实测 6.5×6.5×1.3 mm，是不同设计，未使用。旧 GT 更正表只作佐证。 |
| Ip2.9 → Ip2.8 | 原始采集仍叫 Ip2.9；冻结更名及历史 user-linked 记录指向 Ip2.8；原件实测约 2.8×2.8×3.05 mm。两处作者原件副本 SHA256 均为 `7b46e584817bb62ba4cdf3bf27035bb5b703885a2526470164d7dc9ccb56efbf`。没有把 2.9 标称值强加到网格。 |
| Is7 与 Is7.0 | 原名分别保留；同为 `01s-7-2.34` 设计，两组同折。 |
| Is9.79 | 作者目录含 9.79，网格 XY 跨度约 9.799997 mm；不按文件名缩放。 |
| IIa9.5 | 目录后缀为 1.5，但世界 Z 实测约 1.900000 mm；按网格真实高度计算。 |
| Ip4.7 / Ip5.6 | 作者命名与实测存在差异。Ip4.7 实测约 5.03555×4.78977×7.07381 mm；Ip5.6 实测约 5.71696×5.62598×7.41285 mm；保留原件尺度。 |

31 个候选中未使用旧版 IIa6.5、两个 IIb 及三个未与本批原名对应的无标称名 Ip 设计。旧 GT 与本次独立 H_GT 的 39 行差值均为 0，但这种一致本身不作为独立身份证据。没有留下未决设计候选；实体级对应仍未验证。

![别名候选的真实网格，毫米尺度](figures/IDENTITY_CANDIDATES.png)

## 3. Blender 几何定义与异常

Blender 5.0.1，`--factory-startup --disable-autoexec`，打开原件后只读，不保存。检查活动场景所有对象；每个候选恰有一个网格对象，未使用修改器。提取 evaluated mesh 的 `loop_triangles`，先乘 evaluated `matrix_world`，再乘 `scene.unit_settings.scale_length × 1000`。本批全部为 METRIC、scale_length=1，实际坐标从米转换成毫米；未使用文件名标称尺寸进行拟合或缩放。

H_GT 为有面引用顶点的世界 Z 最大值减最小值。对全部原始三角面：

`S_GT = Σ ||(v1−v0) × (v2−v0)|| / 2`。

`V_signed = Σ (v0−c) · [(v1−c) × (v2−c)] / 6`，c 为附近参考点以降低数值抵消；闭合表面对 c 不变。仅闭合、边方向一致、无非流形边且正向的网格进入正式 V_GT。面积包含作者所有底面；没有删底、封洞、重网格化、改面方向或清理重复面。

| 设计 | 实查异常 | 处理 |
|---|---|---|
| Ip20 | 1 条非流形边、1 个重复索引三角形 | V_GT=NaN；原始四面体和 4370.260187 mm³ 只作诊断；S_GT=1499.997471 mm² 原样保留 |
| Ip4.7 | 27 条非流形边 | V_GT=NaN；原始四面体和 58.867594 mm³ 只作诊断；S_GT=83.911558 mm² 原样保留 |
| Is10.5 | 118 个精确零面积面、17 个近零面（≤1e−14 mm²） | 闭合、方向一致；原面保留，体积可计算；近零/零面总面积约 5.38e−14 mm² |
| Is18 | 10 个近零面，无精确零面积面 | 闭合、方向一致；原面保留，体积可计算；近零面总面积约 3.03e−14 mm² |

31 个候选均为单一有效顶点连通组件，signed volume 为正。未做穷尽几何自相交检测；本轮合格含义是所述闭合/定向检查合格。逐设计 H/V/S 只计算一次再绑定采集组，见 [DESIGN_GT.csv](results/DESIGN_GT.csv)。全部候选原始参数、世界矩阵、对象名和网格哈希见 [blender_measurements.json](inputs/blender_measurements.json)。

## 4. 预测、折分与汇总

体积三列固定为 `πD³/12`、`πD²H_HERO/6`、`πD²H_GT/6`。没有按类别或 GT 调参。

面积使用自然对数。每个设计整个留出，所有 Ring/视频不跨折。主训练/评价群体固定为上述 34 组、23 个设计；每个训练设计总权重为 1，因此该设计每组权重为 `1/n_design_groups`。D-only 截距为训练折 `log(S_GT/D²)` 的加权均值，独立于高度回归拟合。高度回归对 `log(S_GT/D²)=a+b log(H_HERO/D)` 做加权最小二乘；预测回到原尺度时直接取指数，不加数据驱动偏差修正。

真高列保持**同一训练折的 a、b 完全不变**，仅将测试组 H_HERO 替换为 H_GT。没有用 GT 高度重训，没有留一组替代留一设计。GT 高度列是误差归因，GT 部署位姿未知，不是端到端方案或保证最优的上界。

[AREA_FOLDS.csv](results/AREA_FOLDS.csv) 共 25 行：23 个正式主留一设计，另 2 个是被主样本排除的设计展示预测，`fold_role` 明确区分；没有增加评价分母。缺 HERO 的组仍可展示 D-only、真高诊断预测，但不进入主配对统计。Ip20/Ip4.7 的 V 预测可计算，因真值不合格其误差为 NaN。

误差为预测−GT；绝对百分比误差为 `100×|预测−GT|/GT`。主设计等权 MAE 先在设计内平均绝对误差，再跨设计平均；MedAPE 先设计内取中位数，再跨设计取中位数。组等权是所有配对采集组直接平均/中位数。面积补充分析使用全部 35 组、24 个设计，重新执行留一拟合，单独输出，不能与主表混合汇总。

## 5. 实测结果

统一主样本：34 组、23 个设计；面积含作者底面。

| 权重 | 方法 | V MAE mm³ | V MedAPE | S MAE mm² | S MedAPE |
|---|---|---:|---:|---:|---:|
| 设计等权（主要） | D-only | 172.5823 | 53.4052% | 58.6749 | 25.3147% |
| 设计等权（主要） | HERO | 47.3138 | 13.9573% | 16.3439 | 10.3323% |
| 设计等权（主要） | 真高替换 | 35.3622 | 14.5157% | 23.7391 | 8.9036% |
| 采集组等权 | D-only | 201.1732 | 50.6366% | 64.7317 | 24.1059% |
| 采集组等权 | HERO | 53.6046 | 15.0006% | 17.4015 | 7.3171% |
| 采集组等权 | 真高替换 | 39.1002 | 12.1463% | 26.9777 | 8.5387% |

HERO 相对 D-only：设计 MAE 分别下降 72.5848% / 72.1450%；设计 MedAPE 分别下降 39.4479 / 14.9824 个百分点。换真高后，体积 MAE 降低但 MedAPE 略升；面积 MAE 增大但 MedAPE 降低。真高并未消除 Dxy 和形状近似误差，且 HERO 拟合的面积系数可能部分吸收高度系统偏差。

![真实复算误差](figures/ERROR_COMPARISON.png)

全有 HERO 面积补充分析（35 组、24 设计，已重新留一拟合）：

| 方法 | 设计 MAE mm² | 设计 MedAPE | 组 MAE mm² | 组 MedAPE |
|---|---:|---:|---:|---:|
| D-only | 88.1786 | 25.6439% | 86.1579 | 26.1897% |
| HERO | 25.0872 | 9.5960% | 23.6738 | 7.0463% |
| 真高替换 | 30.5730 | 9.3630% | 31.9747 | 7.9001% |

真高 ≤2 mm 子集为 9 组、6 个设计。HERO 体积 8/9 组高估，设计中位有符号百分比误差 +47.8492%；真高体积为 6/9 组高估、+13.6702%。HERO 面积为 5/9 组高估、+10.4511%；真高面积仍是 5/9 组高估，但设计中位偏差 −1.2386%，不应统称仍然偏大。详见 [LOW_HEIGHT_DIAGNOSTIC.csv](results/LOW_HEIGHT_DIAGNOSTIC.csv)。

未定位任务书所说的上次同方法部分覆盖表；发现的历史 9 组结果属于网络方法，不与本轮公式结果混比。无法实证给出“差异原因”。本次额外面积分析已经直接显示加入大型 Ip20 并重新拟合会改变 MAE；覆盖、设计权重、含底面口径和拓扑合格条件应逐项核对，而不能只比较一个旧汇总数值。

## 6. 验证与交付

7 项单元测试覆盖已知四面体的体积/面积、尺度与平移、开口拒绝、反向拒绝、零面积面保留、设计留出与复本权重不变、层次汇总。另用未处理的 Trimesh 对同一三角网格的面积及体积公式交叉检查 31 个候选；其结果与 NumPy 累加一致。BMesh 多边形面积存在三角化定义差异，保留为诊断，不冒充同口径一致性通过。

独立审查使用加权中心化协方差闭式解复算面积 a/b/a0，与加权最小二乘一致；独立复算主分析及面积补充分析的预测/汇总，最大预测差约 2.05e−12。完整重跑 [recompute.py](recompute.py) 后，8 个数值结果文件逐字节一致。6 个 Git 输入对象、199 个原始采集文件、84 个 `.blend` 哈希均复核。证据见 [VERIFICATION.json](results/VERIFICATION.json)、[GEOMETRY_CROSSCHECK.csv](results/GEOMETRY_CROSSCHECK.csv)。

只提交本任务脚本、小表、报告和两张真实数据 PNG；作者原始 `.blend`、网格 NPZ、视频、点云留本机。所有源目录只读。交付基点为历史仓冻结提交 `82d7ca7...`，不提交或清理原工作区的已有改动。提交后的远端分支 SHA 和本地 SHA 实测相同后才报告同步完成。

复现步骤见 [README.md](README.md)。

## 7. 2026-12-07：预测体积椭球与 Blender 原件可视化

本节响应人工追加的“预测体积对应椭球与真实 Blender 对比”，只展示冻结结果，不运行新的测量或科研实验。使用前轮由作者原件提取的世界毫米 evaluated mesh，逐一复核25个设计的 `mesh_sha256`；Dxy、HERO、GT数值及已有误差表字节未改变。

完整旋转椭球的三条**全轴长为 D、D、H**，即半轴 `a=b=D/2, c=H/2`，体积 `4πabc/3=πD²H/6`。默认使用冻结 HERO 高度；D-only 为 `H=D/2`，相应体积 `πD³/12`；真高替换只用于诊断。D、H和标量体积并不唯一确定三维形状，这里选择完整椭球展示，不能称为恢复了真实表面。该椭球也不是面积回归模型输出的表面。

GT 仅减去 XY 包围盒中点和 Z 最小值，预测椭球底部置于 Z=0。没有 GT 尺度拟合、旋转、配准、修网格或自动调整柄部。各病例内 GT、预测和叠加使用相同毫米坐标范围及相机；不同病例间范围可不同，坐标单位明确。此展示对齐不能替代部署位姿推断。GT 全部原三角面和底面均保留；静态图还提供 XZ 投影轮廓。

交付包含：本机39组可旋转交互视图（可切换D-only/HERO/真高诊断、叠加GT、同步相机）、39页PDF、39张逐组PNG，以及两张精选公开PNG。交互文件包含实际GT三角网格，仅留本机 `local_visualizations/ELLIPSOID_VIEWER.html`，不随Git上传；完整图册在同目录 `ALL_39_GROUPS.pdf`。四个缺HERO组明确显示缺失预测；Ip20/Ip4.7原网格仍可看，但体积及其误差标明非流形导致不可评估。

![六案例：原Blender、HERO椭球、侧面投影](figures/ellipsoids/SIX_CASE_COMPARISON.png)

六例分别包含 Ip、Is、IIa 两种尺寸，且原名 Is6.5 在图中按更正显示名 IIa6.5 展示；不以这六例重新计算总体指标。六例的冻结高度状态均为 `WEAK_BASE_DIAGNOSTIC`，已在图中保留提示。完整39组可逐一查看，无结果筛除。

Ip12/R10 的 GT 体积958.10 mm³，预测1009.33 mm³，误差+5.3%；仍能明显看到完整椭球缺少真实柄部。Is4.8/R5 体积误差约−1.7%，完整椭球与原模型平底形状仍不同。因此，体积数值接近不能单独证明形状重建正确。IIa6.5/R10 与 IIa14/R5 的体积偏大也以真实毫米尺度呈现。

![Ip12/R10 详情](figures/ellipsoids/IP12_R10_DETAIL.png)

验证：新增3项测试检查全轴长、底部Z=0、闭合有向椭球、D-only等价公式和GT仅平移；全部10项测试通过。117个组×方法组合与冻结体积逐项一致，其中113个有限可用，4个缺HERO保留缺项。图形三角剖分是解析椭球的离散近似（体积约低0.257%）；图中体积标签始终来自解析公式和冻结表，不以显示三角面近似量替代。Google Chrome实测39个组选择项、缺HERO状态、非流形状态、真高诊断和叠加开关、左右相机同步；113个浏览器解析体积与冻结表最大绝对差约4.55e−13 mm³，无JavaScript异常。见 [数值核对](results/ELLIPSOID_VOLUME_CHECKS.csv)、[展示定义](results/ELLIPSOID_VISUALIZATION.json)、[浏览器检查](results/ELLIPSOID_BROWSER_CHECK.json)。
