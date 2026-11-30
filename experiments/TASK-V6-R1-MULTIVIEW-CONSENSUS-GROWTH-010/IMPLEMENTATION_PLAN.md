# 010 实施计划与组合表

任务来源：`TASK_V6_R1_MULTIVIEW_CONSENSUS_GROWTH_010.md`。四配置、三物理息肉，Ip2.9 不纳入。009 提交 `bfb8d6c3ee441a05763c36a080c6327ed12c8275` 为基线；原 009 工作区只读，010 独立分支和输出目录。

| 阶段 | 现有路线与入口 | 本轮接口 | 状态 | 核验 |
| --- | --- | --- | --- | --- |
| RAW→003/P0→008 同拓扑 P1 | `run009.cached_parent`→008 `bootstrap008` / `verify_outputs008` | 只读源工作区和完整哈希收据 | REUSE | 每例 `UPSTREAM.json`、原 verifier |
| 可见缺口、多视角 Jacobian、原始 HERO | 007 `sweep007.seed_candidates` 与 009 `select_persistent_seeds` | `limit=4`，统一可靠视角规则 | ADAPT | 种子与 P0 二维证据审计 |
| 方向证据与软门 | 002 `ProjectionGate` 的已知像素投影及统计 | 新增方向分箱、FN/FP 与新旧面归因、统一风险函数 | GAP，项目书已授权 | 纯函数回归、009 冻结候选预检 |
| 长度/轴向/双半轴多起点 | 002 `BSplineSweep`、007 `make_sweep` 和 PyTorch Adam | 直接初始化 control/radii，不用历史 alpha 当缩放 | ADAPT | 真实长度/截面及每步参数账 |
| 共享边界与 exact Boolean | 008 `topology008.mapping/_embedded/_self_pairs` | 只对自交共享边界尝试 Boolean，保留身份 | REUSE | 连接/自交/封口检查 |
| provisional 继续修复 | 008 `search008.optimize` 与 011 contact QP、009 图近邻修正 | 中间软门可修复，硬 CAD/连通即停 | ADAPT | 逐步软门/物理门收据 |
| 最终物理和全 FIT/native | 008 `run008.Acceptance`、`gates008.DenseGuard` | 固定多方向规则加原物理/原 HERO/native | ADAPT | 各方向箱及独立密集门 |
| 冻结、GT、图集 | 009 `freeze009/gt009/gallery009`，008 原 GT | 四配置收据、冻结后评价、少量关键图 | ADAPT | 哈希复核、同 P0 配对、真实 PNG |

实施顺序：

1. 写方向分箱、风险账与投影归因的失败测试，再实现纯函数与只读 009 预检。
2. 按 pooled FIT 重复性与 009 候选预检确定全组统一主臂及 1%/2% 敏感性臂；写 `PROTOCOL.md`。Ip12/004 工程 smoke 后冻结科学配置。
3. 写长度/双半轴直接初始化的失败测试，再接已有 BSplineSweep、Adam、Boolean 和后优化。先做 Ip12/004 smoke，检查真实较长初值及逐步候选。
4. 固定规则运行 Ip12/004、Ip12/005、Ip10.3 与 IIa4.5，完整保留无种子、预检、provisional、硬失败和最终门控状态。
5. 汇总逐帧/逐箱/候选/物理账，独立核验并冻结预测；此后读取 008 原 Blender GT，做同 P0 形状比较和真实图集。
6. 更新一份 `TECHNICAL_REPORT.md` 与路线注册，运行回归、核对冻结哈希，显式提交精选小表和 PNG 并增量推送。

全部阈值和预算对配置名称、类型、视频编号、GT/HOLDOUT、Ring 条件盲法统一。GT/HOLDOUT 仅最终评价。失败不改名为通过。
