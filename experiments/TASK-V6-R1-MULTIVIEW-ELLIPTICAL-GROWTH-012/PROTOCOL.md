# 012 预固定 pilot 协议

用户已人工转交并批准 TASK-V6-R1-MULTIVIEW-ELLIPTICAL-GROWTH-012。此文件在运行 012 预测前固定；算法不读取病例名、类别或 GT 选择根点、宽度、阈值或停止策略。十一配置、八个物理息肉的预定分母不随失败调整。既有 011 预测冻结只读，源 003/008 与原始相机、HERO、b003、Ring CAD、FIT/HOLDOUT 身份不修改。

## 路线组合表

| 阶段 | 能力 | 已有路线/状态 | 入口 | 输入→输出 | 分类 | 验证 |
| --- | --- | --- | --- | --- | --- | --- |
| 统一源 | RAW→003 P0，视频坐标与 003 源哈希 | 003 冻结 | `consume003.py` / `ALIGNED_INITIALIZATION_INDEX.json` | 93 配置索引→预定 11 配置 | REUSE | 003 资产哈希、共同分母 |
| 现成 P1 | 同一 008 P1、SCREEN | 008 冻结 | `run009.cached_parent`、008 `SCREEN.json` | 6 现成配置→P0/P1 | REUSE | 缓存 key、P0/P1 哈希与 SCREEN |
| 补齐 P1 | 原 008 主模式、独立 replay 根 | 008 冻结 | `run008.one(item, 'MAIN')` 与 `RF3D008_RUN_ROOT` | 5 个 003 输入→核验 P1/SCREEN | ADAPT：只改输出根与调度 | 008 key、003 输入哈希与运行收据 |
| 严重初始 CAD | 008 SCREEN 数值与影像双门 | 008 冻结 | `run008.one` / `SCREEN.json` | P0+CAD→硬停或继续 | REUSE | Ip20 flag 与 SCREEN 分开记录 |
| 011 对照 | 固定细宽 A/B 参数化生长 | 011 已冻结 | `run011.run_a/run_b` | 共同 P1→B0 | ADAPT：只重定向新增配置源/输出；现成四配置复用冻结收据 | P1/相机/预算配对核验 |
| 广搜根与投影 | FIT 已知 P1 缺口、等价根合并、128px 方向箱 | 011 已冻结 | `proposal011.broad_roots`、`ProjectionEvidence` | P1/FIT→多样根与 P1→候选账 | ADAPT：宽度证据、根空间多样性，不改 011 | 方向箱/实际新面 FN 单测 |
| 参数化结构 | 共享 rim、五控制点三次样条、五组椭圆双半轴 | 002/007/010 既有 | `BSplineSweep`、`make_sweep`、`initialize_model`、`describe` | 根+低维参数→实际 Body 网格 | REUSE；012 仅设置 control/radii 参数 | 面/顶点映射、生成器来源收据 |
| 可靠 HERO 斜率 | 007 FIT 来源/局部平面/独立来源质控 + 既有相机投影/遮挡 | 007 已验证 | `anchors007.select_anchors/_local`、`context005.project/cast` | 新可见候选面与 native HERO 重叠→相对深度残差 | ADAPT：新增重叠配对与软项，不改 raw HERO | 无重叠缺席/来源冲突单测 |
| 最终硬门 | 011 独立方向门、008 原生 FIT/物理、010 FCL | 008/010/011 已验证 | `assess_growth`、`Acceptance`、`physical`、`compare` | 最多两候选→ACCEPTED/PROVISIONAL | REUSE | CAD 新增接触、连接/自交、P2 状态 |
| 冻结后评价 | FIT/HOLDOUT、已核验 Blender GT 固定尺度对齐 | 008/009 已验证 | `Domain.evaluate`、`gt008/gt009` | 冻结 P2→评价/图/报告 | ADAPT：11 配置分母、无 GT 明示 | 冻结哈希、同一 P1 配对 |

项目路由注册表存在于 `docs/registry/routes.yaml`；011 是冻结任务代码/结果，但没有独立路由条目。012 完成时在该注册表登记组合，不复制 002/007/008/010/011 的网格或物理实现。上述适配范围已由任务书中“工程细节由你裁量”与明确算法要求授权。

## 共同 cohort 与配对

计划物理组：Ip12 R10（004、005）、Ip10.3 R5（JOINT）、IIa4.5 R10（JOINT）、Ip20 R10（004、005）、Ip8.8 R10（JOINT）、Ip5.6 R10（004、005）、Is4.8 R5（JOINT）、IIa5.2 R10（004），合计 8 物理组/11 配置。Ip12/004 与 /005、Ip20 两配置、Ip5.6 两配置均作为 VIDEO_LOCAL 分别拟合，不拼接两份 P2。Ip8.8 JOINT 必须核验现有共享坐标转换。

每配置从相同冻结 P1、相机、FIT 进入三臂：B0=原 011 细宽算法；B1=较宽的 Jacobian 缺口宽度初始化与低维轴/长/根中末端双半轴联合搜索；B2=B1 加可靠 HERO 相对斜率软项。现成四配置的 B0 取 011 冻结结果，新配置从新 P1 重跑相同 011 代码。每臂每 FIT 视频生长壁钟上限 1200 秒；补 P1 单独计时。若 SCREEN 严重，三臂均记硬失败；无可靠 HERO 重叠，B2 只运行同一轮廓臂并记 `NO_TRUSTED_LOCAL_GRADIENT`，不计 HERO 失败。

## 预测前固定规则

- 从全部 FIT 已知缺口与材料面生成 011 去重根；按空间覆盖择最多 8 根，不按支持帧数直接取前五。推断 cap 面不作可切除材料 patch，根/候选一并记录 cap 身份。
- 用冻结公制相机的局部投影 Jacobian，把沿候选轴横向的真实已知缺口宽度换算为 mm，稳健汇总各方向的宽度区间；同时包含细宽对照和明显更宽的初始化。外露长度用 Body SDF 首次出界后的中心线弧长。
- 每个方向箱只给一票，利用横向投影对实际两个正交截面轴的 Jacobian 系数拟合双半轴平方；矩阵病态或相互矛盾时标 `AXES_UNDERDETERMINED`/`AXES_CONTRADICTORY`，使用显式的等轴宽区间作探索，不宣称椭圆各轴已被观测辨识。根/中/末端以同一平滑缩放先验起步，随后分别搜索六个半轴。
- A 每根至多三种宽度、最多 24 个形状；B 至多两个不同根、每根 35/70/100% 长度并有限次低维方向/曲率/根中末端双半轴坐标搜索，128px 批投影总候选上限 96。候选分数以 011 的 P1→候选视频均衡净 FN−FP 为主，宽度以实际投影 FN/FP 体现；B2 的可靠 HERO 相对斜率项权重固定为每 0.30 mm 差异至多 0.002 净收益单位，按独立来源等权，截断异常值。无合格重叠时该项缺席，不设零残差。
- 三臂最终同一门：两个相隔 ≥20° 的正净收益且有新面实际补缺方向箱、视频均衡净收益 >0、最差箱 ≥−0.02、可靠已知背景新增 FP ≤目标像素 4%；008 原生 FIT/P0 地板和 Ring CAD/连通/自交、010 FCL 为必要条件。单帧小下降不单独否决。最终至多两名做昂贵原生/物理；未接受的最佳形状单列 `PROVISIONAL`，P2=P1。
- B1/B2 若有多名通过共同硬门，以原生 FIT 的 P1→候选视频均衡净收益选择；B2 减去该候选预先计算的可信 HERO 相对斜率软惩罚，缺席时不加惩罚。008 低分辨率目标仅作同分决胜。B0 保持原 011 选择法以保留算法基线，其接受网格另受同一 FCL 审计。
- 只在冻结全部预测后读取 HOLDOUT 与已核验原 Blender 3D GT。DXY 尺寸表不作 3D GT。无核验 GT 记 `NO_VERIFIED_3D_GT`；cap 语义不明体积记 `NOT_EVALUABLE_CAP_SEMANTICS`。GT 刚体对齐只表述形状，部署位姿未知。
