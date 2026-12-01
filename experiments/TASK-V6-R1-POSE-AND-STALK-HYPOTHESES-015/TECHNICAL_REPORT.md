# TASK-015 技术报告

**流程限制：原运行旧加载器在冻结前预加载过HOLDOUT数组；预测只使用FIT。严格隔离复跑入口及11配置输入等价核查已补齐，原I/O偏差仍须保留，详见末节。**

完成 **8 实体 / 11 配置，120 FIT / 30 HOLDOUT**。STALK_SELECTED只表示条件于冻结相机、通过本轮可见性与物理门限的连续外伸网格，不表示解剖柄身份恢复，也不自动表示HERO方向确认。输入逐例与014 SOURCE核对，P1统一来自003/008。模型执行方式经用户确认：当前模型、单智能体。

## 本轮直接结论

- 相机链：11配置数值一致，最大核查误差约6.6e-11；未发现本轮适配错误或足以暂停配置的上游冲突。独立图像证据覆盖有限，形状结论条件于冻结相机。
- 搜索：180个有效预算内提议，144个真实网格，35个空/畸形并集及1个非唯一首出口候选保留失败。最终61个原生竞争者，另有1个已归档的主体基线诊断收据；不是额外独立样本。
- 正式输出：6个主体形变、2个扩大外伸网格、3个精确P1。Ip20/005实际外露10.755mm、Ip5.6/004仅0.223mm；后者原生均值改善约0.004px，与P1接近。
- HERO：没有可评价轮廓排序被可靠轴向深度证据改变。Is4.8是在轮廓不可评价时由首交深度解除枚举平局，最终主体与014相同；它不是柄方向得到确认。

提议的附着patch、嵌入后的真实首出口和末端分别记录在evidence/ACTUAL_ATTACHMENT_AUDIT.csv。不能把“提议patch被挡”直接等同于“真实外露交界被挡”。所有扩大候选的实际嵌入轴向与生成器轴向已核对；实际外露长度与控制长度分列。有限搜索不排除其他未生成方向。

## 相机链与真实观测

11配置从原始冻结R1相机/CAD独立重算，经002/003每视频变换恰好一次，与实际渲染入口的相机中心、完整旋转、光轴、原生/工作内参、P1投影、Ring中心/法向/尺寸一致。两个真实视角有限差分验证小位移方向，未动顶点、相机与Ring固定。逐项误差、原帧与哈希见各配置POSE.json。

Ring弧段使用真实FIT原图中冻结的ring_heldout像素核验，独立于候选形状；这些图像参与过上游相机恢复，不能称全新独立相机测试。圆环不确定绕轴旋转。JOINT另复用冻结的非对称图像轨迹重投影记录，明确原分母和无效观测；其曾用于上游准入，不是015端到端测试。所有形状结论均条件于冻结相机。
Ip10.3：冻结独立于形状的双侧DLT轨迹 44/181；A→B/B→A有效投影 174/366、202/544，条件中位误差 3.387/2.993 px。警告：['B_to_A_P95_EXCEEDS_30PX']。低条件中位数不掩盖无效观测和长尾。

![相机、Ring与主体核查](figures/015_相对几何核查.png)

## 根、方向与长度搜索

全部合格FIT参与提出与反证；不声称这些FIT独立于提出。每帧两个空间不同的P缺口射线，以主体包围盒对角线定义深度范围；24个空间分散根加旧可见根，连通一环附着且排除基底。沿射线的点只作投影可行性诊断：每配置最多18个实际扫掠/并集候选（12个空间分散根及6个长度/深度替代）。这是有限粗搜索，未生成/未入围的组合不被宣称几何不可行。逐候选排除层、反证帧、根/轴/有效长度见evidence/CANDIDATES.csv。无前两区域、可见面、外法向或小角度准入；旧6mm绝对限被显式尺度限替代。长度为真实交界至末端测量，不能以控制线长冒充。

Ip10.3 首次13个INWARD_SWEEP失败保留于history/INITIALIZER_GATE；发现历史初始化器隐式拦截后，使用其合法拓扑初始化，再由原model012写入完整目标控制点，同一18个目标重新生成。失败并集不补造、不删除；所有最终控制端点和请求长度核对。

可见新表面分别记录补回息肉、占背景、轮廓内首交可见、被主体/Ring遮住和未知。遮挡方向不再要求补回外轮廓；几何相容而正证据不足者记录方向未定，不能作为恢复解剖柄。全FIT/Q/物理/FCL门限保留。全帧共同窗口在排名前固定；Ip10.3另外完整保留014两个原生固定局部窗口及其余FIT。

## 11配置结果

|配置|坐标链|新网格/提议|遮挡根提议|HERO|主体/柄/P1|未采纳首因|
|---|---|---:|---:|---|---|---|
|Ip_12.0mm/R10 005|PASS|13/18|8|CONFLICTING_HERO_SOURCES|BODY_SELECTED||
|Ip_12.0mm/R10 004|PASS|16/18|9|DEPTH_NOT_EVALUABLE|BODY_SELECTED||
|Ip_10.3mm/R5 JOINT|PASS|15/18|6|CONFLICTING_HERO_SOURCES|BODY_SELECTED||
|IIa_4.5mm/R10 JOINT|PASS|13/18|0|CONFLICTING_HERO_SOURCES|CANDIDATES_REJECTED|GP_IIa_4.5mm_closed_R10_single_refY_004/raw_000000:RELIABLE_P0_FLOOR|
|Ip_20.0mm/R10 004|PASS|17/18|9|CONFLICTING_HERO_SOURCES|BODY_SELECTED||
|Ip_20.0mm/R10 005|PASS|14/18|10|CONFLICTING_HERO_SOURCES|STALK_SELECTED||
|Ip_8.8mm/R10 JOINT|PASS|14/18|9|CONFLICTING_HERO_SOURCES|BODY_SELECTED||
|Ip_5.6mm/R10 004|PASS|13/18|5|CONFLICTING_HERO_SOURCES|STALK_SELECTED||
|Ip_5.6mm/R10 005|PASS|12/18|8|CONFLICTING_HERO_SOURCES|CANDIDATES_REJECTED|GP_Ip_5.6mm_closed_R10_single_refY_005/raw_000613:RELIABLE_P0_FLOOR|
|Is_4.8mm/R5 JOINT|PASS|0/0|0|FIRST_HIT_DISCRIMINATING|BODY_SELECTED||
|IIa_5.2mm/R10 004|PASS|17/18|0|CONFLICTING_HERO_SOURCES|CANDIDATES_REJECTED|CONSISTENT_OBJECTIVE|

## HERO是否判别方向

同批粗网格分别保存轮廓排序与加入HERO后的排序，未先选二维赢家。007合格原生像素按所有候选影响区域并集固定，每来源至多32个空间分散像素。所有候选含P1使用同一观测；首交主体深度用于前后次序，不给被挡柄段领取主体证据。局部轮廓NaN仍保留；无可评价轮廓时排序轮廓项权重为零，仅比较可评价深度，不把零当边界误差。固定空间剖面误差与绝对深度各半；缺覆盖按该像素所有候选最大有限误差再加0.30mm惩罚，避免靠躲开观测获益。

来源局部PCA方向用于同像素共同剖面比较，不能直接把不同位置PCA斜率用于来源冲突。方向冲突/覆盖仍用012沿每候选实际根到端点的可见新表面原生检查；所有原始诊断保留。合格深度差每0.30mm相当于1原生像素排序代价，须达到0.05mm可辨差。FIRST_HIT_DISCRIMINATING表示首交表面/前后次序可辨，不等于中心轴被深度确认；冲突或不可评价时保持轮廓排序。

可评价轮廓排序被HERO改变的配置：0；轮廓不可评价而由深度解除枚举平局的配置：1。后者不是已定义轮廓排序的反转，也不是柄方向确认。每来源原帧、共享父帧、原生像素、观测/预测、实际轴向覆盖与排序见FIRST.json的HERO和候选direction_overlap。共享原始父帧的连通分组另列；来源数不是独立实体数。HERO未用于生成根/方向，但这些深度曾参与上游主体恢复，因此只称条件比较。

![旧短柄与扩大假设](figures/015_Ip103候选反证.png)

图2选择冻结诊断候选 EXPANDED_10，根在其支持帧中被主体遮住=True，控制线长 8.021 mm、实际外露 5.192 mm。所有数值来自014原生固定窗口。原生验收状态：GP_Ip_10.3mm_closed_R5_single_refY_004/raw_000880:RELIABLE_P0_FLOOR。其实际轴向HERO覆盖状态：CONFLICTING_HERO_SOURCES；该配置HERO为CONFLICTING_HERO_SOURCES，不添加可误导的可信深度曲线。蓝色是该扫掠被挡投影，不能当作可见外轮廓正证据；这不是正式恢复柄。

## Ip10.3固定局部窗口的其余FIT

以下使用同一组014固定原生窗口。两个指定帧之外共14个FIT，其中四方案共同可评价局部边界14帧；其余保持NaN。所有FIT均参与提出/筛选，不能称独立验证。015正式P2在Ip10.3与014主体完全相同。

|方案|004/1015 补回/越界px|005/1085 补回/越界px|其余共同FIT局部边界均值px|
|---|---:|---:|---:|
|P1|0/0|0/0|3.5381|
|014_P2|10/1|21/47|3.4681|
|014_VISIBLE_REFUTE|200/40|9/1207|7.0791|
|EXPANDED_10|196/537|0/0|3.0006|

图示EXPANDED_10在005被挡、没有新增已知背景，但004仍有537px越界，另在004/880触发原生P0保护门限；可见性线索没有使它成为正式输出。其他新候选的逐帧排除证据见CANDIDATES.csv与各配置RESULT.json。

## 冻结后共同评价

预测冻结SHA256：`89ea54f7debfc5766243248f83d01c162bf70bd1b95dbef17cbf889dc5184666`。全部11配置冻结后才执行HOLDOUT与GT评价；旧加载器在冻结前预加载过HOLDOUT数组，未送入预测，但不满足严格的读取时序要求。原150帧身份配对P1、014、015；空已知边界保留NOT_EVALUABLE/NaN，旧640px兼容惩罚仍在原表，不称实测轮廓误差。
- FIT：完整120帧，共同边界可评价104，不可评价16；P1/014/015边界均值 3.5168/3.4261/3.3592 px；完整原帧IoU 0.94148/0.94316/0.94412。
- HOLDOUT：完整30帧，共同边界可评价26，不可评价4；P1/014/015边界均值 3.5835/3.5269/3.4928 px；完整原帧IoU 0.94100/0.94202/0.94235。
- GT symmetric_mean_mm，8实体等权：P1/014/015 = 0.51501/0.51370/0.47010。仅刚体对齐形状辅助，部署位姿未知，体积NOT_EVALUABLE。
- GT symmetric_p95_mm，8实体等权：P1/014/015 = 1.43214/1.42975/1.25763。仅刚体对齐形状辅助，部署位姿未知，体积NOT_EVALUABLE。

## 复跑与交付

统一入口 `reproduce.sh`，阶段依次 `pose`、`first`、`finish`、`freeze`、`evaluate`、`report`、`verify`。`--index`仅用于单配置诊断；原生验收要求全队列粗跑完成。完整复跑可设置 `TASK015_OUTPUT_ROOT=/tmp/task015_replay`，不得覆盖冻结产物。

结果表：evidence/RESULTS.csv；帧来源统计：evidence/FRAME_SUMMARY.csv；逐配置SOURCE/FRAMES/POSE/PROPOSALS/FIRST/RESULT/P2及native/*/NATIVE.json。Ip10.3完整局部表：runs/GP_Ip_10.3mm_closed_R5_single_refY/JOINT/IP103_FIXED_WINDOWS.csv。所有帧、候选、来源均可追溯；仅两张解释图，无网页/动画/图册。精选交付清单见 evidence/DELIVERY_MANIFEST.json：完整搜索诊断与冻结哈希本地保留；提交 FIRST_SUMMARY/PROPOSALS_SUMMARY、全部有效扩大网格及构造收据、完整 RESULT 原生验收、正式P2、P1/获选及图示候选的 HERO 原生像素收据。摘要明确标识省略的密集逐像素与逐射线数组，不将摘要冒充原始收据。上游数据和运行环境按已记录路径与哈希复用，未重复上传。

## 必须保留的I/O流程偏差

原始015运行的旧consume_revision.load_views在筛选FIT前预加载了HOLDOUT观测数组。所有实际预测输入、排序与验收仅使用FIT，未查看HOLDOUT指标，也未用GT调参；但不能声称严格满足“冻结后才读取HOLDOUT”。冻结POSE.json中的对应read=false标志并非字面I/O事实，本节及evidence/HOLDOUT_IO_AUDIT.json予以纠正，原记录不改。

已提供qa/strict_entry015.py并接入reproduce.sh：冻结前使用FIT-only索引和仅含身份/相机元数据的HOLDOUT占位，np.load/cv2.imread遇HOLDOUT观测即拒绝。冻结后，对11配置分别比较旧入口与严格入口，全部FIT、HERO来源、P0/P1数值输入哈希完全一致。这支持预测输入隔离，不能追溯抹去原运行的I/O偏差；本报告须连同该限制解释。

最终核查：10项聚焦测试通过，2294份冻结文件及代码哈希保持一致，11份正式网格单连通、封闭且朝向一致；获选收据FCL通过。两张本地PNG已打开查看核对。验证状态为PASS_CHECKS_WITH_IO_PROTOCOL_DEVIATION，不能把它简写成整个任务协议无偏差通过。

## 用户追加：本轮主体可视化

原任务交付后，用户明确追加“输出这一轮的息肉主体可视化”。新增一张 [11配置主体总览](supplemental/body_visualization/015_息肉主体总览.png)，每配置两个固定正交投影视角。直接绘制已冻结P2的F材料面：蓝色主体，橙色真实并集中的扫掠材料面；各格内部等比例，格间分别缩放，逐格标注X/Y/Z毫米尺寸与输出状态，不另绘推断基底封口。GT未加载或叠加，未重跑科研实验、未修改正式网格或选择。外伸不等于解剖柄或HERO方向确认，原I/O流程偏差仍保留。

可复现命令：`bash supplemental/body_visualization/reproduce.sh`。输入P2/映射与输出PNG哈希见同目录 `RECEIPT.json`。追加图与原任务两张解释图分目录保存。
