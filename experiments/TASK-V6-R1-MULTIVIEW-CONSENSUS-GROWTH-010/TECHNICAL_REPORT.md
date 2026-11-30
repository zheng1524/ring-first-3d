# TASK-V6-R1-MULTIVIEW-CONSENSUS-GROWTH-010 技术报告

## 范围与身份

四配置、三物理息肉；Ip2.9 不纳入。010 预测冻结 SHA256：`7c46cbbf0618048de8e9539ed5864138ed2aa9d1ae10f5c6187e4fd7510ea9ab`；科学协议冻结 SHA256：`cc8fb0bf0e50e1e9dff6921983c3a264284fbae0e146ee27391b92a382f11e6f`。源 009 预测冻结 SHA256：`48c9414b64c3243d55745dec6c54d84a01b9e55ee41ec253bf5da5db0782e9bb`。P0/P1 经 008 代码 key、P0/P1/P2 哈希、003 Body/偏置和独立 verifier 逐例核验。源 009 候选按冻结哈希只读转入 provisional 分支。

## 预定方法

已知目标像素域按 `g=(FN_P0−FN_c−FP_c+FP_P0)/目标像素数` 逐帧记账。同视频 15° 方向分箱取中位数，每视频内箱等权、视频等权；至少两个相隔 20° 的正向箱，视频均衡净收益为正，最差箱不低于 −1.5%，且新增已知背景 FP 不超过目标像素 4%。两独立负箱或严重 FP 硬拒绝；1%/2% 仅作敏感性臂。详见 [PROTOCOL.md](PROTOCOL.md) 和 [预检](evidence/THRESHOLD_PREFLIGHT.json)。

两个合法 material disk 根部各做 18 个直接长度、方向、双半轴初值，最多两个进入 16 步参数 Adam；全组最多三个进入 12 步后拓扑联合修复。源 009 被拒分支均保留身份，不当作已接受 P2。GT 在预测冻结前不读取。008 Domain 会预加载并计算 HOLDOUT 帧，但 FIT 过滤的损失、种子、方向箱与接纳门不使用 HOLDOUT 指标；原 `HOLDOUT_read=false` 收据语义已在 [披露更正](evidence/HOLDOUT_DISCLOSURE_CORRECTION.json) 中更正。

## 四配置实际结果

| 配置 | 状态 | 根 | 12 步候选 | 接受 | 净增材料面 / 新 sweep 面 | 最差可靠 FIT IoU Δ | 最接近候选与剩余冲突 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 004 | NO_ACCEPTED_GROWTH | 2 | 3 | 0 | 0 / 0 | NOT_EVALUABLE | 009_5_EMBEDDED_EXACT_BOOLEAN: GP_Ip_12.0mm_closed_R10_single_refY_004:DENSE_CAD_WORSENING; GP_Ip_12.0mm_closed_R10_single_refY_004:MAPPED_FIXED_PROBE_NEW_OR_WORSENING_PENETRATION |
| 005 | ACCEPTED_CONNECTED_GROWTH | 2 | 1 | 1 | 482 / 417 | -0.017519141643369318 | NEW_ROOT_0_0:  |
| GP_Ip_10.3mm/JOINT | NO_ACCEPTED_GROWTH | 2 | 2 | 0 | 0 / 0 | NOT_EVALUABLE | 009_0_EMBEDDED_EXACT_BOOLEAN: INSUFFICIENT_SEPARATED_POSITIVE_BINS |
| GP_IIa_4.5mm/JOINT | NO_VALID_SEED | 0 | 0 | 0 | 0 / 0 | NOT_EVALUABLE | NOT_EVALUABLE: NOT_EVALUABLE |

005 接受候选的最差可靠帧 `GP_Ip_12.0mm_closed_R10_single_refY_005/raw_000860`：IoU Δ=-0.017519，FN 恢复 123、FP 新增 376（目标像素比 2.7661%），其中新 sweep 面 FP 新增 256；所属方向箱中位净收益 0.002025。独立 FCL 标志 GP_Ip_12.0mm_closed_R10_single_refY_005=True；门控比较的是相对 P0/P1 的新增或加重碰撞，现存基线碰撞不等于无碰撞。

逐 FIT/HOLDOUT 同 P0 的原/新分辨率见 [逐帧表](evidence/FRAME_PAIRED.csv)；逐方向正反证与敏感性臂见 [方向箱表](evidence/DIRECTION_BINS.csv)；失败帧 FN/FP、新 sweep 与原 Body 可见归因见 [像素证据表](evidence/PIXEL_EVIDENCE.csv)。归因列中的新面/旧面“恢复/新增”是**毛增**，净 FN/FP 另列；目标/背景预测丢失也单独列出，二者之差才是净变化。全部多起点及未运行错误见 [初值表](evidence/INITIAL_GRID.csv)。16 步参数控制点与双半轴详见各根 `PARAMETER_HISTORY.json`；12 步后拓扑真实网格的轴向长度和两横向半轴**几何代理**见 [逐步尺寸表](evidence/POST_TOPOLOGY_DIMENSIONS.csv)，Boolean 后原 spline 中心线已非参数化，精确中心线长度记 `NOT_EVALUABLE`。每例候选 `RESULT.json` 与冻结的 `reoptimize/history.json` 保留回退、接触修复、Ring、HERO/native 和失败原因。

## 物理修复与限制

Ip12/004 的 009 Boolean 候选固定 CAD 探针先按原面原探针、实际 8×8 细分定位，在工程 smoke 中 10 次小幅法向校正后达到约 3.47×10⁻⁶ mm 的正安全余量，原固定探针门重新通过；正式候选的后续独立 014 密集 CAD/FCL 与全视角结论以逐候选收据为准。对基线已有 FCL 碰撞的配置，又逐接触面身份、CAD 面身份和穿透深度复核，且单独对新 sweep 子网格运行 FCL；详见 [接触审计](evidence/FCL_CONTACT_AUDIT.json)。首轮 smoke 因 008 Body 缺少派生 `boundary_vertex` 字段而在科学筛选前失败，已复用 007 `normalize_body` 修正并保留失败收据。`BOOLEAN_SELF_INTERSECTION` 是实际三角网格的硬几何失败，即使执行器把该异常记录为 `CANDIDATE_ERROR` 也不当作科研通过。所有“接受”只表示本轮预封存观测与物理门通过，不能直接称作解剖学柄部已复原。

005 的 P1/P2 均有既存 FCL 接触；新增 sweep 子网格接触数为 0，接触位置未出现超过 1×10⁻⁵ mm 的新点，整体最大穿透深度没有超过该容差的加重。Boolean 重新三角化使逐三角面配对和单对穿透深度发生变化，审计将其列为诊断项，同时依赖独立密集 CAD 场和固定探针检查局部穿透；这不能证明模型完全无碰撞。

## 冻结后 GT 形状评价

已评价 4 个配置、3 个独立物理息肉。尺度固定独立/固定 P0 SE(3) 双向 mean/P95、0.5 mm 覆盖与截面见 [GT 配对表](evidence/GT_PAIRED.csv) 和 [本地图集](gallery/index.html)。GT 真实形状可信，部署位姿未知；底盖语义不足，体积 IoU `NOT_EVALUABLE`。未通过 GT 选择候选或调阈值。

005 的接受增长在独立刚体配准下双向 mean 从 P0 的 0.390930 mm 降到 0.358682 mm，0.5 mm GT 覆盖从 0.8085 升到 0.8383；但 P95 从 0.830717 mm 升到 0.861283 mm。固定 P0 位姿下双向 mean 从 0.390930 mm 升到 0.394930 mm，P95 升到 0.907965 mm。[柄根局部图](gallery/03_ROOT_GT_LOCAL.png) 同尺度展示灰色 GT、绿色 P2 和橙色新增 sweep；可见新增结构未覆盖全部 GT 柄部，不能据此认定解剖学柄已恢复。

## 可复现入口

`bash experiments/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008/code/python008.sh experiments/TASK-V6-R1-MULTIVIEW-CONSENSUS-GROWTH-010/code/run010.py --source-root /PATH/TO/FROZEN_009_WORKTREE --index 4`；其余索引 3、2、1 相同。预测完成先运行 `audit_dimensions010.py`、`audit_fcl010.py`、`correct_holdout010.py`、`freeze010.py`，再运行 `gt010.py`、`gallery010.py`、`summarize010.py`。源原始视频、大权重与旧实验资产没有复制进本任务。
