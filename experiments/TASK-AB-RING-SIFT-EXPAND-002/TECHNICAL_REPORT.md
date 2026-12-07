# TASK-AB-RING-SIFT-EXPAND-002 技术报告

## 三个答案

- 真正新增的 34 个采集组中，Ring-first（冻结历史可用） 公制位姿可用 **2000/2268（88.18%）**，公制前景渲染完成 **2000/2268（88.18%）**；其中非空前景 2000 对。新增组有 A 的条件组数为 30/34，无 A 组保留在总体覆盖分母。
- 真正新增的 34 个采集组中，RGB-only SIFT（单一 A 侧基线定尺度） 公制位姿可用 **549/2268（24.21%）**，公制前景渲染完成 **549/2268（24.21%）**；其中非空前景 549 对。新增组有 A 的条件组数为 30/34，无 A 组保留在总体覆盖分母。
- 跨视频共同成功排序前三（按共同渲染对数、组内比例、固定组名）：Ip_9.7mm/R5：44/44；Ip_8.8mm/R5：21/44；Ip_6.2mm/R5：13/44。这是后续配准一致性检查的候选，不是独立真实三维精度排名。
- 最大投影分歧为 **GP_Ip_12.0mm_closed_R5_single_refY_004__A569__to__GP_Ip_12.0mm_closed_R5_single_refY_005__B0**：D_image=1.000000，1−IoU=1.000000，主要由轮廓贡献。真实 B 的 IoU 为 Ring 0.5259、SIFT 0.0012；两预测与真实 B 的同一公共像素 RGB MAE 为 Ring NA、SIFT NA（0 像素）。Ring 的 IoU 更高；共同像素纹理不可评，不把单一最大分歧例推广为整体优劣。

以上成功数来自不同层级的分母；一个视频的多个帧对不是独立样本。选择最大差异用于定位分歧，方法优劣须结合下文所有共同配对统计。

## 冻结输入与实验口径

清册为 39 采集组、79 个去重原视频、1,732 原定位帧、62 个固定 A、2,698 个有向配对。26 个形态＋标称尺寸名称身份不等于 26 个独立实物，独立物理样本数未核实。采集清册为38个双视频组与1个三视频组；M4 历史状态 27 共同坐标、8 仅单视频、4 无输出；35 组有 A，4 无 A 仍列组表。所有配对在新 SIFT/投影/排名之前冻结。

原五对完全保留；其余 A 在可信来源中取最接近所选定位帧时间中点者，同距按原帧号、source_id。B 枚举同采集组原定位帧并去掉 A；不跨 Ring 配置，不要求 B 有 HERO。旧五组新增 B 与真正新增 34 组分列。父帧键含视频身份，主独立 B 子集排除 A 父帧；普通 B 无父集写不适用。

主实验保持同一 A 相机局部可信形状、纹理、K 与原定位帧，只换相对位姿。RGB-only SIFT 复用原特征、互比率、候选边顺序、训练/留出、初始化与求解预算。无尺度图可复用，但每个 B 的尺度仅取 A 视频最早/最晚原选帧且排除 B，记录新的锚点与长度；缺锚点不能另选。无 B 位姿校正、逐视频独立定尺度或曲面 ICP。

**Ring-first 主口径是“历史可用”而不是本轮重新几何验证通过**。逐帧验证矩阵与来源一致性。保存的 Q1 只作严格敏感性子集；其 405/2,698 对与主历史可用 2,430/2,698 对不能互换，原 Ip56 就不在 Q1 双帧子集。两路线主评分均不加目标 CAD 遮挡，先保存未被真实 B Mask 裁剪的预测，再评分/装饰。

输入、接口、候选边恢复及物理样本限制见 [INVENTORY_NOTES](provenance/INVENTORY_NOTES.md)；原始视频、大网格/预测保留本地，公开清单记录路径和哈希。

## 阶段、覆盖与组等权汇总

| 方法 | 帧对分母 | 已注册/历史矩阵 | 几何通过¹ | 尺度有效/历史公制 | 渲染完成 | 非空前景 |
| --- | --- | --- | --- | --- | --- | --- |
| Ring_first | 2698 | 2430 | 405 | 2430 | 2430 | 2430 |
| SIFT | 2698 | 1939 | 1199 | 662 | 662 | 662 |

¹ Ring 几何列读取历史 Q1，并非主分析过滤器，因此 Ring 各列不是逐级包含关系；SIFT 几何列是原留出轨迹门限。渲染完成可包含空前景；双方都空时 D_image 不可评。

| 方法 | 39组总体至少1公制对 | 有A组条件覆盖 | 预列多视频组(≥2)至少1跨视频渲染 | 组等权公制比例 | 组等权渲染比例 | 等权参与组 |
| --- | --- | --- | --- | --- | --- | --- |
| Ring_first | 35/39（89.74%） | 35/35（100.00%） | 27/39（69.23%） | 0.8574 | 0.8574 | 35 |
| SIFT | 21/39（53.85%） | 21/35（60.00%） | 5/39（12.82%） | 0.2369 | 0.2369 | 35 |

组等权为每个有 A 组内的通过数/冻结配对数再平均；无 A 组没有可定义的帧对比例，单列在 39 组覆盖中，不以假设的零帧对分母混入均值。

| 子集 | 有配对组 | 分母 | Ring公制 | SIFT公制 | Ring渲染 | SIFT渲染 | 共同渲染 | D可评 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| all | 35 | 2698 | 2430 | 662 | 2430 | 662 | 662 | 662 |
| old_five_original_pairs | 5 | 5 | 5 | 2 | 5 | 2 | 2 | 2 |
| old_five_groups_added_B | 5 | 425 | 425 | 111 | 425 | 111 | 111 | 111 |
| old_five_groups_all | 5 | 430 | 430 | 113 | 430 | 113 | 113 | 113 |
| new_acquisition_groups | 30 | 2268 | 2000 | 549 | 2000 | 549 | 549 | 549 |
| same_video | 35 | 1296 | 1272 | 563 | 1272 | 563 | 563 | 563 |
| cross_video | 35 | 1402 | 1158 | 99 | 1158 | 99 | 99 | 99 |
| independent_B | 35 | 2512 | 2244 | 580 | 2244 | 580 | 580 | 580 |
| parents_disjoint | 28 | 1059 | 1059 | 112 | 1059 | 112 | 112 | 112 |
| B_parent_not_applicable | 35 | 618 | 350 | 45 | 350 | 45 | 45 | 45 |
| historical_Q1_both | 21 | 405 | 405 | 132 | 405 | 132 | 132 | 132 |

子集可能交叉，不能相加。完整失败阶段/原因与共同真实 B 统计保留在 [AGGREGATE.json](metrics/AGGREGATE.json)。

### 完整失败原因分母

| 方法 | 不可评原因 | 配对数 |
| --- | --- | --- |
| Ring_first | NO_HISTORICAL_RING_POSE | 268 |
| SIFT | A_OR_B_FAILED_HELD_RGB_GEOMETRY_GATE | 1323 |
| SIFT | FIXED_A_SCALE_ANCHOR_UNSOLVED_OR_INVALID | 486 |
| SIFT | INPUT_MISSING_CROSS_CANDIDATES | 176 |
| SIFT | NO_FROZEN_A_ONLY_SCALE_ANCHOR | 51 |

未删除失败；上表失败数与各方法主分母的差额一致。无 A 的4组属于来源缺失，不制造帧对失败数。

视频层级：79 个原视频均有至少一个历史 local 相机，SIFT 原单视频图有注册相机 79/79、至少一个留出几何通过相机 76/79。有固定 A 的 62 视频中，至少一对公制渲染成功的 A 视频为 Ring 62/62、SIFT 31/62；对79视频总体分别为 62/79、31/79。单视频图相机统计与跨视频配对成功不混用。

## 各组 SIFT 与跨视频配准

| 组 | A数 | 配对分母 | Ring/SIFT公制 | SIFT图注册/尝试 | 留出通过 | 分量 | 跨视频共同渲染/分母 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| IIa_14.0mm/R10 | 2 | 86 | 86/21 | 35/44 | 12 | 1 | 0/44 |
| IIa_14.0mm/R5 | 2 | 86 | 86/0 | 22/44 | 19 | 1 | 0/44 |
| IIa_22.0mm/R10 | 1 | 43 | 21/0 | 22/44 | 22 | 2 | 0/22 |
| IIa_22.0mm/R5 | 1 | 43 | 21/21 | 22/44 | 21 | 2 | 0/22 |
| IIa_4.5mm/R10 | 2 | 86 | 84/21 | 33/44 | 17 | 1 | 0/44 |
| IIa_5.2mm/R10 | 2 | 86 | 84/0 | 43/44 | 28 | 2 | 0/44 |
| IIa_9.5mm/R10 | 2 | 86 | 86/21 | 44/44 | 20 | 1 | 0/44 |
| IIa_9.5mm/R5 | 1 | 43 | 21/0 | 22/44 | 20 | 2 | 0/22 |
| Ip_10.3mm/R5 | 2 | 86 | 86/42 | 44/44 | 32 | 1 | 0/44 |
| Ip_12.0mm/R10 | 1 | 43 | 21/0 | 22/44 | 22 | 2 | 0/22 |
| Ip_12.0mm/R5 | 2 | 86 | 86/32 | 44/44 | 33 | 1 | 11/44 |
| Ip_2.9mm/R10 | 2 | 86 | 84/0 | 35/44 | 19 | 1 | 0/44 |
| Ip_2.9mm/R5 | 0 | 0 | 0/0 | 22/44 | 16 | 2 | 0/0 |
| Ip_20.0mm/R10 | 2 | 86 | 86/42 | 44/44 | 36 | 1 | 0/44 |
| Ip_4.0mm/R10 | 2 | 86 | 86/0 | 22/44 | 21 | 1 | 0/44 |
| Ip_4.0mm/R5 | 2 | 130 | 86/38 | 44/66 | 27 | 2 | 0/88 |
| Ip_4.7mm/R5 | 0 | 0 | 0/0 | 22/44 | 14 | 2 | 0/0 |
| Ip_5.6mm/R10 | 2 | 86 | 86/42 | 44/44 | 24 | 1 | 0/44 |
| Ip_6.2mm/R10 | 2 | 86 | 86/21 | 44/44 | 31 | 1 | 0/44 |
| Ip_6.2mm/R5 | 2 | 86 | 86/29 | 44/44 | 28 | 1 | 13/44 |
| Ip_6.4mm/R10 | 2 | 74 | 74/36 | 38/38 | 0 | 1 | 0/38 |
| Ip_7.1mm/R10 | 2 | 86 | 86/42 | 22/44 | 22 | 1 | 0/44 |
| Ip_8.8mm/R10 | 2 | 86 | 86/42 | 44/44 | 24 | 1 | 0/44 |
| Ip_8.8mm/R5 | 2 | 86 | 86/42 | 44/44 | 43 | 1 | 21/44 |
| Ip_9.7mm/R5 | 2 | 86 | 86/86 | 44/44 | 44 | 1 | 44/44 |
| Is_10.5mm/R10 | 2 | 86 | 80/19 | 37/44 | 19 | 1 | 0/44 |
| Is_10.5mm/R5 | 0 | 0 | 0/0 | 22/44 | 19 | 2 | 0/0 |
| Is_14.0mm/R10 | 0 | 0 | 0/0 | 19/44 | 14 | 2 | 0/0 |
| Is_14.0mm/R5 | 1 | 43 | 21/20 | 22/44 | 21 | 2 | 0/22 |
| Is_18.0mm/R10 | 2 | 86 | 66/0 | 34/44 | 20 | 1 | 0/44 |
| Is_18.0mm/R5 | 2 | 86 | 86/18 | 22/44 | 20 | 1 | 0/44 |
| Is_4.8mm/R10 | 1 | 43 | 21/0 | 12/44 | 9 | 2 | 0/22 |
| Is_4.8mm/R5 | 2 | 86 | 86/0 | 16/44 | 8 | 1 | 0/44 |
| Is_6.5mm/R10 | 1 | 43 | 21/0 | 22/44 | 6 | 2 | 0/22 |
| Is_7.0mm/R5 | 1 | 43 | 21/17 | 22/44 | 18 | 2 | 0/22 |
| Is_7mm/R10 | 2 | 86 | 86/0 | 44/44 | 15 | 1 | 0/44 |
| Is_8.8mm/R10 | 2 | 86 | 86/10 | 38/44 | 31 | 1 | 10/44 |
| Is_8.8mm/R5 | 2 | 86 | 86/0 | 44/44 | 23 | 1 | 0/44 |
| Is_9.79mm/R10 | 2 | 86 | 70/0 | 6/44 | 5 | 1 | 0/44 |

相机统计每组只取一次完整组图，不叠加重叠的视频图。无 A 仍可报告定位。缺原跨视频候选的组只消费保存的原视频边，不构造新跨边；该输入缺失状态在 GROUP_SUMMARY 保留。

[79视频分母表](metrics/VIDEO_SUMMARY.csv) · [完整组汇总](metrics/GROUP_SUMMARY.csv) · [全部39组原始跨视频排名](metrics/GROUP_RANKING.csv) · [同视频排名](metrics/WITHIN_VIDEO_RANKING.csv)

- Ip_9.7mm/R5：跨视频共同完成 44/44，其中 D 可评 44；展示对按 pair_id 字典序选择：`GP_Ip_9.7mm_closed_R5_single_refY_004__A532__to__GP_Ip_9.7mm_closed_R5_single_refY_005__B0`。[同视角/同剖面图](figures/registration/GP_Ip_9.7mm_closed_R5_single_refY.png)
- Ip_8.8mm/R5：跨视频共同完成 21/44，其中 D 可评 21；展示对按 pair_id 字典序选择：`GP_Ip_8.8mm_closed_R5_single_refY_005__A400__to__GP_Ip_8.8mm_closed_R5_single_refY_004__B123`。[同视角/同剖面图](figures/registration/GP_Ip_8.8mm_closed_R5_single_refY.png)
- Ip_6.2mm/R5：跨视频共同完成 13/44，其中 D 可评 13；展示对按 pair_id 字典序选择：`GP_Ip_6.2mm_closed_R5_single_refY_005__A506__to__GP_Ip_6.2mm_closed_R5_single_refY_004__B1017`。[同视角/同剖面图](figures/registration/GP_Ip_6.2mm_closed_R5_single_refY.png)

配准图使用两视频相同的局部可信曲面、相同观察方向、位置与单位；一视频一色。冻结 Ring/HERO 带有历史来源依赖，两法共享这一条件。不把曲面叠加或剖面一致性称为独立真实形状/位姿精度；没有已核实且未参与求解的非环组织对应点时，不制造独立投影误差。

三组配准图实际采用两法共同可用的同一批局部可信曲面：

| 组 | 共享来源/全部来源 | 分视频来源数 | 固定剖面Y/mm | 排除原因 |
| --- | --- | --- | --- | --- |
| Ip_9.7mm/R5 | 39/39 | 18 + 21 | 1.1752 | {} |
| Ip_8.8mm/R5 | 41/42 | 21 + 20 | -2.1552 | {"SIFT_REFERENCE_GEOMETRY_NOT_ACCEPTED": 1} |
| Ip_6.2mm/R5 | 24/39 | 12 + 12 | 2.1418 | {"SIFT_REFERENCE_GEOMETRY_NOT_ACCEPTED": 15} |

排除仅因来源参考相机未通过 SIFT 几何门限，没有哈希或加载错误。固定剖面在两方法放置之前，由代表 A 的局部顶点中位 Y 定义；对完整原三角面求交，并保持两臂相同位置、比例与轴范围。各视频环只作显示。所有组均无已核实且未参与求解的非环标注，因此没有独立非环投影误差；图示只说明共享 HERO 条件下的配准一致性，不代表真实三维精度。来源逐项哈希、排除和图像哈希见 [REGISTRATION_FIGURES](metrics/REGISTRATION_FIGURES.json)。

同视频共同成功最多的组另列：Ip_10.3mm/R5 42/42；Ip_20.0mm/R10 42/42；Ip_5.6mm/R10 42/42；Ip_7.1mm/R10 42/42；Ip_8.8mm/R10 42/42。固定组名打破平局；完整顺序见同视频排名表。

## 预测分歧与真实 B 的共同比较

D_image 在两预测支持域并集 U 上计算：单方支持像素计 1；交集像素计三通道绝对差平均/255；总和除以 |U|。只读取两预测 RGBA，不使用真实 B Mask、背景、CAD、文字或底图。1−IoU 为轮廓项；纹理项与交集 MAE 另列。两者都空不可评。


### 全体最大

组 `GP_Ip_12.0mm_closed_R5_single_refY`；A `GP_Ip_12.0mm_closed_R5_single_refY_004` 原帧 569 → B `GP_Ip_12.0mm_closed_R5_single_refY_005` 原帧 0。共同可评样本 662；B 是否进入 A 父集：False；A/B 父集完全分离：True（空值为 B 无来源、不适用）。U=20658，I=0；轮廓贡献 1.000000，纹理贡献 0.000000，交集纹理 MAE NA。

- [Ring-first 完整六面板](figures/maxima/GP_Ip_12.0mm_closed_R5_single_refY_004__A569__to__GP_Ip_12.0mm_closed_R5_single_refY_005__B0/Ring-first.png)
- [SIFT 完整六面板](figures/maxima/GP_Ip_12.0mm_closed_R5_single_refY_004__A569__to__GP_Ip_12.0mm_closed_R5_single_refY_005__B0/SIFT.png)
- [并排缩略图](figures/maxima/GP_Ip_12.0mm_closed_R5_single_refY_004__A569__to__GP_Ip_12.0mm_closed_R5_single_refY_005__B0/side_by_side.png)

| 方法 | 目标像素 | 交集/覆盖 | 越界 | IoU | 自身公共像素RGB MAE | 两法共同B像素MAE | 基线mm | 光轴角° |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Ring_first | 17512 | 9912/0.5660 | 1335 | 0.5259 | 31.5492 | NA | 23.9318 | 27.3880 |
| SIFT | 17512 | 32/0.0018 | 9379 | 0.0012 | 40.3229 | NA | 31.2034 | 27.7240 |


全体最大 D 有 2 对并列，按预定 pair_id 字典序展示第一对；不根据真实 B 得分择优。

形状分歧最大：`GP_Ip_12.0mm_closed_R5_single_refY_004__A569__to__GP_Ip_12.0mm_closed_R5_single_refY_005__B0`，1−IoU=1.000000；与综合 D_image 第一名相同。

| D名次 | 帧对 | 组 | D_image | 1−IoU | 交集纹理MAE | U/I像素 | B独立 | 跨视频 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | GP_Ip_12.0mm_closed_R5_single_refY_004__A569__to__GP_Ip_12.0mm_closed_R5_single_refY_005__B0 | Ip_12.0mm/R5 | 1.000000 | 1.000000 | NA | 20658/0 | True | True |
| 2 | GP_Ip_12.0mm_closed_R5_single_refY_004__A569__to__GP_Ip_12.0mm_closed_R5_single_refY_005__B67 | Ip_12.0mm/R5 | 1.000000 | 1.000000 | NA | 21092/0 | True | True |
| 3 | GP_Ip_6.2mm_closed_R5_single_refY_004__A156__to__GP_Ip_6.2mm_closed_R5_single_refY_004__B1017 | Ip_6.2mm/R5 | 0.900450 | 0.883444 | 37.2063 | 12183/1420 | True | False |
| 4 | GP_Ip_8.8mm_closed_R5_single_refY_004__A471__to__GP_Ip_8.8mm_closed_R5_single_refY_004__B924 | Ip_8.8mm/R5 | 0.882471 | 0.859602 | 41.5360 | 13882/1949 | True | False |
| 5 | GP_Ip_12.0mm_closed_R5_single_refY_004__A569__to__GP_Ip_12.0mm_closed_R5_single_refY_005__B672 | Ip_12.0mm/R5 | 0.877283 | 0.847875 | 49.2959 | 17788/2706 | True | True |
| 6 | GP_Ip_12.0mm_closed_R5_single_refY_004__A569__to__GP_Ip_12.0mm_closed_R5_single_refY_005__B538 | Ip_12.0mm/R5 | 0.875232 | 0.843520 | 51.6778 | 19012/2975 | True | True |
| 7 | GP_Ip_12.0mm_closed_R5_single_refY_004__A569__to__GP_Ip_12.0mm_closed_R5_single_refY_005__B573 | Ip_12.0mm/R5 | 0.873674 | 0.841646 | 51.5764 | 19008/3010 | True | True |
| 8 | GP_Ip_8.8mm_closed_R5_single_refY_004__A471__to__GP_Ip_8.8mm_closed_R5_single_refY_004__B801 | Ip_8.8mm/R5 | 0.871962 | 0.848515 | 39.4690 | 15896/2408 | True | False |
| 9 | GP_Ip_12.0mm_closed_R5_single_refY_004__A569__to__GP_Ip_12.0mm_closed_R5_single_refY_005__B470 | Ip_12.0mm/R5 | 0.870511 | 0.837482 | 51.8243 | 22416/3643 | True | True |
| 10 | GP_Ip_12.0mm_closed_R5_single_refY_004__A569__to__GP_Ip_12.0mm_closed_R5_single_refY_005__B403 | Ip_12.0mm/R5 | 0.867777 | 0.835296 | 50.2882 | 22932/3777 | True | True |

- 新增组最大（共同可评样本 549）：`GP_Ip_12.0mm_closed_R5_single_refY_004__A569__to__GP_Ip_12.0mm_closed_R5_single_refY_005__B0`，D=1.000000，1−IoU=1.000000。
- 独立 B最大（共同可评样本 580）：`GP_Ip_12.0mm_closed_R5_single_refY_004__A569__to__GP_Ip_12.0mm_closed_R5_single_refY_005__B0`，D=1.000000，1−IoU=1.000000。
- 跨视频最大（共同可评样本 99）：`GP_Ip_12.0mm_closed_R5_single_refY_004__A569__to__GP_Ip_12.0mm_closed_R5_single_refY_005__B0`，D=1.000000，1−IoU=1.000000。

所有共同渲染配对上的真实 B 比较如下；每项都有共同分母，缺少公共像素的 RGB MAE 不填零。越界像素数受预测支持面积影响，应与覆盖/IoU 一起读。

| 真实B指标 | 共同分母 | Ring均值 | SIFT均值 | Ring较优 | SIFT较优 | 相同 | 缺失 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| IoU | 662 | 0.8328 | 0.7320 | 512 | 149 | 1 | 0 |
| target_coverage | 662 | 0.8408 | 0.7696 | 472 | 189 | 1 | 0 |
| predicted_outside_target_pixels | 662 | 114.8308 | 869.4275 | 518 | 83 | 61 | 0 |
| shared_B_RGB_MAE_0_255 | 660 | 20.4219 | 22.9542 | 421 | 239 | 0 | 2 |

### 主分析：独立 B 子集

共同渲染 580 对；下表两法逐键配对，不把缺少公共像素者填零。

| 真实B指标 | 共同分母 | Ring均值 | SIFT均值 | Ring较优 | SIFT较优 | 相同 | 缺失 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| IoU | 580 | 0.8297 | 0.7294 | 450 | 129 | 1 | 0 |
| target_coverage | 580 | 0.8382 | 0.7669 | 411 | 168 | 1 | 0 |
| predicted_outside_target_pixels | 580 | 122.7621 | 898.4828 | 454 | 74 | 52 | 0 |
| shared_B_RGB_MAE_0_255 | 578 | 20.5755 | 22.8392 | 365 | 213 | 0 | 2 |

### 敏感性分析：A/B 父帧完全分离子集

共同渲染 112 对；下表两法逐键配对，不把缺少公共像素者填零。

| 真实B指标 | 共同分母 | Ring均值 | SIFT均值 | Ring较优 | SIFT较优 | 相同 | 缺失 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| IoU | 112 | 0.7541 | 0.6027 | 105 | 7 | 0 | 0 |
| target_coverage | 112 | 0.7737 | 0.6513 | 85 | 27 | 0 | 0 |
| predicted_outside_target_pixels | 112 | 332.7143 | 1629.8839 | 97 | 11 | 4 | 0 |
| shared_B_RGB_MAE_0_255 | 110 | 32.2784 | 32.8041 | 59 | 51 | 0 | 2 |

[全体综合排名](metrics/D_IMAGE_RANKING.csv) · [形状排名](metrics/SHAPE_RANKING.csv) · [逐帧对两方法指标](metrics/PAIR_METRICS.csv)

六面板来源审计：2/2 张方法图成功恢复 A 原生深度背景，并分别按该方法位姿投影；两臂背景像素哈希单独记录，没有借用另一臂背景。最大例的黑环使用同一历史 B 视频 local 相机核验的 CAD 作显示参照，明确 display_only；不进入 SIFT 定位、前景评分或 D_image 排名。真实 B Mask 仅用于完成预测之后的评分及明确标注的背景显示裁剪。热图固定0–80、B叠加50%，公制尺5mm。见 [FIGURE_INDEX](metrics/FIGURE_INDEX.json)。 原六面板入口复用的 Ip62 smoke：背景显示 96545 像素、黑环CAD 8373 像素，与原入口计数一致；见 [DISPLAY_SMOKE](metrics/DISPLAY_SMOKE.json)。

## 回归、预算与不可评项

原 BA 预算固定为 60 次函数评价。本轮 118 个图状态：{"EXECUTED": 118}。实际执行 BA 116 图，达到 60 次上限 109 图，优化器 success=false 109 图；不把预算耗尽当成收敛证明，最终仍按原留出门限接受/拒绝。详见 [BA_BUDGET.json](metrics/BA_BUDGET.json)。

原五对重放：2例 SIFT 公制成功，3例不可评。IIa14_R5：A_OR_B_FAILED_HELD_RGB_GEOMETRY_GATE；Ip62_R5：FIXED_A_SCALE_ANCHOR_UNSOLVED_OR_INVALID；Is48_R5：A_OR_B_FAILED_HELD_RGB_GEOMETRY_GATE。Ip20_R10_005 1−IoU=0.22196382（任务参考0.22196）；Ip56_R10_004 1−IoU=0.17445985（任务参考0.17446）。原世界坐标渲染入口逐像素 RGBA 与001一致；统一到 A 相机局部坐标后，五例 Ring 支持域和逐像素分类计数仍完全一致，13 个 RGB 通道（逐例0–7通道）因浮点坐标变换/取整发生最多1灰度差，SIFT成功两例RGBA不变。该数值差异原样记录，不宣称主 A-local 输出与旧世界坐标输出每个通道完全相同。

位姿、逐像素计数和坐标转换误差记录：[位姿回归](metrics/POSE_REGRESSION001.json)、[渲染回归](metrics/RENDER_REGRESSION001.json)。保留失败/NaN/不可评，不通过重新选帧或放宽门限凑成功。

重建补充子集实测公制 SIFT 24/46，新增 B 22/41，与任务给出的24/46和22/41汇总相符；这不是对未取得随包CSV字节或每条数值的核验。见 [REFERENCE46_AUDIT](metrics/REFERENCE46_AUDIT.json)。

补充 46 对身份从 001 原 FRAMES 重建，包含 41 个新增 B；只核对旧固定 A 与其原 B 视频的归档帧。它不是完整新分母，也不对新增采集组或图像排名作结论。见 [46键清单](metrics/INVENTORY_SUPPLEMENTAL46_KEYS.csv)；随包 CSV 原件未取得时，不声称已直接逐行核对其数值。

主要限制：Ring-first 是冻结历史可用性而非本轮重新定位；SIFT 公制尺度借用 A 侧冻结 Ring 基线；共享可信 HERO 形状/纹理仍有历史先验依赖；多帧对有组内相关性；真实部署 GT 位姿未知。主比较不是无条件独立端到端真实精度认证。

## 复现与交付

- 工作区：`/home/liu/ring_first_3d_ab_ring_sift_expand_002`；分支：`exp/AB-RING-SIFT-EXPAND-002`；报告生成时 HEAD：`c982d8e9289c86f63c8cdb2c922ff4e64666f68b`（最终交付 commit 在提交后回报，避免自引用）。
- 单命令入口：`bash experiments/TASK-AB-RING-SIFT-EXPAND-002/run.sh all`。报告可在渲染完成后重跑：`bash experiments/TASK-AB-RING-SIFT-EXPAND-002/run.sh report`。
- 输入冻结：[FROZEN_COMPLETE.json](provenance/FROZEN_COMPLETE.json)；表格：[GROUPS](metrics/INVENTORY_GROUPS.csv)、[VIDEOS](metrics/INVENTORY_VIDEOS.csv)、[SOURCES](metrics/INVENTORY_SOURCES.csv)。
- 汇总生成记录：[REPORT_COMPLETE.json](metrics/REPORT_COMPLETE.json)。未实测 push/远端文件读取前不称同步完成。
