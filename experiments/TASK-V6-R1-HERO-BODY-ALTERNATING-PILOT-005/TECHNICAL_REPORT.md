# TASK-V6-R1-HERO-BODY-ALTERNATING-PILOT-005

**结论：真实 HERO 参与的网格更新已跑通；尚不能认定主体形态得到稳定、全面改善。** 六个不同实体、12段视频，形成9个主配置及1个同起点二维对照。主配置6个接受网格更新（其中5个有HERO）、2个无接受更新、1个严重CAD拒绝。正式主试验执行228步Adam，对照24步；失败没有从分母删除。

独立分支 `exp/TASK-V6-R1-HERO-BODY-ALTERNATING-PILOT-005`，实际基础提交 `01561e9144447205ae9598b61733146006326ed6`。全程未修改003/R1/M4/DXY或原始资产，未运行上游模型，未扩展全量任务。

## 起点、复用与方法

| 复用资产 | 实际用途及版本证据 |
|---|---|
| 003 `ALIGNED_INITIALIZATION_INDEX.json`、`consume003.load_configuration` | 精确消费工作BODY、来源偏置、冻结相机/资格；[CASES.json](CASES.json)预先选六实体，无R5/R10重复计数 |
| 历史 STRUCTURED-BODY-UPDATE-002 | 原 DeformationGraph / SmoothARAP；来源提交238c2da1，逐文件SHA见[KERNEL_HASHES](evidence/KERNEL_HASHES.json)。未调用其不读HERO的旧optimizer |
| PyTorch3D 0.7.9 + torch 2.7.1 | 可微Mask投影，torch.optim.Adam；原生K/c2w及像素中心约定。HERO用可见真实三角面上的可微射线交点轴向Z毫米，非NDC/射线距离 |
| 003真实overlap/background/crossview | A1小幅来源复查；无逐点贴Body，无GT吸附 |
| Open3D / 原图库 | 实际三角投影、自交/碰撞检查、原HTML与真实图片/截面；没有另建网站 |

P0逐顶点等于003 `BODY.npz`；P1是B1→A1→重建对应→B2；P2再尝试受证据支持的局部释放。**更新后的权威表示是NPZ的V/F/F_solid；其中继承的p仅为003母体参数溯源，不能再用p生成更新后的网格。** 人工底盖保留用于封闭/遮挡保护，不作为HERO深度监督。

统一32节点、4邻接Deformation Graph；每块12步Adam、学习率0.003。HERO稳健尺度0.2mm、权重0.12；P是可见边界，Q使用原法向区间，X不作为真实轮廓。基底顶点固定，使用原SmoothARAP及图正则。B1/B2总位移预算0.3mm，局部释放总预算0.45mm；完整参数见[config.json](config.json)。每次候选重新投影，按同一完整FIT域检查损失、缺失交点、P/Q、Mask、正反向CAD穿入、真实图像Ring遮挡、自交/翻折与基底，失败回退，记录所有步数和alpha候选。

各视频CAD按自己的冻结变换进入共同坐标，分别检测，未合并重叠CAD做奇偶SDF；图中两条CAD是同一物理Ring在两视频的坐标表达。M4不合格配置始终VIDEO_LOCAL。来源/视频/方向及共享Target/Support相关度参与平衡；参考帧、Target或Support触及HOLDOUT的来源均不进入本轮优化/A1，但全部保留评价。**003起点和上游模型可能已接触这些RGB，故HELD只是本轮未用视角，不能称端到端独立泛化集。**

正式批次前的控制检查发现并修正软栅格blur/top-k导致的内部alpha不足、联合CAD误用anchor、HOLDOUT原始帧号与参考索引隔离。预检保存在METHOD_SMOKE/SCREEN记录，未混入正式结果。独立[代码审阅](evidence/CODE_REVIEW.md)确认这些问题已闭环。

## 视频筛查与实际结果

严重穿入数值分支：深度>0.25mm、面积>max(1mm²,材料面积3%)、最大连通>1mm²；正式更新前另固定图像分支：深度/面积/连通达到上述绝对门槛，且至少3个FIT帧各有≥100采样Ring像素、>25%错误前后遮挡。后者用于避免主体总面积比例漏掉局限于细Ring带的灾难性错误；所有病例同一规则。面积用真实面内固定重心网格积分，附上下界，非精确连续碰撞证书。

Is10.5/R5/004穿入面积7.531mm²、深度0.576mm，8个FIT帧可评价Ring像素约34–36%被初体错误挡在前方。002已存在，故登记`002_PREEXISTING`，不归咎于Mask，也不允许优化掩盖。该视频0步、P0=P1=P2；其005保持LOCAL继续。

| 实体标签（非尺寸GT测量） | 配置 | 状态 | Adam步 | 最大位移mm | HERO条件MAE mm P0→P2 | 全固定HERO无效数/N | HELD Mask IoU P0→P2 |
|---|---|---|---:|---:|---:|---:|---:|
| IIa_4.5mm / R10 | JOINT | 接受网格更新 | 24 | 0.0477 | 0.275→0.250 | 4→4/2176 | 0.9435→0.9435 |
| IIa_5.2mm / R10 | 001 | 接受网格更新 | 24 | 0.0270 | 0.305→0.296 | 5→5/1280 | 0.9375→0.9375 |
| IIa_5.2mm / R10 | 004 | 接受网格更新 | 24 | 0.1274 | 0.279→0.215 | 1→1/1344 | 0.9417→0.9417 |
| IIa_9.5mm / R10 | JOINT | 接受网格更新 | 36 | 0.0969 | 0.208→0.194 | 40→40/2688 | 0.9413→0.9413 |
| Ip_10.3mm / R5 | JOINT | 接受网格更新 | 36 | 0.1649 | 0.276→0.279 | 79→74/2688 | 0.9304→0.9304 |
| Ip_12.0mm / R10 | 004 | 无接受更新 | 24 | 0.0000 | — | 0→0/0 | 0.8572→0.8572 |
| Ip_12.0mm / R10 | 005 | 无接受更新 | 36 | 0.0000 | 0.380→0.380 | 44→44/1344 | 0.9221→0.9221 |
| Is_10.5mm / R5 | 004 | 严重 CAD 拒绝 | 0 | 0.0000 | — | 0→0/0 | 0.9783→0.9783 |
| Is_10.5mm / R5 | 005 | 接受网格更新 | 24 | 0.1469 | — | 0→0/0 | 0.9394→0.9243 |

HERO MAE是按来源等权的有效交点条件均值（不等于训练中的视频/方向/相关度加权损失），不能脱离固定分母解释；完整损失给每个缺失样本固定惩罚。Ip10.3无效数79→74，但条件MAE略升，未隐藏。Is005虽二维FIT改善，HELD IoU由0.9394降至0.9243。所有FIT/HELD P/Q、逐来源深度及缺失类别见[EVALUATION](evidence/OBSERVATIONS.csv)和各配置JSON。缺失交点、推断盖、Ring遮挡互斥计数及真实接受偏置下的固定来源间残差，另见[类别表](evidence/OBSERVATION_CLASSES.csv)；不同层候选仅标记，未删样本。

A1只有IIa5.2/R10/004接受8个来源的新偏置，新增量≤0.05mm、总量≤0.4mm；独立前景重叠、背景支持与跨FIT图像共同限定。其他例中有真实提出但被完整Body门控拒绝的来源候选，保留003偏置。新背景偏置均为0，来源校正和共同形变分别登记。

同起点对照在IIa9.5联合B1之前共享完全相同的网格和偏置，只开/关HERO项：两结果顶点RMS差0.01565mm、最大差0.03919mm，移动顶点方向余弦中位数−0.306。可证明HERO改变了真实网格更新方向，不是只调整椭球theta或改变渲染外观；不据此宣称GT形态改善。[对照数值](evidence/CONTROL_COMPARISON.json)

P2要求持续未解释前景、至少两个相隔≥10°的HERO/FIT观察方向、Target/Support父图Jaccard<0.5及足够样本，采用同拓扑局部图自由度释放。3个候选：IIa9.5和Ip10.3通过，Ip12/005因CAD/遮挡加重被拒；其余NO_SUPPORT。**这里的ACCEPTED_LOCAL_GROWTH是候选类型名，不等于长出柄。** IIa9.5含推断底盖的闭合网格计算体积反而减少约0.174mm³；Ip10.3增加约0.652mm³，但截面仍缺GT柄部。本轮没有完整新柄重建或可信柄长结果。[局部形变诊断](evidence/GROWTH_EFFECT.json)

## 冻结后的Blender形态评价

[预测冻结](PREDICTION_FREEZE.json)于2026-11-29 18:33:45 UTC完成，SHA256 `2033aa8a05274786fe1d0035977dd3b56edb90b2e59f44cc54609fc9953e1186`；232个文件逐一核验后才访问真实GT。预测科学key `29e445bf4d2667eefde8b584bd1302a3f1e1f38e5ee138ab87d6159aa7dbaf84`。

五实体按历史精确group→specimen→作者Blender文件绑定核验；这是历史身份链，不是新物理追踪审计。唯一MESH对象应用matrix_world后按场景METRIC scale_length×1000转毫米，未按名义尺寸缩放。9.5/R10只有同类型/名义尺寸推断映射，不能拿R5形状代替，记NO_VERIFIED_3D_GT。[GT身份与单位](evidence/GT_MANIFEST.json)

每状态独立用24个PCA/正旋转初值、最多60轮对称真实三角最近点ICP、每面域6000面积均匀样本，尺度严格1；相同几何状态复用完全相同确定性评分。另固定P0的SE(3)评分P1/P2。**这是对齐后的形态比较，不证明视频世界位置、Ring相对位置或附着正确。**

GT无作者材料/底盖面标签，固定保留全部原面；预测主评分用F排除推断盖。因此GT→预测分母也包括无法对应的作者基底，不能删去这部分来抬高覆盖。已核验GT的5实体中，所有体积/IoU均为NOT_EVALUABLE_CAP_SEMANTICS；9.5/R10仍为NO_VERIFIED_3D_GT；未用“拓扑闭合”代替语义可比。

| 实体/配置 | 双向均值mm P0→P2 | 双向P95 mm P0→P2 | P2 F-score@0.5mm | P2 GT覆盖@0.5mm | 固定P0变换：P2均值/P95 mm |
|---|---:|---:|---:|---:|---:|
| IIa_4.5mm / R10 / JOINT | 0.2034→0.2009 | 0.5659→0.5732 | 0.920 | 0.852 | 0.1963 / 0.5937 |
| IIa_5.2mm / R10 / 001 | 0.2196→0.2185 | 0.6238→0.6251 | 0.897 | 0.814 | 0.2154 / 0.6367 |
| IIa_5.2mm / R10 / 004 | 0.2206→0.2159 | 0.6214→0.6400 | 0.895 | 0.810 | 0.2017 / 0.6899 |
| IIa_9.5mm / R10 / JOINT | NO_VERIFIED_3D_GT | — | — | — | — |
| Ip_10.3mm / R5 / JOINT | 0.4004→0.3963 | 0.8136→0.8156 | 0.697 | 0.669 | 0.3986 / 0.8162 |
| Ip_12.0mm / R10 / 004 | 0.3886→0.3886 | 0.8627→0.8627 | 0.808 | 0.775 | 0.3886 / 0.8627 |
| Ip_12.0mm / R10 / 005 | 0.3909→0.3909 | 0.8307→0.8307 | 0.841 | 0.808 | 0.3909 / 0.8307 |
| Is_10.5mm / R5 / 004 | 0.9689→0.9689 | 1.7551→1.7551 | 0.164 | 0.203 | 0.9689 / 1.7551 |
| Is_10.5mm / R5 / 005 | 0.4344→0.4356 | 1.1990→1.1982 | 0.677 | 0.581 | 0.4376 / 1.1943 |

四个有核验GT且接受更新的HERO配置（对应3个独立实体）均值仅下降0.0011–0.0048mm，**四者P95均未改善**；薄/平例的0.5mm覆盖也下降。Ip10.3覆盖由0.664升至0.669，但仍有未覆盖柄部。IIa5.2/004的独立对齐切换到另一近对称解（相对P0约178.44°）；固定P0变换下P2 P95为0.690mm，不能靠选较好指标宣布成功。Is005纯二维结果均值略恶化。此轮证据支持“更新可执行、部分观测更一致”，不支持“主体形态已稳定改善”。逐向中位数/P95、0.25/0.5/1mm F-score和每状态24次对齐日志见[完整GT表](evidence/GT_SHAPE.csv)及各配置GT_SHAPE.json。

## 复核、入口与下一步

- 已验证：003正式来源到真实网格的HERO梯度、完整域回退、视频拒绝、来源/共同形变分块、冻结后独立GT评价。26项自动控制通过；另外历史内核6项及图库3项控制通过。
- 初步有效：5个HERO配置通过观测保护门控；来源复查在1个配置接受有界更新。
- 仍需研究：真实缺面/基底与柄部。现有网格自由度只能小幅改变可见材料面，不能弥补稳定多视角证据不足或错误起点。
- 当前不可评价：9.5/R10可靠实体GT、所有视频世界绝对GT位姿、未核验底盖语义下的体积/IoU。本轮未正式推进全量共同主体更新。

下一轮最小问题：先核验GT材料/底盖定义与9.5/R10身份，再针对Ip12保留输入查清Ring/基底矛盾；在既定固定域下检验局部缺面如何得到新的多方向支持，不能先放宽保护门槛。优先复用本轮小集，不扩全量。

**本地可视化目录**：`/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-R1-ALTERNATING-005/experiments/TASK-V6-R1-HERO-BODY-ALTERNATING-PILOT-005/gallery/`，打开[index.html](gallery/index.html)。共24张原图/几何合成PNG，加2张预定GT截面；每视频仅3帧，含HELD，未新增大型网站。

关键图：[真实网格与HERO](runs/results/GP_IIa_9.5mm_closed_R10_single_refY/JOINT/GEOMETRY_SECTIONS.png)；[同起点二维对照](runs/results/GP_IIa_9.5mm_closed_R10_single_refY/JOINT_2D_CONTROL/GEOMETRY_SECTIONS.png)；[严重CAD拒绝](runs/results/GP_Is_10.5mm_closed_R5_single_refY/004/RGB_004.png)；[Ip真实GT截面](runs/results/GP_Ip_10.3mm_closed_R5_single_refY/JOINT/GT_SECTION.png)。

原目录已冻结，python005.sh拒绝覆盖预测。已有评分/图集只读复核：

```bash
cd /home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-R1-ALTERNATING-005/experiments/TASK-V6-R1-HERO-BODY-ALTERNATING-PILOT-005
bash code/python005.sh code/gt005.py        # 校验freeze，已有评分跳过；不训练
bash code/python005.sh code/gallery005.py --gallery-only
# 必要时重绘已有形式：gallery005.py；冻结后GT截面：gallery005.py --gt-sections
(cd code && bash python005.sh -m unittest test_model005 test_domain005 test_source005 test_guards005 test_gt_shape005)
```

从同一输入重新训练，使用独立可写输出目录，保留本轮冻结文件：

```bash
task005=/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-R1-ALTERNATING-005/experiments/TASK-V6-R1-HERO-BODY-ALTERNATING-PILOT-005
replay005=/home/liu/ring_first_3d_replays/TASK-V6-R1-HERO-BODY-ALTERNATING-PILOT-005
mkdir -p "$replay005/evidence"
cp -a "$task005/code" "$replay005/"
cp "$task005/config.json" "$task005/CASES.json" "$replay005/"
cp "$task005/evidence/KERNEL_HASHES.json" "$replay005/evidence/"
cd "$replay005"
bash code/python005.sh code/run005.py --screen
bash code/python005.sh code/run005.py
bash code/python005.sh code/run005.py --control
bash code/python005.sh code/freeze005.py
```

依赖现有只读003/002工作树、R1 RAW/HERO/DXY缓存及主仓mainline Python环境；无需重跑上游。[环境](evidence/ENVIRONMENT.json)、逐配置INPUTS/COMPLETE、[视频状态](evidence/VIDEO_STATUS.csv)、参数/图形变/候选日志随任务保护。导出的毫米GT小网格及原.blend身份/导出脚本一并保留；不上传原视频、环境或大模型。评估新replay前须把GT_MANIFEST复制至其evidence并仅更新prediction_freeze_sha256为新freeze的SHA，保留全部GT身份/单位字段；这只是重放冻结方法，不是重新选例调参。
