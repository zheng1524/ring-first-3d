# TASK-AB-RING-SIFT-PARITY-003 修正报告

## 新结果

- 真正新增34组、2268对：Ring冻结公制位姿 2000 对，主线曲面渲染 2000 对；SIFT公制位姿 549 对，独立HERO后渲染 530 对。
- 跨视频独立曲面共同渲染前三：GP_Ip_9.7mm_closed_R5_single_refY 44/44；GP_Ip_8.8mm_closed_R5_single_refY 21/44；GP_Ip_12.0mm_closed_R5_single_refY 11/44。
- 最大分歧：`GP_Ip_12.0mm_closed_R5_single_refY_004__A569__to__GP_Ip_12.0mm_closed_R5_single_refY_005__B67`，D_image=0.7352；真实B IoU：Ring=0.5489，SIFT=0.2758。

## 修正内容与复用边界

Ring结果直接读取冻结R1/M4主线，不重新推理。取消旧五例单独读取带轴向修正展示曲面的分支。SIFT不再共享Ring深度、网格或可信面片，而用自己的相机重新调用原HERO入口；两法各自的曲面可有不同深度、顶点及可信面片数量。
复用原run_mvs005_supported.main、官方loader和相同权重；fp16、refine1、fast_cost_volume=False、K主点+0.5、mm到m均不变。原生352行深度按主线线性映射回360行，调用原v6_common.depth_mesh，再调用R1快照mapped_input_for_source和classify_native，取原F[state==0]。纹理取HERO参考帧A的真实RGB，B图仅在预测保存后评分；不借用Ring曲面的纹理采样位置。
主结果恢复原renderer的CAD首次命中规则。两法使用同一冻结世界CAD，仅相机不同；不再将B CAD反变换到B相机后贴回每个方法。跨视频CAD在M4冻结共同坐标中转换，是显式共同几何先验。无CAD结果单独作为敏感性，不能称为完整主线。
保持002原2698配对、62个A、原四帧支持身份、SIFT图和接受门限。相机仍是上一轮冻结SIFT解；它和Ring解算法不同是保留的相机路线差异。每对一个A侧基线尺度与一次全图A坐标规约，无逐视频定尺度、B位姿校正或ICP。

## 主线复现与HERO新执行

预冻结 81 个独立HERO元组，对应 614/2698 对；662对原SIFT公制位姿中其余48对原支持相机未通过，保留NOT_EVALUABLE，不重选支持。执行结果：{'SUCCESS': 81}。
Ring元组只作适配器smoke：新推理native深度逐元素exact，raw mesh拓扑和float32顶点exact，Trusted原面片编号exact；正式Ring仍读取旧冻结产物。见[smoke](metrics/HERO_SMOKE.json)、[HERO逐任务](metrics/HERO_RESULTS.json)、[输入冻结](provenance/INPUT_FREEZE.json)。

## 完整分母与阶段

| 子集 | 配对分母 | Ring公制 | SIFT公制 | Ring渲染 | SIFT独立曲面渲染 | 共同渲染 | D可评 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 全部 | 2698 | 2430 | 662 | 2430 | 614 | 614 | 614 |
| 新增采集组 | 2268 | 2000 | 549 | 2000 | 530 | 530 | 530 |
| 旧五组新增B | 425 | 425 | 111 | 425 | 82 | 82 | 82 |
| 同视频 | 1296 | 1272 | 563 | 1272 | 528 | 528 | 528 |
| 跨视频 | 1402 | 1158 | 99 | 1158 | 86 | 86 | 86 |
| 独立B | 2512 | 2244 | 580 | 2244 | 536 | 536 | 536 |
| 父帧完全分离 | 1059 | 1059 | 112 | 1059 | 98 | 98 | 98 |

全部39组、79去重视频；无合格A的4组继续留在组覆盖分母，35个有A组用于组内比例平均。帧对不是独立实物，26个命名物理设计不代表26个已核实独立样本。Ring为历史可用，Q1严格子集与主可用性分开；BA达预算不等于收敛。失败原因保留在[逐对指标](metrics/PAIR_METRICS.csv)和[组汇总](metrics/GROUP_SUMMARY.csv)。

| 方法 | 39组至少1渲染 | 跨视频组/39 | 有A组等权渲染率 |
| --- | --- | --- | --- |
| Ring_first | 35 | 27/39 | 0.8574 |
| SIFT | 19 | 4/39 | 0.2209 |

## 独立B主分析：相同配对与公共像素

| 指标 | 共同分母 | Ring均值 | SIFT均值 | Ring较优 | SIFT较优 | 相同 | 缺失 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| IoU | 536 | 0.8325 | 0.8053 | 361 | 173 | 2 | 0 |
| target_coverage | 536 | 0.8384 | 0.8137 | 356 | 177 | 3 | 0 |
| predicted_outside_target_pixels | 536 | 81.1213 | 141.4907 | 245 | 189 | 102 | 0 |
| shared_B_RGB_MAE_0_255 | 536 | 20.4276 | 20.3048 | 269 | 267 | 0 | 0 |

## 与上轮在同一批成功帧对上的比较

| 条件 | 方法 | 共同帧对数 | IoU均值 | 覆盖均值 |
| --- | --- | --- | --- | --- |
| 002固定Ring曲面、无CAD | Ring_first | 614 | 0.8341 | 0.8419 |
| 002固定Ring曲面、无CAD | SIFT | 614 | 0.7334 | 0.7706 |
| 003独立曲面、无CAD敏感性 | Ring_first | 614 | 0.8338 | 0.8418 |
| 003独立曲面、无CAD敏感性 | SIFT | 614 | 0.8209 | 0.8321 |
| 003独立曲面、主线CAD主结果 | Ring_first | 614 | 0.8352 | 0.8409 |
| 003独立曲面、主线CAD主结果 | SIFT | 614 | 0.8082 | 0.8161 |

这张表将独立曲面变化和恢复CAD规则分开显示；旧五例还取消了非R1的轴向展示修正。不能把所有数值变化都归因于SIFT定位本身。

## 最大分歧与可视化

A=GP_Ip_12.0mm_closed_R5_single_refY_004/569 → B=GP_Ip_12.0mm_closed_R5_single_refY_005/67。B未进入A父帧=True；A/B父帧完全分离=True；U/I=15406/4411；轮廓/纹理贡献=0.7137/0.0216。
| 方法 | 预测像素 | 交集/目标像素 | IoU | 越界 | 本法交集RGB MAE | 两法公共RGB MAE |
| --- | --- | --- | --- | --- | --- | --- |
| Ring_first | 10361 | 10136/18240 | 0.5489 | 225 | 31.4778 | 27.6183 |
| SIFT | 9456 | 5987/18240 | 0.2758 | 3469 | 42.3820 | 38.9592 |

[Ring_first完整六宫格：GP_Ip_12.0mm_closed_R5_single_refY_004__A569__to__GP_Ip_12.0mm_closed_R5_single_refY_005__B67](figures/maxima/GP_Ip_12.0mm_closed_R5_single_refY_004__A569__to__GP_Ip_12.0mm_closed_R5_single_refY_005__B67/Ring-first.png)

[SIFT完整六宫格：GP_Ip_12.0mm_closed_R5_single_refY_004__A569__to__GP_Ip_12.0mm_closed_R5_single_refY_005__B67](figures/maxima/GP_Ip_12.0mm_closed_R5_single_refY_004__A569__to__GP_Ip_12.0mm_closed_R5_single_refY_005__B67/SIFT.png)

overall：样本614；最大 `GP_Ip_12.0mm_closed_R5_single_refY_004__A569__to__GP_Ip_12.0mm_closed_R5_single_refY_005__B67`；D=0.7352。

new_groups：样本530；最大 `GP_Ip_12.0mm_closed_R5_single_refY_004__A569__to__GP_Ip_12.0mm_closed_R5_single_refY_005__B67`；D=0.7352。

independent_B：样本536；最大 `GP_Ip_12.0mm_closed_R5_single_refY_004__A569__to__GP_Ip_12.0mm_closed_R5_single_refY_005__B67`；D=0.7352。

cross_video：样本86；最大 `GP_Ip_12.0mm_closed_R5_single_refY_004__A569__to__GP_Ip_12.0mm_closed_R5_single_refY_005__B67`；D=0.7352。

主排名包含恢复的主线CAD可见性影响，不能将名次变化仅归因于HERO或相机。002的原D定义对应无CAD敏感性，本次也单独完整计算。

无CAD敏感性最大（614对）：`GP_Ip_12.0mm_closed_R5_single_refY_004__A569__to__GP_Ip_12.0mm_closed_R5_single_refY_005__B67`，D=0.7459；见[无CAD完整排名](metrics/NO_CAD_RANKING.csv)。

[全部D排名](metrics/D_IMAGE_RANKING.csv) · [Top10](metrics/TOP10.csv) · [形状排名](metrics/SHAPE_RANKING.csv) · [全部39组跨视频排名](metrics/GROUP_RANKING.csv)

## 配准与限制

[GP_Ip_9.7mm_closed_R5_single_refY：各自独立曲面的配准与剖面](figures/registration/GP_Ip_9.7mm_closed_R5_single_refY.png)。共同来源身份 39/39，但几何分别由各自HERO生成；同一个A局部Y=1.1752 mm剖面。排除原因：{}。

[GP_Ip_8.8mm_closed_R5_single_refY：各自独立曲面的配准与剖面](figures/registration/GP_Ip_8.8mm_closed_R5_single_refY.png)。共同来源身份 41/42，但几何分别由各自HERO生成；同一个A局部Y=-2.1552 mm剖面。排除原因：{'PARENT_FAILED_SIFT_GEOMETRY_GATE': 1}。

[GP_Ip_12.0mm_closed_R5_single_refY：各自独立曲面的配准与剖面](figures/registration/GP_Ip_12.0mm_closed_R5_single_refY.png)。共同来源身份 23/42，但几何分别由各自HERO生成；同一个A局部Y=3.2463 mm剖面。排除原因：{'PARENT_FAILED_SIFT_GEOMETRY_GATE': 19}。

SIFT使用独立HERO深度和主线清理，但尺度仍借用A侧冻结基线，CAD及原样本/支持选择带有Ring先验。没有未参与求解的独立真实3D位姿/形状或非环组织标注，故只能报告条件重建/投影和跨视图一致性。没有训练、GT调参、ICP兜底或删除失败样本。

## 运行与交付

工作区 `/home/liu/ring_first_3d_ab_ring_sift_parity_003`；分支 `exp/AB-RING-SIFT-PARITY-003`。单命令：`bash experiments/TASK-AB-RING-SIFT-PARITY-003/run.sh all`。最终commit与远端验证在交付回执记录。

[原实验报告](../TASK-AB-RING-SIFT-EXPAND-002/TECHNICAL_REPORT.md) · [本地图表总览](index.html)
