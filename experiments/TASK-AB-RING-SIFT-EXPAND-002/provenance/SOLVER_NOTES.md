# 批量求解适配说明

`code/solve_batch.py` 导入 001 的冻结 `sift_pose.py`，启动时核验 SHA-256 `bc36c8e1ec0dadee38e7e3b4dcd8b31101a3416c69bc8f39e526193f02c711e4`、原特征模块哈希及完整配置。没有改变 matching、training_seed、reconstruct、diagnostics、metric_scale 或其参数。

## 执行边界

- 原五对先在新目录 `local_results/regression001` 冻结输入并重跑。`metrics/POSE_REGRESSION001.json` 比较两例成功、三例原因、注册/验证计数、逐相机诊断、公制位姿/尺度，以及所有原始无尺度 NPZ 数组。
- 新样本只读取 `provenance/FROZEN_COMPLETE.json` 确认后的 GRAPHS/PAIRS 哈希。图的帧顺序、候选边顺序直接沿用清单，不依结果重排。
- 求解输入经 `sanitized_graph` 仅保留原 RGB 路径/哈希、视频和帧身份、K、候选边。Ring 位姿、真实 Mask、HERO、目标评分均不传入求解函数。
- 每个图的无尺度解只运行一次；两进程仅并行不同图，不改变每图种子、预算或 OpenCV 线程数。每图实际状态、耗时、原始输出及哈希保存在 `local_results/graphs/<graph_id>`。
- 每对在完成无尺度求解后调用原 001 `metric_scale`。锚点仍为 A 视频原选帧中排除当前目标 B 后的最早和最晚帧。只读这两个 A 侧历史局部相机的基线；不读 B 视频冻结位姿来校正尺度或求解。

## 四阶段状态

`metrics/PAIR_POSES.json` 分列已注册 A/B、留出几何通过 A/B、尺度有效/公制位姿状态；渲染状态初始为 `NOT_RUN`，交由渲染阶段独立填写。没有公制位姿时矩阵为 null，不能解释成零位姿或零误差。

缺原始跨视频候选边时，图可保留已有视频内求解诊断，但对应跨视频对另记 `INPUT_MISSING_CROSS_CANDIDATES`，不把输入缺失计作 RGB 算法失败。出现数值/工程异常则保存完整异常和回溯，不静默跳过该图。

图列表包含视频图和采集组图，同一真实相机可出现于两种求解上下文。不得把 118 个图的 frame_attempted 直接相加解释为独立视频、采集组或物理样本数。原定位图的 Ring-first 也使用 RGB；Ring 历史可用与历史 Q1 几何诊断需分栏。

留出 RGB 轨迹和 F-RANSAC 预处理仍共享特征，与 001 相同；它们不是人工核验的独立非环对应点。

## 随包 46 对核对

本机未找到任务书提及的两个 CSV 原附件。`code/audit_reference46.py` 用原五例的归档 `FRAMES.json`，按原 B 视频筛选目标并排除 A，重建 9+9+10+9+9=46 个已在全量冻结清单中的配对键。该键集已与独立清册脚本的重建结果逐键一致。

脚本明确标记为归档子集重建，不能称与未提供的 CSV 逐字节或逐键核对。它核对任务书给出的 24/46 公制成功和 22/41 新 B 成功总数；不用于全量样本选择或投影排名。
