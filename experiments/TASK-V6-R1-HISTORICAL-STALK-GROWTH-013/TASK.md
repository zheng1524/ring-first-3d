# TASK-V6-R1-HISTORICAL-STALK-GROWTH-013

请在 `zheng1524/ring-first-3d` 对 012 的完整实验队列实施一次快速复现，优先交付能判断形态的粗结果。从 012 冻结提交 `12a6448537c826124a2c92b8de2de55d56783230` 建独立实验分支。默认由当前 Codex 独立完成，仅在确有必要时启用子智能体。

**本轮只改柄部生长。** 保留现有 R1 主体更新，将历史“多视角轮廓定位附着区 → 嵌入式椭圆扫掠生长”接在当前主体输出之后。在相同主体和相机上观察，能否重新得到附着位置、方向和粗细更合理的外露结构。实现、优化器和必要的接口适配由你决定。

## 输入和输出怎样衔接

唯一数据流为 **R1 上游 → 003 初始化 P0 → 008 主体更新 P1 → 本轮柄部生长 P2**。优先按 012 每个配置的 `SOURCE.json` 找到实际 `P1.npz`，核对哈希、配置与坐标身份。缓存缺失或核验不符时，从最近一个可核验的统一上游产物接续，按相同代码与配置补齐；必要时回到 RAW。记录每例实际使用的来源。旧机绝对路径可按身份映射到当前工作区。

所有配置调用同一个生长入口、候选选择和接受规则。保留当前相机、Ring CAD、坐标、HERO 与 FIT/HOLDOUT 划分。遵循现有严重初始 CAD 筛查和更新碰撞规则。沿用上游声明的坐标身份，所有 VIDEO_LOCAL 配置各自运行，JOINT 配置沿用已经核验的变换。病例名和类型仅用于调度与展示。

## 二维轮廓更新用哪些视角

先承接 012 的 FIT/HOLDOUT 划分，再按同一规则为每段视频选取少量 **DXY 冻结主线原帧**参与 P1→P2 的二维轮廓定位和更新。优先使用已有 FIT 中可核验的 DXY 原帧；需要补充时，从未列入 HOLDOUT 的 DXY 原帧中优先选可见边界清楚、能增加观察方向覆盖的帧。用视频和原始帧号／时间、图像或可追溯的提取记录核对身份，并匹配当前 R1 坐标系的相机内外参与原图、Mask。相机资产可按同一上游流程恢复。新增帧单列为 013 补充 FIT，保留原划分与原 P1。跨来源相同原始帧只计一次，同方向相邻帧避免重复加权。无合格补充帧的配置照常运行并说明原因。

把**帧从哪里选来**与**该帧提供什么观测**分开记录。DXY 冻结清单与“R1 帧上运行过冻结 DXY 算法”是两种可同时成立的身份；HERO 的参考／支持帧身份也可重叠。二维更新优先使用实测可见轮廓 P；Q 沿已有区间约束，X 忽略，DXY 拟合椭圆仅作主体形状参考。若有合格 DXY 原帧，实际把它的二维证据送入柄根定位或候选更新，并记录贡献。HERO 深度来源另计，各例可为零。

交付一份逐帧明细，并在结果表按配置／视频汇总。明细至少能查到原始帧 ID、来源标签及对应记录、相机身份、方向箱、原始与本轮用途、是否实际贡献或排除原因。汇总给出原 FIT/HOLDOUT、DXY 冻结原帧匹配数与新增数、HERO 参考／支持帧数、来源重叠数、实际用于二维更新的唯一帧数（其中 DXY 原帧数）及方向箱数。候选池、仅用于验收的帧、同一帧的多条轮廓观测分别计账。用一句话写明全组共用的选帧策略及各例数量差异的原因。

## 要恢复的历史行为

- 在本例 P1 的材料表面上，用多个 FIT 视角中的轮廓缺口重新定位附着区域，求能共同解释这些缺口的生长方向。历史 G01 的第 54 号种子、根坐标、宽度和旧网格仅作对照，各例从自己的证据重新产生候选。
- 从附着区域生成具有样条中心线和可调双半轴的椭圆截面，允许近端嵌入主体，逐步外伸，将候选与主体连成真实外表面，再用多视角投影和物理检查决定是否接受。历史 G01 在此阶段由轮廓驱动；本轮保留上游主体已有的 HERO 信息，无需新增 HERO 梯度实验。
- 接受时按现有下游可读的网格、单位、坐标及材料／推断底盖约定写出 P2。无可用种子或候选被拒时，正式主体沿用 P1 并注明状态；严重初始冲突沿用主线失败语义。被拒网格可单独保存用于解释。柄长从中心线首次穿出原 P1 表面开始计。

## 固定实验范围

直接采用 012 `cohort012.py::TARGETS`，完整运行 **8 枚物理息肉、11 个配置**。下表是已核验的 012 原始划分，供核对输入；013 实际用于更新的视角数由本轮记录给出。

| 息肉 | 配置 | 012 每配置 FIT / HOLDOUT 帧数 |
|---|---|---|
| Ip12 R10、Ip20 R10、Ip5.6 R10 | 每枚各自运行 004、005，共 6 个配置 | 8 / 2 |
| Ip10.3 R5、IIa4.5 R10、Ip8.8 R10、Is4.8 R5 | 每枚一个 JOINT，共 4 个配置 | 16 / 4 |
| IIa5.2 R10 | 004，1 个配置 | 8 / 2 |
| 合计 | 11 个配置 | 120 / 30 |

## 快速迭代和交付

1. **先覆盖全队列。** 先在 Ip12 的现成 P1 上走通入口，有首个候选就出局部轮廓和三维图。随即让全部 11 个配置各走一遍快速选根、候选生成和粗评，提交首轮全队列表。没有可用种子、严重冲突以及候选被拒的配置都留在分母。
2. **只做少数短轮更新。** 默认首轮后最多再做两轮有明确目的的短迭代；具体步长、优化器和预算由执行者统一决定。以 FIT 上预先约定的**柄区局部可见轮廓残差**及跨方向改善判断是否值得继续，记录指标、单位和停止原因。若起点的局部误差已经很小且无可辨认缺口，可直接保留 P1；若可行候选的局部误差已小、连续改善很小，或预算已到，即可结束该配置。整体 IoU 很高时仍检查局部缺口。达到早停条件后仅做必要的原生投影及物理验收。首轮预览只看 FIT；HOLDOUT 和 Blender GT 等全部预测冻结后统一评估。
3. **交付能判断问题在哪一步的结果。** 提交可复跑的命令、11 个配置的 P1 来源与最终状态、视角明细，以及更新前后局部误差、实际迭代轮数和耗时。表中报告接受的外露长度、截面双半轴和失败的决定性原因。代表图在同一视角并列 **P1 上选中的柄根与方向、连接前候选、最终 P2**，叠加原图轮廓；冻结后附已有 GT 对照。到预算仍未完成验收的最佳候选标为“粗候选／未验收”，正式 P2 沿用原接受规则。与 012 比较时在原共同帧上配对评价，单列 DXY 新增帧，保留视角集变更说明。

## 已核实的仓库入口

以下路径默认相对 `ring-first-3d` 仓库的 012 冻结提交；DXY 原始冻结清单位于单独的 `new-polyp-dxy` 仓库。

| 用途 | 文件或目录 |
|---|---|
| 现有 P1 与坐标身份 | `experiments/TASK-V6-R1-MULTIVIEW-ELLIPTICAL-GROWTH-012/code/cohort012.py` 中的 `records()`、`verified_case()`。同实验目录下 `runs/source/<group>/<configuration>/SOURCE.json` 给出网格来源与哈希，`evidence/RESULTS.csv` 给出配对基线 |
| 补跑与核验主体 | `experiments/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008/code/run008.py`、同目录 `verify_outputs008.py`；003 索引为 `experiments/TASK-V6-R1-BASE-FIRST-HERO-ALIGNMENT-003/ALIGNED_INITIALIZATION_INDEX.json` |
| 原 FIT/HOLDOUT、HERO 身份 | `experiments/TASK-V6-R1-DXY-HERO-BODY-INIT-001/code/observations.py` 按 pool 和留出帧建二维观测，并记录 HERO reference/target/support。002 的 `code/observations_revision.py` 继承这些角色并关联 DXY 轮廓 |
| DXY 冻结原始帧 | `zheng1524/new-polyp-dxy@75d58ca5b643fb4d8e0eb887b45ad0f056b0bb95` 的 `validation/frozen39/inputs.csv`（视频、原帧号、时间、图像／Mask SHA）和 `expected_frames.csv`（同目录，按 `source_id` 关联逐帧观测状态） |
| R1 帧上的 DXY 二维观测 | `experiments/TASK-V6-R1-DXY-HERO-BODY-INIT-002/evidence/DXY_INPUT_INDEX.json`、同目录 `DXY_FRAME_INDEX.json`；`code/observations_revision.py` 关联 `FRAME.json`、`CURVES.npz`、相机及角色。判定 DXY 冻结原帧时另与上一行清单对照 |
| 历史候选和方向 | `src/ring_first_3d/mainline/lineage/experiments/TASK-E4-STRUCTURED-BODY-UPDATE-002/code/growth_evidence.py`；同目录 `projection_gate.py`、`bspline_sweep.py` |
| 历史嵌入、连接和测长 | `src/ring_first_3d/mainline/lineage/experiments/TASK-E4-G01-G03-GROWTH-RECOVERY-001/code/` 中的 `embedded_sweep.py`、`optimize.py`、`union_mesh.py`、`lengths.py` |
| 历史验收参照 | 提交 `bac3fc89ef95db522b63cf6bb98e6914b9382864` 的 `experiments/TASK-E4-G01-G03-GROWTH-RECOVERY-001/`。见 `TECHNICAL_REPORT.md`、`review_assets/G01/` 和 `visualization/figures/G01_GT_EVALUATION.png`。G01 曾接受外露 1.727 mm，G03 的 5.429 mm 是被拒候选；两者仅供辨认历史结果 |
