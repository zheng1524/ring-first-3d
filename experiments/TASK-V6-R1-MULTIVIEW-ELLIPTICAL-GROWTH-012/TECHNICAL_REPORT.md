# TASK-V6-R1-MULTIVIEW-ELLIPTICAL-GROWTH-012 技术报告

预测已在读取 HOLDOUT 和原始 Blender GT 前冻结。固定分母为 8 个物理息肉、11 个配置；004/005 属同一物理息肉，不重复算独立样本。三臂在每配置使用相同 P1、相机与 FIT。Ip12 的 004/005 均为 VIDEO_LOCAL，分别拟合。

## 来源与方法

RAW→003 P0→008 P1→012；五项缺失 008 P1 的配置独立补跑同一 008 MAIN，并核验代码 key、003 输入与 SCREEN。003 CAD flag 只作记录，以共同 SCREEN 的严重结果决定硬停。B0 使用原 011 算法；前四项复用冻结 011 预测，新项从其新 P1 运行相同代码。B1 在空间覆盖根上以真实缺口横向宽度和公制局部 Jacobian 生成细/宽椭圆初值，逐项叠加轴方向、弯曲、长度和根/中/末双半轴。B2 用 007 质量合格 native HERO 像素在新可见面重叠处提供来源均衡的相对深度斜率软证据；缺席和来源冲突显式记录。实际网格由历史 BSplineSweep.generate/body 生成。A 至多 24、B 加 A 至多 96 个 128px 候选，最终至多两项经原生 FIT、物理、Ring、自交、FCL 门；每 FIT 视频生长预算 1200 s。

Ip20/004 的 003 标记为 `CAD_PENETRATION_REMAINS`、`BIAS_NEAR_BOUND`，但同一 SCREEN 收据为 `PASS`；因此没有把旧 flag 当作严重硬停，也没有按息肉名称改变 Ring CAD 或阈值。11 个配置均保留在分母内。

SDF 首次出界弧长是外露长度。GT 仅用于冻结后固定尺度形状评价：独立 SE(3) 与固定 P0 SE(3) 都已计算；部署位姿未知，体积因 cap 语义标为 NOT_EVALUABLE。新增 Ip20、Ip8.8、Ip5.6 的原作者 Blender 文件已在预测冻结后找到并通过原生单位、对象及来源审计；DXY 数字本身没有被当作三维 GT。完整每方向 FN/FP、HERO 来源、源哈希、失败原因与预算见 CSV 与 JSON 收据。

## 配对结果

| 臂 | 接受配置/11 | 有接受外露的物理组 | 外露中位 mm | 有 GT 物理组 | 独立对齐均值中位 mm | P95 中位 mm |
| --- | --- | --- | --- | --- | --- | --- |
| B0 | 2 | 1 | 1.314 | 8 | 0.367 | 0.811 |
| B1 | 1 | 1 | 1.667 | 8 | 0.371 | 0.811 |
| B2 | 2 | 1 | 1.385 | 8 | 0.366 | 0.811 |

GT 行以每物理组先平均配置、再取组中位数；仅 8 个有核验 GT 的物理组进入 GT 聚合。接受外露中位数也先按物理组聚合。绝不以这组中位数代替逐配置配对结果。

| 序号 | 组 | 配置 | 臂 | 状态 | 接受外露 mm | 独立 GT 均值 mm | 独立 GT P95 mm | HOLDOUT IoU |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Ip_12.0mm_closed_R10_single_refY | 005 | B0 | ACCEPTED_CONNECTED_GROWTH | 1.306 | 0.367 | 0.826 | 0.951 |
| 0 | Ip_12.0mm_closed_R10_single_refY | 005 | B1 | NO_ACCEPTED_GROWTH | NaN | 0.391 | 0.823 | 0.950 |
| 0 | Ip_12.0mm_closed_R10_single_refY | 005 | B2 | ACCEPTED_CONNECTED_GROWTH | 1.103 | 0.370 | 0.801 | 0.952 |
| 1 | Ip_12.0mm_closed_R10_single_refY | 004 | B0 | ACCEPTED_CONNECTED_GROWTH | 1.323 | 0.340 | 0.973 | 0.914 |
| 1 | Ip_12.0mm_closed_R10_single_refY | 004 | B1 | ACCEPTED_CONNECTED_GROWTH | 1.667 | 0.332 | 0.984 | 0.918 |
| 1 | Ip_12.0mm_closed_R10_single_refY | 004 | B2 | ACCEPTED_CONNECTED_GROWTH | 1.667 | 0.332 | 0.984 | 0.918 |
| 2 | Ip_10.3mm_closed_R5_single_refY | JOINT | B0 | NO_ACCEPTED_GROWTH | NaN | 0.400 | 0.819 | 0.946 |
| 2 | Ip_10.3mm_closed_R5_single_refY | JOINT | B1 | NO_ACCEPTED_GROWTH | NaN | 0.400 | 0.819 | 0.946 |
| 2 | Ip_10.3mm_closed_R5_single_refY | JOINT | B2 | NO_ACCEPTED_GROWTH | NaN | 0.400 | 0.819 | 0.946 |
| 3 | IIa_4.5mm_closed_R10_single_refY | JOINT | B0 | A_ONLY_NO_RELIABLE_GAP | NaN | 0.203 | 0.565 | 0.936 |
| 3 | IIa_4.5mm_closed_R10_single_refY | JOINT | B1 | NO_ACCEPTED_GROWTH | NaN | 0.203 | 0.565 | 0.936 |
| 3 | IIa_4.5mm_closed_R10_single_refY | JOINT | B2 | NO_ACCEPTED_GROWTH | NaN | 0.203 | 0.565 | 0.936 |
| 4 | Ip_20.0mm_closed_R10_single_refY | 004 | B0 | NO_ACCEPTED_GROWTH | NaN | 1.869 | 6.217 | 0.858 |
| 4 | Ip_20.0mm_closed_R10_single_refY | 004 | B1 | NO_ACCEPTED_GROWTH | NaN | 1.869 | 6.217 | 0.858 |
| 4 | Ip_20.0mm_closed_R10_single_refY | 004 | B2 | NO_ACCEPTED_GROWTH | NaN | 1.869 | 6.217 | 0.858 |
| 5 | Ip_20.0mm_closed_R10_single_refY | 005 | B0 | NO_ACCEPTED_GROWTH | NaN | 1.698 | 6.073 | 0.933 |
| 5 | Ip_20.0mm_closed_R10_single_refY | 005 | B1 | NO_ACCEPTED_GROWTH | NaN | 1.698 | 6.073 | 0.933 |
| 5 | Ip_20.0mm_closed_R10_single_refY | 005 | B2 | NO_ACCEPTED_GROWTH | NaN | 1.698 | 6.073 | 0.933 |
| 6 | Ip_8.8mm_closed_R10_single_refY | JOINT | B0 | NO_ACCEPTED_GROWTH | NaN | 0.348 | 0.676 | 0.946 |
| 6 | Ip_8.8mm_closed_R10_single_refY | JOINT | B1 | NO_ACCEPTED_GROWTH | NaN | 0.348 | 0.676 | 0.946 |
| 6 | Ip_8.8mm_closed_R10_single_refY | JOINT | B2 | NO_ACCEPTED_GROWTH | NaN | 0.348 | 0.676 | 0.946 |
| 7 | Ip_5.6mm_closed_R10_single_refY | 004 | B0 | A_ONLY_NO_RELIABLE_GAP | NaN | 0.473 | 1.020 | 0.913 |
| 7 | Ip_5.6mm_closed_R10_single_refY | 004 | B1 | A_ONLY_NO_RELIABLE_GAP | NaN | 0.473 | 1.020 | 0.913 |
| 7 | Ip_5.6mm_closed_R10_single_refY | 004 | B2 | A_ONLY_NO_RELIABLE_GAP | NaN | 0.473 | 1.020 | 0.913 |
| 8 | Ip_5.6mm_closed_R10_single_refY | 005 | B0 | A_ONLY_NO_RELIABLE_GAP | NaN | 0.326 | 0.585 | 0.939 |
| 8 | Ip_5.6mm_closed_R10_single_refY | 005 | B1 | A_ONLY_NO_RELIABLE_GAP | NaN | 0.326 | 0.585 | 0.939 |
| 8 | Ip_5.6mm_closed_R10_single_refY | 005 | B2 | A_ONLY_NO_RELIABLE_GAP | NaN | 0.326 | 0.585 | 0.939 |
| 9 | Is_4.8mm_closed_R5_single_refY | JOINT | B0 | A_ONLY_NO_RELIABLE_GAP | NaN | 0.380 | 0.977 | 1.000 |
| 9 | Is_4.8mm_closed_R5_single_refY | JOINT | B1 | A_ONLY_NO_RELIABLE_GAP | NaN | 0.380 | 0.977 | 1.000 |
| 9 | Is_4.8mm_closed_R5_single_refY | JOINT | B2 | A_ONLY_NO_RELIABLE_GAP | NaN | 0.380 | 0.977 | 1.000 |
| 10 | IIa_5.2mm_closed_R10_single_refY | 004 | B0 | A_ONLY_NO_RELIABLE_GAP | NaN | 0.220 | 0.624 | 0.958 |
| 10 | IIa_5.2mm_closed_R10_single_refY | 004 | B1 | A_ONLY_NO_RELIABLE_GAP | NaN | 0.220 | 0.624 | 0.958 |
| 10 | IIa_5.2mm_closed_R10_single_refY | 004 | B2 | A_ONLY_NO_RELIABLE_GAP | NaN | 0.220 | 0.624 | 0.958 |

## 是否更长且更接近原始形状

| 臂 | 与 B0 同时接受配置 | 其中外露更长 | 本臂接受且有 GT 配置 | 独立均值优于 P1 | 独立 P95 优于 B0 |
| --- | --- | --- | --- | --- | --- |
| B1 | 1 | 1 | 1 | 1 | 0 |
| B2 | 2 | 1 | 2 | 2 | 1 |

长度比较只在两臂都通过最终门且 SDF 外露可评价的配对配置上进行；无接受生长不记作零长度。此表的形状优劣只数本臂接受的配置，避免把未生长的 P1 当成新方法改善。形状比较为冻结后独立对齐，P95 与均值须分别查看。B2 无可信局部梯度时精确复用 B1；这类配置不能归因为 HERO 的收益。

Ip12/004 的 B1 外露从 B0 的 1.323 增至 1.667 mm，独立对齐均值从 0.340 降至 0.332 mm，0.5 mm GT 覆盖从 0.8505 升至 0.8583；但 P95 从 0.973 升至 0.984 mm。B2 在该配置精确复用 B1，因为没有可信 HERO 局部梯度。Ip12/005 的 B2 有 2 个有效 HERO 来源、4 个 native 重叠样本，FCL 通过；外露 1.103 mm，短于 B0 的 1.306 mm，独立均值 0.370 略差于 B0 的 0.367 mm，但 P95 从 0.826 降至 0.801 mm。HERO 重叠很稀疏，不能声称它支持更长或全面更正确的结构。其余 7 个物理组没有接受生长，较宽候选未显示可推广的恢复。

## 冻结与新增 GT 身份审计

预测冻结 SHA-256 为 `5ec56e7f29cbdbae6fefc03565bcf515a0e85d5e8dcc27fb0291ca872715d7f9`，486 个文件哈希；先冻结，后读取 HOLDOUT 和 Blender 原件。11 个配置共 120 个 FIT、30 个 HOLDOUT 帧；8 个物理息肉均有已核验原件，故 GT 评价分母为 8/8 物理组、11/11 配置。新增三组的原件只读，Blender 5.0.1 取唯一网格对象的 evaluated mesh，经 `matrix_world × METRIC scale_length × 1000` 转为 mm；没有按名义尺寸缩放，也没有猜测或删除底盖。每项源文件、导出网格、DXY 表及历史映射均有哈希，见 `evidence/NEW_GT_MANIFEST012.json` 和 `evidence/BLENDER_EXPORTS012.json`。

| 新增物理组 | 原作者模型 | 原件 SHA-256 前 12 位 | 原生 XY 包围盒 mm | 映射范围 |
| --- | --- | --- | --- | --- |
| Ip20 | `01p-20-` | `a5c19571ea8e` | 20.000 × 20.000 | R10 直接历史模型名及 DXY 行 |
| Ip8.8 | `01p-8.8-（8.8、8.78、10.2）` | `da4a4b6f3638` | 8.800 × 8.782 | R10 DXY 同名 R5 名义映射，R5 历史模型名；同名跨 Ring 视为同一物理息肉，身份强度弱于直接 R10 行 |
| Ip5.6 | `01p-5.6-（5.72、5.63、7.41）` | `fa0358f3097c` | 5.717 × 5.626 | R10 直接历史模型名及 DXY 行 |

Ip8.8 的 R10 DXY 对应表标为 `same_paris_nominal_prior_Dxy_gt`、`entity_identity_verified=False`；这里的形状评价依赖历史 R5 原件模型名、原件 XY 实际尺寸吻合与用户已有的同名跨 Ring 物理身份规则。它不是独立的 R10 原件身份保证。新组 P1 补跑耗时另列 `RESULTS.csv`，其中 Ip8.8 JOINT 约 1964 秒，不能混入每 FIT 视频 1200 秒的 012 生长预算。

## 评价与限制

- 每配置的 P1→P2 独立/固定 P0 均值、P95、0.5 mm 覆盖和原生 FIT/HOLDOUT 指标在 `evidence/RESULTS.csv`；B0/B1/B2 按相同 P1 配对。
- 每方向箱净增益、FN 恢复、FP 增加与新面补缺在 `evidence/DIRECTION_BINS.csv`；HERO 有效独立来源、范围、冲突在 `evidence/HERO_SOURCES.csv` 与逐候选 JSON。
- `evidence/B0_FCL_AUDIT.json` 保存 B0 的 Ring/FCL 变化；B1/B2 的最终候选 FCL 在各 `GROWTH.json`。未接受候选保留 PROVISIONAL，P2 保持 P1。
- 预测冻结清单 `PREDICTION_FREEZE.json` 包含源、代码、P1/P2、投影和物理收据的哈希；原始 008、011 冻结资产只读。所有 GT 指标仅为形状对齐，不证明部署位姿精度。
- 本地 `gallery/index.html` 提供全部 11 配置的实际 FIT 投影、P1/候选网格与 GT 形状图；[精选提交页](gallery/published.html)可随分支查看。B 阶段候选图复用了旧绘图模板，图内 “A stage” 字样是模板标题；页面已明确标注实际阶段，判定以 B_PROGRESS/GROWTH 收据为准。GT 叠加图显示全局形状，细小外露部分请看对应候选近景与数值。
- 提交的精选实图：[Ip12/004 宽初始化](gallery/assets/KEY_Ip12_004_A.png)、[Ip12/004 最终 B1 候选](gallery/assets/KEY_Ip12_004_B1.png)、[Ip12/005 最终 B2 候选](gallery/assets/KEY_Ip12_005_B2.png)、[Ip12/004 GT 对照](gallery/assets/GT_1.png)、[Ip12/005 GT 对照](gallery/assets/GT_0.png)。
