# TASK-014 组合与执行计划

用户已批准整份 TASK-014，任务书明确由当前 Codex 独立执行，数据结构、参数化、优化器和缓存自行决定；以下适配在该授权范围内。执行使用 executing-plans，核心科学约束用 test-driven-development 验证。基线为 1537931678e1e58fc3207299b7a9a8012935a41e。

## 复用表（先于实现）

|阶段|现有入口|输入→输出|分类|验证|
|---|---|---|---|---|
|队列和共同 P1|cohort012.verified_case；context013.source|003/008 缓存→11 配置|REUSE|与013 SOURCE逐项哈希对账|
|固定帧身份|013 FRAMES.json，原始FIT数据|RGB/Mask/camera/P/Q→全部FIT及重叠标签|ADAPT|120/30不变，原帧去重，无HOLDOUT读取|
|廉价投影|growth013.evidence_for；ProjectionEvidence|P1/全部FIT→192px缺口/越界/可见落点|REUSE|沿用真实Ring遮挡|
|连通局部证据|008 solve_consensus；网格邻接及013落点|对应→表面测地邻域/支持/视差|ADAPT，任务明确新增|双薄壁测试；同方向多帧不增加箱权重|
|同拓扑形变|search008.Chart(normal)，objective008.Domain|局部平滑法向参数→真实同拓扑网格|ADAPT|基底固定，正负法向可选，全FIT原生裁决|
|外伸候选|growth013.candidate；model012；embedded_sweep/union|共同根/可比宽长/不同方向→真实并集|REUSE/ADAPT|记录实际几何和控制点|
|HERO提方向|hero012.candidate_overlap/relative_gradient_score/local_native_gradient|可信可见原生深度→软轴向修正|ADAPT|覆盖和来源收据，没覆盖回退，独立FIT复核|
|原生验收|008 Domain/Acceptance、013 physical/Q、FCL|每区域最多3入围网格→正式P2或P1|ADAPT|共同固定窗口、相邻表面、全FIT/Ring/基底|
|冻结后评价|post013.verified_prior；Domain、gt008 runtime|冻结P2→150帧配对/GT|REUSE|冻结哈希，GT仅形状辅助|
|交付|013裁图语义；matplotlib|真实014反证→1–2张中文解释图|ADAPT|最多3面板，无网页/逐病例图册|

原路线属于冻结科研试验，并非已晋升正式精度路线；本任务明确授权复用。现有stage全部调用，仅任务明确要求的局部汇集、比较和HERO提方向在适配层实现。

## 设计

使用连通网格上的加权边距离限制区域，避免欧氏距离跨薄壁。全部FIT每帧投影一次做首轮证据；同方向多帧保留，目标按视频/方向均衡。每配置最多2个几何独立区域，不按病例名选择。主体试正负小幅平滑法向移动；轮廓柄用相同根和宽长的三种方向。HERO柄共用该三候选预算，以可信局部表面斜率提供有界软转向；无覆盖明确不可评价并沿用轮廓几何。每区域最多3种实际不同几何进入原生比较。先完成11配置粗结果再统一裁决；粗结果收益已小/无跨视角支持即停止，最多额外两轮，不为凑轮数继续。相近误差优先P1/主体等简单形状；方向分歧保留不确定性。所有阈值统一预置，禁止GT调参。

备选整网格自由变形会扩大任务；逐顶点根继续013的碎片化问题；采用局部连通区域+008法向Chart可直接回答本轮问题。

## 执行清单

- [x] 1. 建独立稀疏worktree；核验旧代码测试和11配置SOURCE，记录输入哈希。
- [x] 2. 写薄壁/方向平衡/固定窗口/P1回退测试，先观察失败，再实现适配。
- [x] 3. 实现全部FIT证据、测地邻域、深度厚薄线索和首轮013配对表。
- [x] 4. 真实生成并投影主体/轮廓柄/HERO柄；完成11配置粗结果，增量提交push。
- [x] 5. 每区域最多3种几何原生比较，完整物理验收、记录首要拒因和HERO独立视角核查。
- [x] 6. 冻结全队列代码/预测/收据，随后150原帧和GT配对评价。
- [x] 7. 选择最明确014实际反证制作1–2中文解释图，完成技术报告/简表/可复跑入口。
- [x] 8. 检查哈希、分母、P1回退、测试和范围；显式add精选小文件、提交push并核对远端SHA。

复跑：`bash experiments/TASK-V6-R1-LOCAL-BODY-AND-STALK-014/reproduce.sh first|finish|freeze|evaluate|report`。先first覆盖11例才允许finish，freeze之前不可evaluate，freeze之后禁止候选修改。缓存引用只读，输出仅本任务目录。科学数据失败保留NaN/NOT_EVALUABLE。

## 完成记录

全队列先粗跑，最终有效候选156、几何并集失败1、原生入围45。4个HERO区域完成一次原坐标基工程修正；旧失败收据保留。FCL使用原三角网格BVH修复Convex无面ID问题，预测冻结后补齐一份缺失的FIT/Q明细且验证PASS。8配置/6实体选择主体局部变形，3配置逐数组保留P1，无柄获选。20测试PASS，冻结及来源校验PASS，150帧配对和11配置GT完成。仅2张解释图。边界空集20帧明确NOT_EVALUABLE，未改变兼容门限或预测。按既有授权保留独立分支并增量push，不合并主线。
