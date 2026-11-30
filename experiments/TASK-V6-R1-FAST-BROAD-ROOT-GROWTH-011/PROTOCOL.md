# 011 固定 pilot 协议

用户已批准本 PM Task。011 只读取 008 的 P0/P1 与冻结原始相机、Ring CAD、原始 HERO、FIT/HOLDOUT 身份；009/010 只读比较，不以候选网格热启动。算法不读取病例名、类型或 GT 选择参数。

## 路线组合表

| 阶段 | 能力 | 已有路线与入口 | 输入→输出 | 状态 | 验证 |
| --- | --- | --- | --- | --- | --- |
| 输入核验 | 008 P1 缓存身份、代码 key、P0/P1/P2 哈希、003 Body/偏置、独立 verifier | `rf-v6-r1-evidence-driven-connected-growth@9` 的 `run009.cached_parent` | 固定样本→P0/P1 | REUSE | 008 verifier PASS |
| 广搜证据 | FIT 已知缺口到材料表面 patch，合并等价根 | `rf-v6-r1-contour-sparse-hero-growth@7` 的 `one_ring_patch`；历史 `growth_candidates` 的局部投影 Jacobian 原理 | P1/FIT→根点 | ADAPT：仅替换 007 top-2/多视角硬入口 | 缺口归属、去重单测 |
| 参数化几何 | 五控制点样条、双半轴 sweep | `rf-v6-r1-contour-sparse-hero-growth@7` 的 `make_sweep`、`mapping_for`；010 `describe` | 根+方向/长宽→粗候选 | REUSE | 007/010 现有测试 |
| 粗投影 | 128 px Ring 已知区域 P1→候选 FN/FP、新面可见，15° 方向箱 | `rf-v6-r1-multiview-consensus-growth@10` 的 `ProjectionEvidence`/`frame_change`/`direction_bins` | P1+候选→风险账 | ADAPT：基线设为 P1，仅 FIT | P1 账本和方向单测 |
| 外露长度 | 冻结 Body SDF 上样条首次出界 | 历史 `lengths.spline`、`ring_collision_gate.signed` | 参数化中心线→外露 mm | ADAPT：处理共享边界上 `SDF≈0` 的起点 | 合成球出界单测 |
| 少量生长 | 35/70/100% 样条控制点渐进延伸，两个半轴独立试值 | 007/010 sweep 参数与 010 粗投影 | A 级 top2→B 级候选 | ADAPT：有限网格搜索，不运行逐顶点优化 | 固定预算单测 |
| 最终物理与评价 | 新/加重 Ring CAD、自交、连接、原生 FIT | 008 `Acceptance`/`DenseGuard`/`geometry_gate`，010 `physical` | 少数候选→接受/PROVISIONAL | REUSE | 008/010 测试与本轮收据 |
| 冻结后评价和图 | 008 验证的 GT 与固定尺度独立/固定 P0 SE(3)；真实 RGB/网格 | 009 `gt009`、008 `gallery008`、007 `gallery007` | 冻结 P2→GT/关键 PNG | ADAPT：任务路径与少量图 | 冻结哈希及 GT 收据 |

方案选择：直接把 007 的 `limit` 放大仍保留多视角硬入口；直接调用历史真实组候选则继承旧相机/门槛。采用上述薄适配，把宽入口和 P1 基准证据单独实现，几何和物理门复用现有实现。

## 预先固定的判定与预算

- 先跑 Ip12/005 的 A 级并立即出图，再用相同流程跑 Ip12/004；有余量跑 Ip10.3/JOINT；IIa4.5/JOINT 只做廉价缺口审查。索引只是 pilot 调度，不进入算法参数。
- 每段视频上限 20 分钟壁钟；计时包含输入核验、A、B 与最终检查。达到上限时停止新昂贵调用，保留 A 级图、候选和 `TIME_BUDGET_STOP`。每例不超过 5 个空间根、20 个 A 级形状、2 个 B 级入口、每入口 3 个外伸比例，最终原生/物理门最多 2 个候选。
- A 级 128 px FIT 全方向，每视频 15° 方向箱内中位数、箱等权、视频等权。记录 P1→候选 `FN_recovered`、`FP_added`、新面可见/补缺与未知区域；支持不足的箱记 `UNCERTAIN`。不得把相邻帧数当独立投票。
- A→B 每根只取一个形状，排序为 P1 视频均衡净收益减去 `0.001 × min(10, 粗自交对数)`；严重新 CAD 或外露长度不可测的候选不进入 B。该统一轻罚仅用于节省昂贵 Boolean 调用，A 级原始净收益与全部候选照常保留。
- 统一最终规则：至少两个相隔 20° 的方向箱有新面实际补缺且净收益为正；视频均衡净收益为正；最差箱不低于 −0.02；任一可靠已知背景新增 FP 不超过目标像素 4%；严重新增 Ring CAD/自交/失连硬拒绝。单帧轻微下降继续保留。原生 FIT 与 008 物理门是最终必要条件。未通过为 `PROVISIONAL`，P2 仍为 P1。
- 外露长度按固定 P1 Body SDF 上样条中心线首次从内部/表面出界后弧长；不以控制长度或面数代替。无唯一出口或再进入记 `NOT_EVALUABLE`，不得写成零。
- HOLDOUT/GT 不参与提案、排序、阈值、优化或接纳；预测整体冻结后只做独立评价。008 上游 verifier 若读取 HOLDOUT 元数据，单独披露，选择输入仍仅 FIT。
