# 冻结清册与接口说明

本清册仅读取 R1/M4 历史输入和状态、001 冻结输入；没有读取本轮 SIFT、图像误差或排名。`FROZEN_COMPLETE.json` 是权威输入冻结回执，列出八份 JSON 的 SHA-256。后续导出 CSV 没有改变这些哈希。两个 `PRE*RECEIPT` 是新 SIFT 启动前的清册补充记录，不是正式结果：补入历史 Q0/Q1 状态、恢复六组原跨视频候选边及保留 001 原图域；2,698 个配对身份和 A 选择始终未变。

## 分母与单位

- 39 个采集组、79 个原始视频，原始 MP4 SHA-256 均不重复；1,732 个原定位帧。
- 按组名在 `_closed_` 之前截取，得到 26 个“形态＋标称尺寸”名称身份。它不是实物序列号，也不证明有 26 个独立实物。不同 Ring 配置组可能对应同一物理设计；`7mm` 与 `7.0mm` 等名称不擅自合并。独立实物数仍为 `NOT_VERIFIED`。
- 历史 M4：27 组共同坐标、8 组仅单视频、4 组无输出。四个无输出组仍在组表；其原定位 RGB/候选边可用，不能因无 HERO 从定位清册删除。
- 1,153 个冻结可信来源，62 个视频具有固定 A。全部 B 是同采集组原定位帧，去掉 A 自身，保留方向，不要求 B 生成 HERO。总计 2,698 对：真正新增采集组 2,268 对；旧五组新增 425 对；原五对 5 对。跨视频 1,402 对。
- 主独立 B 子集：B 原帧键 `(video, raw_frame)` 不在 A 父帧集合，2,512 对。B 有来源时才报告 A/B 父集交集；普通 B 没有父集时 `parent_disjoint=null`，不是“完全分离”。

## 历史可用与几何门限不能混称

`ring_available` 表示冻结历史相机在所需坐标域可用，且逐帧检查有限值、SE(3)、ledger 身份及 `T_local_to_common @ local == common`。它不表示本轮重新解算或独立验证成功。同视频使用 local，相异视频必须两者都有 M4 common 相机。

原定位帧中 1,700 个 local 矩阵可用，1,334 个 common 矩阵可用。2,698 对中历史 Ring 可用为 2,430 对。为原样接续 001 的 1B，主比较使用此历史可用口径；图像公制投影是否成功仍由渲染阶段另行记录，不能把 2,430 当成最终渲染数。

`ring_validation_status` 来自历史 `local_validation.json`，`ring_Q0_pass`/`ring_Q1_pass` 原样读取历史 `GATES.json` 的 `old_pass`/`new_pass`。Q1 的原文规则是“中心初始化分散仅作警告，其余原 V6 检查不变”。没有重新定义阈值。保存的 Q1 通过帧有 545 个；`ring_historical_geometry_pass` 要求相机可用且 A/B 均 Q1，通过 405/2,698 对，作为严格敏感性子集单列。

原五对的 Q1 A/B 分别为：IIa14 真/真、Ip20 真/真、Ip56 假/真、Ip62 假/假、Is48 真/假。因此不能把 Q1 当成新的主过滤器，否则会删除 001 已发布的 Ip56 共同成功例。这里没有逐病例例外，所有组统一采用历史可用主口径和 Q1 子集。

## 图域、候选边及缺失输入

每个视频图严格保留 `ORIGINAL_VIEW_POOL.json` 帧顺序及 `FULL_pairs005.npz` 的 `ij` 顺序。组图先连接各视频原边，再追加 M4 保存的跨视频边；不根据匹配或结果增加边。普通扩展同视频对引用视频图，跨视频对引用组图。

对历史固定 A，只要 B 位于其 001 原图域，就沿用该原图域：Is48 原图域为 005 后 004 两视频，故同视频 B 也使用原双视频图；其余原 A 的同视频 B 使用原单视频图。五对原图的 RGB、K、候选边顺序和 A/B 索引均经回归测试完全相同。

M4 的六个 `VERIFIED_SIX_GROUP_TRACK_CACHE` 仅复制了轨迹，未复制候选边。已从其原 `runtime/regression/runs/R1_001/real/.../tracks/observations/pairs005.npz` 读取原候选边，验证归档与 M4 的 FRAMES、tracks 哈希相同，并记录路径与哈希。最终 118 个图中 106 个输入齐全（79 视频＋27 组）；其余 12 组图保留 `MISSING_ORIGINAL_CROSS_CANDIDATES`。没有由轨迹反推或凭空补边。

## JSON 接口

- `GROUPS.json`：39 行，`selected_A` 保存完整来源元数据；历史 A 额外带 `old_case/old_frozen_A/old_folder`，必须由 001 原加载器恢复完全相同的已校正局部面片，不能用一般 M4 面片替换。
- `VIDEOS.json`：79 行，原视频身份和哈希、原定位帧数量、历史 local/common 相机数量及缺失状态。
- `SOURCES.json`：1,153 行，`source_id`、target/support 父帧、native/mesh/selection 路径及哈希。一般来源由原 M4 `consume.load_source` 消费，不在清册重实现几何算法。
- `GRAPHS.json`：裸列表。每图 `graph_id/group/videos/frames/candidate_edges/hashes/status/reason`；frame 包含 `video/raw_frame/id/RGB_path/RGB_sha256/K`，Mask 和 Ring 信息为分开的评价/定尺度元数据。RGB-only 求解必须只接收 RGB、K 和原候选边。
- `PAIRS.json`：裸列表。`graph_id/A_index/B_index` 指向对应图；带 A/B 视频及 raw、来源 ID、原五对标记、旧组/新增组、同/跨视频、父帧重叠和历史 Ring 状态。原五对 `pair_id` 仍为原 case 编号。
- `FROZEN_INPUT_FILES.json` 记录输入实际存在性及 SHA-256；本次 `FROZEN_INPUT_ERRORS.json` 为空。

## 可读表与 46 对补充核对

`metrics/INVENTORY_GROUPS.csv`、`INVENTORY_VIDEOS.csv`、`INVENTORY_SOURCES.csv` 分别是组、视频、来源平表；`INVENTORY_NAMED_DESIGNS.csv` 保留名称身份映射和独立性限制。`INVENTORY_SUMMARY.json` 给汇总数字与补充身份来源哈希。

本地下载目录未找到任务文字提及的 `fixed_A_pose_pairs.csv` 和 `per_case_pose.csv`。已从 001 冻结 `FRAMES.json` 重建身份核对表 `INVENTORY_SUPPLEMENTAL46_KEYS.csv`：每个原固定 A 配对其**原 B 视频**的归档帧并去掉 A 自身。分母依次为 Ip20 9、IIa14 9、Is48 10、Ip62 9、Ip56 9，共 46，其中旧五对 5、扩展 B 41。所有 46 个键均落在正式 2,698 对冻结表，记录实际 graph_id 与索引。

这份表是可验证的身份重建，尚不能声称与未取得的随包 CSV 做过逐键/数值对照，也没有在此计算或声称 24/46、22/41 SIFT 通过。这些参考通过数应由求解方使用重建键核对，并明确补充原件未取得这一限制。
