# TASK-V6-R1-FAST-BROAD-ROOT-GROWTH-011 技术报告

## 范围与冻结

本轮为四个配置、三个独立物理组的 pilot；Ip12/005 与 Ip12/004 是同一物理组的不同观测配置。008 的 P0/P1、RAW 相机、Ring CAD、HERO 与 FIT/HOLDOUT 身份经原缓存核验。009/010 只读对照，没有用其候选网格热启动。预测选择只使用 FIT；HOLDOUT 与 GT 在预测冻结后评估。008 上游缓存核验可读取 HOLDOUT 元数据，但不向 011 选择器提供 HOLDOUT 证据。

预测冻结 SHA-256：`81b4c83a034701ceb6045526549948a55550e0058811ce3a7ee81c1efdc37be7`；源 008 冻结：`0c6009efac9343d5d21f49eab5bf561d529f3c45f22779d7e2b8edada4b5196e`；源 009：`48c9414b64c3243d55745dec6c54d84a01b9e55ee41ec253bf5da5db0782e9bb`；源 010：`7c46cbbf0618048de8e9539ed5864138ed2aa9d1ae10f5c6187e4fd7510ea9ab`。冻结含 72 个本地文件哈希。

## 方法

从 FIT 已知缺口反投影得到 P1 材料附着邻域，合并空间等价根；不以 009 top-2 或 ≥4 视角作为入口硬门。每根四个参数化双半轴形状，A级最多五根/二十形状，128 px P1 投影缓存、已知区域 FN/FP 与真正新面补缺。B级最多两个不同根，按 35/70/100% 样条外伸试探；仅最终最多两名做原生 FIT 和完整物理。所有阈值在 HOLDOUT/GT 前写入 `PROTOCOL.md`。

净收益按 P1→候选计算，视频先均衡、每视频按 15° 独立方向箱汇总。通过要求两个相隔 ≥20° 且有新面补缺的正收益箱、整体净收益 >0、最差箱 ≥−0.02、可靠已知背景新增 FP ≤目标像素 4%，并通过原生 FIT 与 Ring/网格物理门。单帧轻微下降允许；方向箱的 `UNSUPPORTED_UNCERTAIN` 专指原根点种子视角支持不足，真实投影产生的 FN/FP 与新面补缺仍单独记录，不把它当作反证。外露长度用冻结 Body SDF 上样条首次出界后的弧长，出口不可唯一判定时记 `NOT_EVALUABLE`。

## 结果总表

| 配置 | P2 状态 | 根/A/B/最终 | 候选外露 mm | 接受外露 mm | 新面 | 投影/Boolean | 秒（010 秒） |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 005 (3) | ACCEPTED_CONNECTED_GROWTH | 12/20/6/2 | 1.306 | 1.306 | 480 | 30/0 | 88.2 (1238.9) |
| 004 (4) | ACCEPTED_CONNECTED_GROWTH | 21/20/6/2 | 1.323 | 1.323 | 480 | 30/0 | 87.2 (4202.6) |
| JOINT (2) | NO_ACCEPTED_GROWTH | 24/20/6/2 | 1.341 | NOT_APPLICABLE | 0 | 30/0 | 173.1 (4440.4) |
| JOINT (1) | A_ONLY_NO_RELIABLE_GAP | 2/8/0/0 | NOT_EVALUABLE | NOT_APPLICABLE | 0 | 9/0 | 3.4 (0.7) |

每配置预算按 FIT 视频数 ×1200 秒计；各例均未触及时间上限。上表时间含输入缓存核验和阶段检查，010 为其冻结结果记录的原运行耗时，工作量不同，仅供计算成本参考。A级投影缓存命中及每候选参数见 `evidence/RESULTS.csv`、各例 `A_CANDIDATES.json`/`B_PROGRESS.json`。

## 每例判定与独立评价

### GP_Ip_12.0mm_closed_R10_single_refY / 005（索引 3）

P2=`ACCEPTED_CONNECTED_GROWTH`；A 根 12、形状 20，B 6、最终 2；P2 新材料面 480。
接受 候选：根 4，首次出界外露 1.306 mm；原生 FIT P1→候选视频均衡净收益 +0.00576，正向新面方向箱 2，最差箱 +0.00324；候选判定原因 无。
物理门原因 无；Boolean 调用 0。
独立 FCL 审计 `PASS`；新增 sweep 接触 0，新增空间接触 0；既有碰撞仍按原值记录，不宣称无 Ring 接触。
GT 固定尺度独立刚体对齐：P0→P2 对称均值 0.3909→0.3672 mm，P95 0.8307→0.8256 mm，0.5 mm GT 覆盖 0.8085→0.8230。P2 固定 P0 位姿均值 0.3940 mm；体积 `NOT_EVALUABLE_CAP_SEMANTICS`。
原生 FIT 平均 IoU P1→P2 0.95115→0.95470；HOLDOUT 0.95041→0.95130。

### GP_Ip_12.0mm_closed_R10_single_refY / 004（索引 4）

P2=`ACCEPTED_CONNECTED_GROWTH`；A 根 21、形状 20，B 6、最终 2；P2 新材料面 480。
接受 候选：根 3，首次出界外露 1.323 mm；原生 FIT P1→候选视频均衡净收益 +0.00572，正向新面方向箱 2，最差箱 -0.00270；候选判定原因 无。
物理门原因 无；Boolean 调用 0。
独立 FCL 审计 `PASS`；新增 sweep 接触 0，新增空间接触 0；既有碰撞仍按原值记录，不宣称无 Ring 接触。
GT 固定尺度独立刚体对齐：P0→P2 对称均值 0.3886→0.3403 mm，P95 0.8627→0.9725 mm，0.5 mm GT 覆盖 0.7747→0.8505。P2 固定 P0 位姿均值 0.3641 mm；体积 `NOT_EVALUABLE_CAP_SEMANTICS`。
原生 FIT 平均 IoU P1→P2 0.90649→0.91369；HOLDOUT 0.90788→0.91431。

### GP_Ip_10.3mm_closed_R5_single_refY / JOINT（索引 2）

P2=`NO_ACCEPTED_GROWTH`；A 根 24、形状 20，B 6、最终 2；P2 新材料面 0。
最佳 PROVISIONAL 候选：根 0，首次出界外露 1.341 mm；原生 FIT P1→候选视频均衡净收益 -0.00153，正向新面方向箱 2，最差箱 -0.01198；候选判定原因 ['CONSISTENT_OBJECTIVE', 'GP_Ip_10.3mm_closed_R5_single_refY_005/raw_000000:RELIABLE_P0_FLOOR', 'GP_Ip_10.3mm_closed_R5_single_refY_005/raw_000723:RELIABLE_P0_FLOOR', 'INSUFFICIENT_INDEPENDENT_NEW_FACE_GAP_RECOVERY', 'NONPOSITIVE_P1_VIDEO_BALANCED_NET']。
物理门原因 无；Boolean 调用 0。
独立 FCL 审计 `NO_ACCEPTED_NEW_GEOMETRY`；新增 sweep 接触 0，新增空间接触 0；既有碰撞仍按原值记录，不宣称无 Ring 接触。
GT 固定尺度独立刚体对齐：P0→P2 对称均值 0.4004→0.3997 mm，P95 0.8136→0.8185 mm，0.5 mm GT 覆盖 0.6643→0.6627。P2 固定 P0 位姿均值 0.4000 mm；体积 `NOT_EVALUABLE_CAP_SEMANTICS`。
原生 FIT 平均 IoU P1→P2 0.93711→0.93711；HOLDOUT 0.94589→0.94589。

### GP_IIa_4.5mm_closed_R10_single_refY / JOINT（索引 1）

P2=`A_ONLY_NO_RELIABLE_GAP`；A 根 2、形状 8，B 0、最终 0；P2 新材料面 0。
A级最强候选净收益 -0.01737；没有正向新面独立方向证据，停止 B 级。P2=P1；不得把两个弱根写成零种子。
独立 FCL 审计 `NO_ACCEPTED_NEW_GEOMETRY`；新增 sweep 接触 0，新增空间接触 0；既有碰撞仍按原值记录，不宣称无 Ring 接触。
GT 固定尺度独立刚体对齐：P0→P2 对称均值 0.2034→0.2026 mm，P95 0.5659→0.5645 mm，0.5 mm GT 覆盖 0.8552→0.8540。P2 固定 P0 位姿均值 0.2018 mm；体积 `NOT_EVALUABLE_CAP_SEMANTICS`。
原生 FIT 平均 IoU P1→P2 0.92837→0.92837；HOLDOUT 0.93613→0.93613。

## 解读与失败保留

Ip12/005 与 /004 各接受一段约 1.3 mm 外露生长，原生 FIT 与 HOLDOUT 轮廓有小幅增益；两者为同一物理组，不能计作两组独立成功。005 固定 P0 位姿 GT 均值略变差；004 独立对齐 P95 变差，故不能宣称 GT 全面改善或完整解剖柄恢复。Ip10.3 两段视频的最终候选因独立新面方向不足、净收益或可靠 P0 地板未过而保留 PROVISIONAL，P2=P1。IIa4.5 有两个弱根但 A 级证据均不成立，保留 A_ONLY 结果。

源 008/009/010 的 GT 是 Blender 真形状参考，部署相机/Ring 位姿未知。刚体对齐指标仅测形状；固定 P0 对齐也不是视频级端到端位姿精度。Cap/solid 语义不一致的体积记 `NOT_EVALUABLE_CAP_SEMANTICS`。不以 GLB 美观代替精度、覆盖或 CAD。

工程失败：初次 B 级调用缺少旧接口 `r9` 别名，失败完整账保留在 `evidence/ENGINEERING_FAILURE_R9_CONTRACT.json`，修正后重跑；初次冻结缺 `parent_freeze_sha256`，GT 适配器在读取 GT 前拒绝，旧冻结保留 `evidence/INVALID_FREEZE_SCHEMA.json`，修正后预测冻结并完成 GT。没有把失败写作零改善。

## 文件与重跑

`gallery/index.html` 提供每例 A 概览、候选多视角及对齐 GT 图。`evidence/RESULTS.csv`、`PIXEL_EVIDENCE.csv`、`DIRECTION_BINS.csv`、`GT_PAIRED.csv`、`CAD_PAIRED.csv` 给出精确数值。每例 `ROOTS.json`、`A_CANDIDATES.json`、`B_PROGRESS.json`、`GROWTH.json`、`RESULT.json` 是审查入口。完整预测网格 NPZ 与原始大资产仅保留本地；精选图和小表提交。

在同一来源与环境下重跑（以下 `$SRC` 是只读 008/009 冻结 worktree）：

```bash
PY=experiments/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008/code/python008.sh
C=experiments/TASK-V6-R1-FAST-BROAD-ROOT-GROWTH-011/code
bash "$PY" "$C/run011.py" --source-root "$SRC" --index 3 --stage A
bash "$PY" "$C/run011.py" --source-root "$SRC" --index 3 --stage B
bash "$PY" "$C/run011.py" --source-root "$SRC" --index 4 --stage A
bash "$PY" "$C/run011.py" --source-root "$SRC" --index 4 --stage B
bash "$PY" "$C/run011.py" --source-root "$SRC" --index 2 --stage A
bash "$PY" "$C/run011.py" --source-root "$SRC" --index 2 --stage B
bash "$PY" "$C/run011.py" --source-root "$SRC" --index 1 --stage A
bash "$PY" "$C/run011.py" --source-root "$SRC" --index 1 --stage B
bash "$PY" "$C/audit011.py" --source-root "$SRC"
bash "$PY" "$C/freeze011.py" --source-root "$SRC"
bash "$PY" "$C/gt011.py" --source-root "$SRC"
bash "$PY" "$C/holdout011.py" --source-root "$SRC"
bash "$PY" "$C/postgallery011.py" --source-root "$SRC"
bash "$PY" "$C/summarize011.py"
```

已有结果上重跑会触发防覆盖保护；需在全新 011 输出目录或独立 worktree 运行。预测冻结后不得修改预测代码与冻结文件。
