# HERO 实体圆环无 CAD 可视化计划

用户授权：2026-12-07，取消之前 Ring CAD 显示，并显示 ring 对应的 HERO 重建。

设计：读取 003 已冻结的 Ring 和独立 SIFT HERO 深度。实体圆环使用原标签 2、原生 352×640 深度与 RGB，经既有 native_grid 恢复三角面，使用既有背景 0.5 mm 深度跳变阈值；不补洞、不拟合 CAD。息肉保持原可信面片。渲染阶段 CAD 场景为空，组织、息肉、圆环共同进行原始三角面深度测试。输入真实照片内的实体圆环保留。

组合表：

| 环节 | 已有入口 | 方式 |
|---|---|---|
| 来源、相机、可信息肉 | 003 parity_assets.Assets | REUSE |
| 原生区域网格 | native._clean_kernels.native_grid / native_rgb_labels | ADAPT 标签选择 |
| 三角面渲染 | original.render + 001 without_cad | REUSE |
| 六联图 | frozen render_frozen_pairs.figure | ADAPT 图层/标题 |
| 三维/截面 | 002 registration.place / section_segments / figure | ADAPT 圆环点替换 CAD |

不重新推理、不更改 003 输入、清理结果、源选择或排名。无 CAD 指本次渲染；既有 SIFT 公制尺度和主线清理仍保留原先条件，不能声称整个实验无 Ring 先验。

- [x] 创建单一可视化入口及本地运行脚本；缓存全部放 004。
- [x] 重画最大差异对的两套六联图、同尺度实体圆环/HERO 三维对比及原三组跨视频对照。
- [x] 校验圆环深度逐顶点回投、CAD 命中为零、003 无 CAD 指标一致、所有来源与几何哈希一致。
- [x] 逐图检查，生成中文报告与 HTML 总览，检查链接和冻结输入未变。
- [x] 显式提交精选图/小表、增量推送并核验远端。
