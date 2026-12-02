# TASK-SOLID-FIT-PPT-FIGURES-001｜主体拟合汇报用图

本任务仅从已发布的 TASK-019、TASK-021、TASK-023B 图片裁取并排版；没有重新配准、拟合、投影或评分。三张 PNG 位于 [figures](figures/)，原图 SHA-256 与本地路径见 [SOURCE_MANIFEST.json](SOURCE_MANIFEST.json)，排版代码见 [assemble_figures.py](code/assemble_figures.py)。

| 交付图 | 一句中文图注 | 原图 |
| --- | --- | --- |
| [01_HERO_TO_SOLID.png](figures/01_HERO_TO_SOLID.png) | Ip20 的两片冻结 HERO 只覆盖局部可见表面，TASK-019 初始拟合体在未观测的背面和基底处由形状先验补全，剖面可见其偏厚。 | [TASK-019 六视图](https://github.com/zheng1524/ring-first-3d/blob/9faf5a7c12ab4e9780acc1de0e07b2fcbbe3975c/experiments/TASK-019-FROZEN-HERO-SOLID-FIT/run/Ip20_R10_005/figures/SIX_VIEW_COMPARISON.png)、[剖面](https://github.com/zheng1524/ring-first-3d/blob/9faf5a7c12ab4e9780acc1de0e07b2fcbbe3975c/experiments/TASK-019-FROZEN-HERO-SOLID-FIT/run/Ip20_R10_005/figures/SECTION.png) |
| [02_TWO_VIEWS_BEFORE_AFTER.png](figures/02_TWO_VIEWS_BEFORE_AFTER.png) | Ip20 的 005/raw_000281 与 005/raw_000703 两个真实视角相差 23.23°，同一主体经二维头缘更新后，两帧的背景越界分别由 207→169 px、100→64 px。 | [TASK-021 Ip20 重点图](https://github.com/zheng1524/ring-first-3d/blob/b1bd5e8958f74cfb7227988b6b9823a5affee008/experiments/TASK-021-MULTI-HERO-HEAD-REFINEMENT/figures/Ip20_R10_005_DETAIL.png) |
| [03_GOOD_SILHOUETTE_THIN_SOLID.png](figures/03_GOOD_SILHOUETTE_THIN_SOLID.png) | Is4.8 保留基线主体的 4 张留出帧组级前景覆盖率为 100%，但重建高度仅 0.67 mm、GT 为 1.80 mm，实体 IoU 为 0.334。 | [TASK-021 四例总览](https://github.com/zheng1524/ring-first-3d/blob/b1bd5e8958f74cfb7227988b6b9823a5affee008/experiments/TASK-021-MULTI-HERO-HEAD-REFINEMENT/figures/OTHER_FOUR_OVERVIEW.png)、[TASK-023B 三视图](https://github.com/zheng1524/ring-first-3d/blob/e9aa6d18020447e1febfe37b7162b5905b1594b5/experiments/TASK-023B-FAST-STAGED-UPDATE/evaluation/Is48_R5_THREE_VIEWS.png) |

## 核对

- 图一左侧取 TASK-019 六视图的冻结 A/B 源着色正视；右侧为原始真实网格剖面，保留 A/B 切线、拟合实体内部、GT 形状参照、基底 0 mm 与毫米坐标。图中 GT 对齐仅供形状比较，部署位姿未知；没有把 GT 当作拟合输入。
- 图二四格仅取 TASK-021 重点图中间一行的实拍面板，按照“每行同一帧、左列更新前、右列更新后”排列。同一行的前后裁剪框尺寸相同，缩放目标相同；箭头指向 raw_000703 上缘右侧可见的越界变化。23.23°、帧号与每格 FG/BG 数值均来自原图，FG 为原图中的全前景计数，含柄，不标为纯头部召回率。
- 图三左侧为 TASK-021 的 `Is48_R5` 留出 `005/raw_000615` 基线投影；该任务报告明确写明 `AB_2D → AB_BASE`，因为没有合格真实头缘弧，二维更新未执行。TASK-023B 的 [最终指标表](https://github.com/zheng1524/ring-first-3d/blob/e9aa6d18020447e1febfe37b7162b5905b1594b5/experiments/TASK-023B-FAST-STAGED-UPDATE/ALL_16_METRICS.csv) 对同组记录 `head_selection=AB_BASE`、`HOLDOUT_N=4`、`HOLDOUT_final_foreground_coverage=1.0`、重建高度 `0.671106` mm、GT 高度 `1.800000` mm、实体 IoU `0.334288`。左侧单帧不可单独代表组级 100% 的分母。右侧保留原图 2 mm 比例尺；GT 是评估对齐的原始形状，部署位姿未知。
- 原始图像和指标表的本地 SHA-256 记录在清单中；导出尺寸为 3200×1800、2600×1900、3000×1700。所有展示数值只转写原图/原表，排版脚本不计算科研指标。
