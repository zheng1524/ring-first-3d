# TASK-023A 最大实体重合配准执行计划

**Goal:** 两例冻结完整重建在原 GT 毫米坐标系下作尺度1的最大实体 IoU 搜索，交付两张三视图和一份两例指标表，待用户确认。

**Architecture:** 原 TASK-022 读取/哈希与历史矩阵复用；Manifold Mesh64 三角实体布尔交集作为统一 IoU 内核，SciPy Powell 多起点仅搜索 SE(3)。同一最终矩阵驱动数值评价与正交投影图。沿用现有隔离工作树和分支；不触碰原研究资产。

**Tech Stack:** 现有 vpo Python、NumPy、SciPy、Trimesh、Matplotlib；独立依赖目录 Manifold3D 3.5.5、Shapely 2.2.0（不升级原环境）。

## 组合清单与授权

任务书已经明确授权新 IoU 搜索及图表流程；按此执行，不另设科研方案审批。原分支登记表没有完整实体最大 IoU 路由，旧 gt_shape005 仅有固定域32³粗体素 IoU，不能代替本任务目标。

|能力|入口|方式|核验|
|---|---|---|---|
|冻结输入|TASK-022 common022.verify_prediction；final_gt_audit/*_AUDIT.json|REUSE|文件哈希和矩阵身份|
|初始刚体摆位|connected_prior/run/*/evaluation/GT.json|REUSE|原始GT坐标不变，尺度1|
|实体交并体积|Manifold Mesh64 / Manifold intersection + volume|ADAPT 数值库|解析盒体IoU、交换对称性、恒等IoU、与Trimesh体积一致|
|最大IoU搜索|SciPy minimize Powell，6自由度|任务明确授权新增适配|多起点、翻转、统一Mesh64复评、保留候选|
|尺寸指标|SciPy ConvexHull + pdist；Trimesh volume|ADAPT|旋转盒的投影直径/高度和体积不变性|
|三视图|Matplotlib、Shapely投影三角形并集|ADAPT|XY/XZ/YZ、同一mm比例、灰GT蓝预测、Dxy线、表格|

## 执行与验收

- [x] 输入核对：`V,F_solid` 对应 ac675532；GT按审计路径/哈希读取。确认原GT世界坐标按METRIC×1000导出；使用XY和Z，不借PCA更换GT轴。
- [x] 先测试后适配：解析2mm盒体恒等IoU=1、平移1mm IoU=1/3、不相交=0；旋转盒Dxy和高度，整体体积不变。执行 `python -m unittest discover -s experiments/TASK-023A-MAX-IOU-REGISTRATION/tests`。
- [x] 两例先Ip103再Ip20。旧展示/评分、24历史候选、中心翻转与固定随机起点，按旋转差选择多起点Powell；高分结果精修，所有候选以同一Mesh64交集复评。报告找到的最高解而非全局最优证明。
- [x] 保存全部起点、候选、最终矩阵、GT/预测哈希、实体表示及精度核验。近分且旋转差≥30°的朝向单列IoU与差值。
- [x] 绘图直接读取保存矩阵；三图同尺度、头柄整体、Dxy凸包最远点线、完整闭合网格体积；误差定义为(预测−GT)/GT。
- [x] 两PNG、两行CSV、矩阵、单份TECHNICAL_REPORT及本地入口；主图人工查看。确认冻结输入未变。显式提交增量push并远端回读（交付收据另存）。状态固定 `WAITING_USER_ALIGNMENT_CONFIRMATION`，不启动全量。

## 已知输入检查事项

Ip20 GT 原始网格有一条4面共边，Trimesh严格拓扑检测非流形；Mesh64接受并消去两片近退化面，体积与原有向体积一致。需记录这一数值实体解释，核查边界距离/体积及独立内核，不隐瞒或覆盖原始GT。若实体定义实质改变，则不得把该结果作为有效IoU。
