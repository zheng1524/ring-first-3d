# 实验 1B：实现与解释边界

所有代码及新输出均位于独立克隆。此模块不写原仓、历史缓存或 DXY；旧资产仅读取。

## 输入与冻结

- 每个同视频病例沿用 R1 `ORIGINAL_VIEW_POOL.json` 的 22 张原定位输入，候选边直接读取 `observations/FULL_pairs005.npz` 的 59 条有序边；不使用 Ring 连通分量筛选后的边。
- Is48 两个原视频合计 44 张；在 118 条原视频内候选边外，仅添加 M4 `FRAMES.json` 与 `tracks/observations/pairs005.npz` 中实际存在的 64 条跨视频候选边。不是对 44 张重新做全配对。
- 所有 RGB 文件哈希、来源、原帧号、K、候选关系和固定尺度锚点在运行前写入 `POSE_INPUTS_<case>.json`。求解前重新构建并逐字段核对清单；原帧序号须已升序、全组 K 完全相同。
- 尺度锚点统一取 A 视频原选帧中排除目标 B 后的最早与最晚帧；从其冻结 A 视频局部相机包读一个基线长度。锚点即使求解失败也不替换。除这一个事后尺度外，solver 不接受冻结位姿。

## 实际执行链与方法差异

R1 的 `FRONTEND_KERNELS.json` 记录提交 `29874fe61f59c429fb83d2377ab707c847992ef8`，实际执行 `track005.main`、`local_ring_sfm.initialize/triangulate_training/BA`。因此 Ring-first 自身已经使用 RGB SIFT：6000 特征、互向 ratio 0.72，并使用 Ring Mask 排除环像素、标签类别一致性过滤、图像边缘与高亮过滤。

本次复用 `ring_first_3d.mainline.native.rgb.features` 与 `mutual`，只传原始 RGB 和全零标签占位数组。零标签只满足复用函数的返回接口，匹配不读其类别；没有输入任何真实 Mask/CAD/冻结位姿。必要差异是移除原 Ring/组织标签过滤。固定 K、SIFT6000/ratio0.72、soft-L1 重投影损失、尺度无关几何阈值和 60 次 BA 上限沿用通用设置。原 Ring 初始化、Ring 残差和依赖原 Ring 位姿的公制时间先验不适用于 RGB-only，均不使用。

原代码搜索发现现有 PnP 使用冻结三维地标，现有局部 BA 使用 Ring 残差，不能直接称 RGB-only。本任务因此增加最小适配器：原候选边 SIFT/F 验证、训练轨迹 essential 初始化、DLT 三角化、PnP 添加相机、固定 K 的联合相机/点重投影 BA。没有复制或修改主线函数。所有病例使用同一算法、阈值和种子 `20261020`；seed 为原候选顺序中首个合格训练边，不按投影评分或 B Mask 选解。

## 成功判据与留出含义

- 初始 essential：至少 15 个正深度内点，正深度比例至少 0.6，中位视差至少 0.5 度，p95 重投影不超过 6 px。
- 相机 PnP：至少 12 个内点，正深度比例至少 0.95，中位误差不超过 3 px，p95 不超过 6 px。
- 每五条连通轨迹留出一条；留出轨迹不参与 essential seed、PnP、BA。每相机至少 8 个留出诊断，正深度比例至少 0.95，中位误差不超过 3 px，p95 不超过 6 px。A、B 和两个固定尺度锚点均须通过，才输出公制投影位姿。
- 留出仍共享 F-RANSAC 的特征预处理，不是经过人工核验的独立非环对应点。此类独立标注项保持 NA，不用上述 RGB 轨迹冒充。
- 求解器成功返回矩阵、图的 appearance 连通、通过最终几何判据是三个不同状态。BA 的数值终止状态与几何判据分别保存。
- 公制输出明确标记为“借用 A 侧尺度的 SIFT”。冻结 HERO 曲面本身仍依赖原 Ring-first 位姿，不能将此条件位姿替换描述为纯 SIFT 端到端重建。

## 审核修复

最初开发运行的 seed 曾在留出划分前使用所有匹配。该轮完整输出保存在 `local_results/poses/development_seed_leakage`，不进入正式比较。修改为训练轨迹 seed，并添加 `test_seed_cannot_use_held_only_tracks` 回归测试后，全五例按同一配置重跑。F 几何预处理共享的限制保留在结果字段，没有宣称独立非环验证。

## 文件接口

每例 `local_results/poses/<case>/RESULT.json` 给出原始无尺度文件、逐相机验证、所有 appearance 图分量、A/B 及尺度锚点、失败原因、源和输出哈希。只有 `SUCCESS_BORROWED_A_SIDE_SCALE` 才提供 `B_c2w_in_A_mm`：用冻结 A 网格先转到 A 相机坐标，然后直接用该 B c2w 投影。失败例保留原始无尺度相机，不借用 B 冻结位姿补齐。

`MATCHES.npz` 保存每条候选边对应点及 F/E 内点；`EDGES.json` 保存匹配数、训练 seed 诊断和几何失败原因；`MATCH_DIAGNOSTIC.png` 展示固定第一候选及最多 F 内点候选（仅用于失败诊断，未用于重新选 seed）。
