# TASK-AB-FROZEN-HERO-REPROJECTION-001 技术报告

## 任务与冻结输入

按人工转交的 PM Task，针对三组冻结 A/B HERO 记录各制作一张 A→B 对比图。`Ip20_R10_005`、`Is48_R5` 读取 TASK-021 的 `registration/SELECTED.json`、`AB_SURFACE.npz`、`AB_CAMERAS.npz`、`FRAMES.json` 和目标视频 `RING_*.npz`；`IIa14_R5` 从 TASK-022 的 `TASK-023B-FAST-STAGED-UPDATE/head_inputs` 读取同名冻结资产。具体绝对路径、源身份、每份输入 SHA-256 和输出图 SHA-256 见 [RESULTS.json](metrics/RESULTS.json)。未复制或改写上游资产。

| 组 | 实际 A→B | 相机中心基线 / 光轴角 | A/B 共同 HERO 父帧 |
| --- | --- | --- | --- |
| `Ip20_R10_005` | `005/94 → 005/703` | 14.88 mm / 2.51° | `005/234`、`005/375`、`005/703`，共 3 帧 |
| `IIa14_R5` | `005/571 → 005/1071` | 19.12 mm / 15.43° | `005/571`、`005/676`，共 2 帧；配对从 `SELECTED.json` 原样读取 |
| `Is48_R5` | `005/507 → 004/378` | 15.85 mm / 25.17° | 无；跨视频 |

历史帧号只用于核验 `Ip20` 和 `Is48` 的冻结选择，不用于替换 `SELECTED.json` 的身份。`IIa14` 没有硬编码帧号。

## 方法与坐标核验

[适配脚本](code/render_frozen_pairs.py) 直接调用冻结的 [reprojection.py](../../src/ring_first_3d/mainline/lineage/experiments/TASK-VIEW-OBSERVABILITY-GT-EVAL-001/code/reprojection.py) 中的 `render()` 和 `evaluate()`。预测使用 `AB_SURFACE.npz` 中 `face_source==0` 的 A 原三角面，顶点经 `original_vertex_id` 对应源 A；B→B 自检使用 `face_source==1`。顶点 RGB 从 A 真实帧按冻结 A 相机投影读取，与原始 PLY 顶点 RGB **逐点完全一致**。`render()` 保留三角面首交、重心 RGB 插值、深度首交和目标视频 Ring CAD 遮挡。跨视频 `Is48` 使用 B 所属 `004` 的 CAD，其余使用 `005`。真实 B 叠加沿用旧 [render_cases.py](</home/liu/ring_first_3d_ab_scene/experiments/TASK-AB-FULL-SCENE-VIS-002/code/render_cases.py>) 的有效像素 50% 混合方式。

冻结 `AB_SURFACE` 已与 A、B 相机同在共同坐标。脚本逐源核验曲面顶点与冻结 pool 顶点的最大差异小于 `1e-9 mm`，且 `AB_CAMERAS` 与 pool、真实帧相机一致；调用 `render()` 的变换为单位矩阵，未再次施加注册矩阵。执行顺序为 A→A、B→B 自检通过非零共同支持后，才执行 A→B。A→A 和 B→B 在共同像素上的 RGB MAE 均为 `0/255`，这是源 RGB 回投校验，不是独立几何精度证明。

## 结果

覆盖分母均为 **真实 B 息肉 Mask 像素数**，共同支持为 `预测有效 ∩ B 息肉 Mask`；外逸分母为 **预测有效像素数**。覆盖和 RGB 差异只能描述这一个冻结相机条件下的可见投影。每图包含真实 A、真实 B、A→B、真实 B 的 50% 叠加、共同/未覆盖/外逸图及共同区 RGB 差异；标注了在预测中位首交深度处的 5 mm 尺度。

| 组与图 | A→A 覆盖 | B→B 覆盖 | A→B 共同/目标 | A→B 覆盖 | 外逸/预测 | 共同区 RGB MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Ip20_R10_005](figures/Ip20_R10_005.png) | 23,897/26,872 = 88.9% | 17,781/24,305 = 73.2% | 20,631/24,305 | 84.9% | 155/20,786 | 22.09/255 |
| [IIa14_R5](figures/IIa14_R5.png) | 11,646/12,995 = 89.6% | 7,767/14,975 = 51.9% | 12,628/14,975 | 84.3% | 1,172/13,800 | 29.59/255 |
| [Is48_R5](figures/Is48_R5.png) | 4,721/5,185 = 91.1% | 2,675/4,358 = 61.4% | 3,954/4,358 | 90.7% | 166/4,120 | 18.93/255 |

`Ip20` 图示隆起与柄附近的 A 可见表面在 B 帧的位置，但 A/B 的三个父帧重合，不能当作独立重建验证。`IIa14` 图示低起伏轮廓，外逸 1,172 像素且共同区 RGB MAE 为 29.59/255，不能只看覆盖率。`Is48` 是跨视频投影；其主体高度被先前观察为低估，本图的高 2D 覆盖不能推翻该三维缺陷。B→B 自检覆盖分别仅 73.2%、51.9%、61.4%，说明当前冻结曲面即使回到自身视角也未覆盖整张 B Mask，不能把 A→B 覆盖解释成全表面准确性。

## 评价边界与状态

- 真实 B RGB 和 Mask 用于 B→B 自投影核验、A→B 叠加与 `evaluate()`；没有传入 A→B 的 `render()`，没有用 B 颜色重染 A 顶点，也没有按 B Mask 擦除预测。
- GT 未使用。独立目标深度缺失，三组 `independent_geometric_distance_mm = NaN / NOT_EVALUABLE_NO_INDEPENDENT_TARGET_DEPTH`。Ring CAD 是已知先验遮挡，B 组织遮挡仍未知。
- 灰色是 A 原三角面无法支持的区域；黄色、红色和共同区误差都保留。RGB MAE 只对共同像素定义，未覆盖区域不进入误差均值。
- 三组来源于两个已冻结的上游任务，不是同一组全新配准优化；本任务只复投和计算覆盖，没有改动 HERO、相机、曲面或研究主线。

## 复现

使用已有 Open3D/NumPy 环境，工作目录为本分支根目录：

```bash
PYTHONPATH="$PWD/src:$PWD/src/ring_first_3d/mainline/frozen_registry" \
PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 \
/home/liu/polyp_research/ring_anchor_3d/.venv/bin/python \
experiments/TASK-AB-FROZEN-HERO-REPROJECTION-001/code/render_frozen_pairs.py
```

脚本会校验 `SELECTED.json` 中引用的源 pool、真实 RGB/Mask、原 PLY 哈希；TASK-021 的曲面、相机、Ring 等还对照 `SURFACE_FREEZE.json` 核验，TASK-022 相应文件的 SHA-256 记录在结果表中。若任一自投影无共同像素，停止，不生成该组 A→B 结论。输出仅为 3 张关键 PNG 和小型 JSON 指标表。
