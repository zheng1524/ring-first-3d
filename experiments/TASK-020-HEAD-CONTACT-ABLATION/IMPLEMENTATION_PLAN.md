# TASK-020 实施计划与组合表

用户已批准唯一干预、四例、原预算、冻结顺序及交付后停止。单智能体 inline 执行（executing-plans），不派生智能体。基线 9faf5a7c12ab4e9780acc1de0e07b2fcbbe3975c；019 原工作树和数据只读。

## 组合表（先于实现）

| 阶段 | 已有入口 | 输入 → 输出 | 分类 | 验证 |
| --- | --- | --- | --- | --- |
| 冻结输入 | 019 INPUT_FREEZE / prediction FEATURES / BASE | 相同 A/B、相机、Ring、特征、基底 → 020 输入引用与 SHA | REUSE | 019 全部冻结哈希、源父帧核验 |
| 头部拟合 | fit019.fit_body | 同初始化、权重、2 starts×65 nfev → 一次新粗拟合 | ADAPT | 仅一个 upward contact 残差置零；其他源文本完全一致 |
| 闭合网格 | solid019.ellipsoid_mesh / 原 clip | 椭球+原平面 → 相交截底或完整悬空头部 | REUSE | 悬空不封盖、相交仍封盖测试 |
| 投影 | fit019.load_fit / projection_metrics；evaluate019.held_views | 两臂相同相机/标签/Ring → 每帧 FIT、HOLDOUT | REUSE | 56/14 帧、共同分母 |
| HERO面积 | evaluate019.material_metrics / signed_distance | 原面同积分点 → 包含率与释放面标注 | ADAPT | 原面 ID、同公差0.15mm、面内释放面积积分 |
| GT | 用户指定 TASK019_GT_pose_audit.zip + 019 shape_metrics | 冻结后同侧固定变换 → 三例新旧同摆位分数 | ADAPT，外部资产待提供 | 不重新配准；Ip103 朝向未定 |
| 展示 | 018六视图 render，由019 figures019导入 | 实际PLY → 四例一页多视角，Ip20实拍叠图 | ADAPT | 共享视野/尺度，固定GT场景位置 |

注册表已查（最新条目到016，019接口由指定提交/报告核实）；基线不含 docs/architecture.md。未重写既有阶段。GT审计包尚未在本机找到，已询问路径；这仅阻塞GT评价，不阻塞无GT的预测。

## 顺序

- [x] 跑019 8项、仓库11项基线测试；编写向上接触残差取消与悬空完整闭合测试，先红后绿。
- [x] 只改 fit019.py 中 contact 第一项为0，第二项、尺寸、初值、权重、优化预算不变。保存精确diff及源码哈希。
- [x] 顺序 Ip20/005、Ip103、IIa45、Is48，各调用 fit_body 一次（沿用原2 starts，不重新调参或重复拟合），输入使用019 FEATURES/BASE避免重估随机变化。
- [x] 每例写启动账本、参数、mesh及FIT重投影；冻结四例预测，再读留出/GT。
- [x] 新旧同分母评价体积、网格最低点距平面、完整HERO包含率、头部代理/外伸区域释放面积；输出逐帧 FIT/HOLDOUT 表。
- [x] 按审计包原矩阵固定GT，三例原尺度同口径评价；Ip103 GT不摆位。原推断盖独立列出，新悬空头部无推断盖。
- [x] 一页四例同尺度多视角；Ip20最有判别力真实帧由背景改善与前景损失量选择（仅展示，冻结后）。释放原面两图同色，几何代理不冒充解剖柄标签。
- [x] 复读 mesh/PNG/哈希，写 TECHNICAL_REPORT、本地INDEX、复跑入口与轻量ZIP；显式add、分支push、远端回读核验。四例结束即停。

完成记录：GT包随后由用户下载并在预测冻结后解码；4次新增拟合完成；三例固定GT/一例未定；2张交付图与逐帧指标完成。最后ZIP与远端传输验证见delivery账本。
