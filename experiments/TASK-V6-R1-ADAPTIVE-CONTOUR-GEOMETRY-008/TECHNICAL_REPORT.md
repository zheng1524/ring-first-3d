# TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008

状态：主实验执行中，尚未冻结全部预测或开展 GT 评价。本文件的最终结果段将在实际运行后填写；当前不能据此宣布重建成功。

## 输入与方法

独立分支 `exp/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008`，实际基础提交 `8823c176059c368e6fb8429f4b2d37ccad9d4e81`。只从核验的 V6-R1 RAW→003/P0 接口启动；007 的预测及其全部冻结文件只读。8 个物理组、11 个配置、3 个同 P0 单因素消融；不运行 39 组。Ring 条件不增加物理实体数。

所有配置采用同一个观测驱动实现。病例名称只用于资产关联和结果路径；不决定优化器、超参数、视角门槛或拓扑权限。相机、原始 HERO、003 偏置、DXY 和 FIT/HOLDOUT 身份不变。本轮 HERO 实际位移为零，主体变化单独记录。

准确来源、哈希、入口与保留路径见 [ASSET_REUSE.csv](evidence/ASSET_REUSE.csv)，全部输入见 [INPUT_AUDIT.json](evidence/INPUT_AUDIT.json)。复用 005 的 R1/003 加载与渲染，007 的原始轴深锚选择，001 的精确投影 Jacobian，002 的可见双向对应和历史 cubic sweep，014 的密集 CAD 函数，以及历史 exact Boolean。011 的状态等值核验和 013 的局部毫米归一函数按原版本提取；008 是把这些机制接入当前 R1 观测的适配实现，并非声称原历史实验不改代码即可运行。

逐级自由度为 graph→normal→tangent→free，各两次真实 Adam 尝试。单步毫米信赖域、九级回缩、局部搜索及接触可行方向共同工作；失败恢复参数、Adam 状态和对应。每个候选重新建立对应，使用统一目标检查，再经全部 FIT 原分辨率与独立物理检查。接受候选不等于 GT 形状改善。

目标包括正负区域、可见双向轮廓和最多 48 个原始 HERO 轴深锚。轮廓与深度的三维更新支持分别检验；深度须具备独立 Target/Support 确认，不能借深度存在而放行不一致轮廓。所有 FIT 保留，按视频与方向均衡，不要求必须两视频。HOLDOUT 不参与训练或候选选择。

共享边界新增几何仅在同拓扑有限预算改善不足且存在多方向一致缺失轮廓时提出。自交候选允许 historical embedded sweep + exact Boolean 重试；修复后必须经历四阶段、八次实际优化尝试，再以原 P0 底线和新增前主体重新检查全部 FIT、Ring、基底及拓扑。固定搜索预算耗尽不构成“现有网格无法表达”的数学证明；未尝试的候选也保留状态。

## 固定门槛与实现核查

数值配置及统一校准在首次科学运行前固定，见 [PROTOCOL.md](PROTOCOL.md)、[config.json](config.json) 和 `evidence/POOLED_PREFLIGHT.json`。本轮没有按病例放宽门槛。

运行中独立核查发现，拓扑变化后仅比较面级最大穿透会漏掉同面不同探针间的穿透转移。已保存复现实例，修复为按原/当前有序面身份及固定探针身份逐点约束；新面没有历史穿透预算。修复前两份部分运行保存在 `runs/integration_attempt01/`，不计入正式结果。之后会话中断产生的部分运行另存 `runs/interrupted_attempt02/`；都从相同 P0 重启，不从中间 Body 热启动。

历史 002 在任一已知边界为空时以图像长边代替边界距离。当前 640 px 数值因此可能是缺边界惩罚，而不是实测距离。实际图像核查表明部分息肉边界被 Ring 未知区的膨胀遮罩剔除，并非息肉占满图像。原数值、帧及其权重全部保留，缺边界项明确不可评价；不以高 IoU 或该惩罚均值宣称轮廓精确。

## 结果与评价

执行中的完整分母见 [MAIN_RESULTS.csv](evidence/MAIN_RESULTS.csv)。逐阶段、候选、正负残差与梯度、物理检查、同 P0 消融分别保存在 `evidence/` 表格及 `runs/results/` 原始记录中。最终结论须等待所有主实验与消融完成并冻结。

GT 仅在全部预测冻结后沿 DXY 映射核对原 Blender 文件、同名跨 R5/R10 身份和单位。评价固定尺度，分别报告每个预测独立 SE(3) 与固定 P0 对齐；它们衡量形状，不证明部署位姿。双向 mean/P95、覆盖率、真实三角面截线与原模型坐标高度均保留。底盖语义未核验时不报体积 IoU。

## 复现

```bash
bash experiments/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008/code/python008.sh -m unittest discover -s experiments/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008/code -p 'test*008.py'
bash experiments/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008/code/python008.sh experiments/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008/code/batch008.py
```

冻结后复跑须使用 [协议](PROTOCOL.md) 中的新输出目录。网页沿用既有渲染，每视频三个选定视角，不增加复杂交互或更多中间状态。
