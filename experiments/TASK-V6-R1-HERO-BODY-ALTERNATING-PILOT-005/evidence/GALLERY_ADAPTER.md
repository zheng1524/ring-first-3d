# 005 精简可视化适配

`code/gallery005.py`直接复用002 `visualize_revision` 的HTML模板和真实相机投影，以及001/003沿用的 `show_mesh`、真实三角截面 `section`、每视频最多2来源的 `hero_meshes`。常规观测图不读GT，不改变预测，不以渲染选择参数。

- 每视频固定3帧：首、中、末；如无HOLDOUT，将中位替换为最近中位的现存HOLDOUT。4列为DXY、P0、P1、P2。缺失状态明确显示MISSING_OUTPUT。
- 每配置1张几何图：同尺度P0与P2、位移色标、固定同平面P0/P1/P2真实三角交线。含逐视频冻结CAD（各自变到共同坐标），Raw/003起点/005最终校正HERO、推断底盖；红色冲突标记仅作定位，完整面积/碰撞判定来自主流程。
- gallery/index.html沿用既有静态模板，仅六实体页面；失败/未完成不删除。审阅文件保存真实帧和图片哈希、来源ID、截面平面、显示冲突范围。
- 自测：`bash code/python005.sh code/gallery005.py --self-test`，3项固定选帧检查通过。
- 运行：实验目录下 `bash code/python005.sh code/gallery005.py`，或`--group GROUP --configuration CONFIG`。依赖主流程先生成RESULT和P0/P1/P2；此适配器不伪造缺失输出。

更新：真实RGB投影按该视频的CAD遮挡计算；联合几何显示全部视频CAD。最终来源校正读取P2.npz的b，不把003偏置误称005最终。

实测：method_smoke/GP_IIa_9.5mm_closed_R10_single_refY/JOINT 的两个RGB比较图与真实几何截面图已生成并目视检查通过；图片标题和REVIEW均标METHOD_SMOKE_RENDER_CHECK，不作为正式预测验收。正式结果优先读取GEOMETRY_P0/P2的逐视频逐面穿入证据用于标记。

GT扩展仅在明确授权、核验PREDICTION_FREEZE后以`--gt-sections`调用：预先固定IIa4.5/JOINT与Ip10.3/JOINT，每例一张两面板图。统一GT原生XZ、bbox中心平面；左为各状态独立尺度1 SE(3)，右固定P0变换；复用已有section函数，不做新配准或指标计算。GT_SECTION_REVIEW.json保存变换、输入SHA、平面与图像SHA。普通24张图的GALLERY_CHECK为GT访问前的检查记录，新增两张另记。
