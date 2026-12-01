# 已核实的本地实验与代码入口

以本机已有、能复现的受控实验为首选。下面是可定位的历史入口，本索引没有验证执行机当前挂载情况。先查 `asset_index/known_assets.json` 的路径及哈希；路径迁移时以文件名、已有工作树、来源记录和哈希恢复。有其他已保存的多模型、多摆位实验时，优先选更符合本轮问题的场景。历史配准、SDF 求解器的超参数和验收阈值只说明旧实验条件。

| 本轮用途 | 已核实的位置 | 可用边界 |
|---|---|---|
| 主体增厚/减薄是否被正确恢复 | 本地历史根 `/home/liu/ring_first_3d_e4_sdf_localization`，子目录 `experiments/E4-SDF-LOCALIZATION-BLENDER-001/runs/SAME_KERNEL_BIDIRECTIONAL_001/cases/{A_expansion,B_contraction}`。已有同一初始场、相机、Ring CAD、原渲染、核验和目标网格。 | 两例均为 IIa6.5/R10 的历史控制；观测 01/03/05 拟合、00/04 留出。旧方法在扩张例整物 IoU 已达 0.9958，峰值扩张只恢复约 42%。这给本轮提供有辨别力的输入；换上当前方法后重新测量。 |
| 同一息肉在双视频的可见关系及理想深度 | 本地历史工作树 `/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-VIRTUAL-REG-001`，子目录 `experiments/TASK-V6-VIRTUAL-POLYP-REGISTRATION-001`；历史产物 `runs/RUN_001`，`inputs/VIEW_SOURCES.json`、`canonical_ring.npz`、`virtual_GT.npz`。 | 原 G01 场景是 Ip12/R10，004/005 共 16 FIT、8 留出。RGB、mask、轴深度和网格可查，深度标记为合成代理。历史 V1/V2 包含相机/坐标扰动；同一个模型随所有相机一起变换，不能当作新摆位。 |
| 从已有作者原件中选不同模型 | 012 的毫米导出登记在 `experiments/TASK-V6-R1-MULTIVIEW-ELLIPTICAL-GROWTH-012/evidence/BLENDER_EXPORTS012.json`；本包索引列出 Ip20、Ip8.8、Ip5.6 的原件、导出与 SHA。 | 优先读 `ORIGINAL_BLENDER_GT_MM.npz`。这些导出证明有模型，不证明现成摆位或部件标签齐全。Ip8.8/R10 的原件身份有同名跨 Ring 限制。缺柄部标签时，可冻结人工标注或区域评价规则、注明误差；不要反过来用 015 的橙色面定义真值。 |

历史依据：[Blender 对照复现说明](https://github.com/zheng1524/ring-first-3d/blob/eb98f6026474d06cc55c73d3d12b3fec74b36774/experiments/E4-SDF-LOCALIZATION-BLENDER-001/runs/SAME_KERNEL_BIDIRECTIONAL_001/REPRODUCE.md) · [双视频受控资产表](https://github.com/zheng1524/ring-first-3d/blob/537c20701f6a7a8f2de150a87357195e0d5118a0/experiments/TASK-V6-VIRTUAL-POLYP-REGISTRATION-001/ASSET_REUSE.csv) · [作者原件与毫米导出](https://github.com/zheng1524/ring-first-3d/blob/c4ba833ab78cf84c0f2a3577be371f602d643147/experiments/TASK-V6-R1-MULTIVIEW-ELLIPTICAL-GROWTH-012/evidence/BLENDER_EXPORTS012.json)

## 在当前仓库定位真实生产路径

以下路径均相对 015 科学提交。已安装其他 worktree 时可在相应提交执行 `git show <提交>:<相对路径>` 快速定位。

| 要检查的环节 | 入口及证据 |
|---|---|
| 先弄清输入从哪里来 | `experiments/TASK-V6-R1-POSE-AND-STALK-HYPOTHESES-015/code/context015.py`、该实验下的 `qa/strict_entry015.py`及 `runs/<组>/<配置>/SOURCE.json`。来源哈希用于对账。 |
| 主体的面选择、法向更新和裁决 | 008 实验 `TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008/code/search008.py`；014 实验 `TASK-V6-R1-LOCAL-BODY-AND-STALK-014/code/{regions014,candidates014,acceptance014}.py`。 |
| 历史正向对照 | `experiments/TASK-V6-R1-HISTORICAL-STALK-GROWTH-013/runs/GP_Ip_8.8mm_closed_R10_single_refY/JOINT/` 下的 `RESULT.json`、`P2.npz`、`candidate_01/{CANDIDATE.npz,MAPPING.json,SWEEP.npz}`。P1 回放来源看相应 SOURCE。 |
| 新柄的构造、深度排序、入围与验收 | 015 的 `code/{hypotheses015,hero015,accept015}.py`。真实对照看 Ip20/005 的 `EXPANDED_05`、Ip10.3/JOINT 的 `EXPANDED_07` 与 `IP103_FIXED_WINDOWS.csv`。特别核查生成时是否只有直线，及任一候选的 HERO 冲突是否改变其他候选的排序。 |
| 队列与既有结果 | `experiments/TASK-V6-R1-MULTIVIEW-ELLIPTICAL-GROWTH-012/code/cohort012.py`；015 的 `evidence/{RESULTS.csv,ACTUAL_ATTACHMENT_AUDIT.csv,FRAME_SUMMARY.csv}`、各配置 `RESULT.json`。 |

[013 正向对照](https://github.com/zheng1524/ring-first-3d/blob/c4ba833ab78cf84c0f2a3577be371f602d643147/experiments/TASK-V6-R1-HISTORICAL-STALK-GROWTH-013/runs/GP_Ip_8.8mm_closed_R10_single_refY/JOINT/RESULT.json) · [015 科学报告](https://github.com/zheng1524/ring-first-3d/blob/c4ba833ab78cf84c0f2a3577be371f602d643147/experiments/TASK-V6-R1-POSE-AND-STALK-HYPOTHESES-015/TECHNICAL_REPORT.md)

## 包内证据的身份

- `figures/015_body_overview.webp` 是用户提供的 015 正式网格总览。核对 Ip20/005 的细直杆、Ip5.6/004 的微小外伸和 Ip8.8/JOINT 的主体输出。两固定视角按格缩放，橙色代表扫掠材料。
- `figures/014_Ip103_visibility.png` 复算同一候选在 004/1015 和 005/1085 的首交关系，为遮挡对照提供参考。
- `pilot/` 是此前已运行的两个几何小对照，含可复跑代码与逐帧记录。它们说明轮廓对局部变化可能不敏感。正式运行仍以本机原实验、统一上游和当前算法为准。

核心身份：Ip8.8/JOINT 的 013 P2 SHA256 为 `fbd464f690fd7fd2a69b5ffc1987f8fdcc35a588ef7314b0e09b2e009f73a4cc`，014/015 的 P2 同为 `22710dab706b0f0a8baef8894144b3ba876486ebf635fba933b99e4b6d234a06`，共同 P1 为 `92bdb6b776227ec76b367f3d21ba3c5cea51b0d8fbf00c2c268e6d0b35734ca7`。
