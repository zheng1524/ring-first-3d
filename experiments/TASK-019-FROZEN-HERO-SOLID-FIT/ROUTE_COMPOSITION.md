# TASK-019 组合表与授权范围

基准227a4c3dbe7c753466ab9851993b0c177e8c3c67；用户人工转交TASK-019并要求执行，任务明确允许执行者选择几何表示、优化器与基底估计。单智能体；本表中的新拟合部分属于已授权GAP，不再次申请方法批准。现行仓库已是任务驱动科研工作空间，旧BOOTSTRAP工程策略不能运行科研handler，本轮使用独立任务入口，不改变主线。

| 能力 | 原入口 / 实现 | 分类 | 本轮接口与验证 |
|---|---|---|---|
| 冻结曲面恢复 | 018 prediction/STITCH_FIRST_surface.npz, ESTIMATES.json, A/B.npz | ADAPT | 只走NPZ减共享平移一次；加回逐顶点一致；原面/源ID验证A零增量B保留增量 |
| FIT及相机、Ring | 018 FRAMES.json、CAD_INDEX、选中来源observations | REUSE | 按哈希加载；留出仅元数据；仅加载所选A/B派生缓存；显式I/O守卫 |
| 基底观测拟合 | 001 base_plane.py、009 base_observations.fit_plane | ADAPT | 复用0.3mm RANSAC；所选来源背景深度与批准变换；支持数、偏移/角度不确定性；弱证据标记 |
| 椭球表示与初始化 | legacy015/parametric.py initial_parameters、decode_ellipsoid、signed_body | REUSE | 数值函数按源文件SHA抽取，无旧主体读取；初始化仅当前曲面 |
| 内侧、头部与实体拟合 | 无满足冻结曲面包含+可靠内法向探点的既有目标 | GAP（任务明确授权） | 统一局部曲率/相机定向；主连续区域；有界椭球；FIT背景/Ring及膨胀约束 |
| 平面裁切与封底 | 010 clip_mesh.py::clip/basis/ear_clip，commit534b959 | REUSE | 精确分片线性裁切；封底共面、正体积、闭合与连通检查 |
| 变截面管与实体并集 | STRUCTURED-BODY-UPDATE-002 bspline_sweep；GROWTH-RECOVERY-001 union_mesh.union | ADAPT/REUSE | 原B样条基与旋转最小化框架构建观测驱动椭圆管；实际Blender EXACT并集；统一截底；失败保留 |
| 原生相机射线评价 | synthetic.raster.scene/ray_map、018的未知域/Ring规则 | REUSE/ADAPT | 全前景覆盖用于实体；材料面积固定分母；FIT先，留出冻结后 |
| GT身份和固定尺度评价 | 015 GT_identity，gt008._runtime，gt_shape005 align_shape/shape_metrics | REUSE/ADAPT | 冻结后才读GT；共同头部一次刚体摆位；整形独立最优分列；底盖独立 |
| 六视图与剖面 | 018追加six_views018.py，multisurface.geometry.mesh_sections | ADAPT | 使用实际导出网格；统一A轴、中心、毫米像素与裁剪；剖面真实三角交线；真实留出RGB |

旧全目标拟合同时优化HERO偏移，且以旧P1初始化，不适合本任务；保留其低层几何/裁切实现，新增任务授权的冻结曲面目标。旧B样条共享原主体拓扑，需要适配为独立闭合管操作数，后续用已核验EXACT实体并集。不会用两层壳的简单拼接冒充并集。

先保留四例A+B作为固定试验；C/D为任务允许的可选扩展，首轮不以新增来源掩盖A/B拟合问题。所有输入面留在完整面积分母。工程可运行与科学通过分开，不自动推广主线。
