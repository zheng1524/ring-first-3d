# 008 固定小规模协议

基础提交 `8823c176059c368e6fb8429f4b2d37ccad9d4e81`；只读取核验的 R1→003/P0、相机和原始 HERO。8 个物理组/11 个配置，算法不读取病例形态或名称。R5/R10 条件不增加物理组分母。

数值配置见 `config.json`；首次新优化前固定。11 个 P0 的全 FIT/原分辨率 identity 和独立014双向 CAD 检查均通过。纯换坐标校准统一采用1e-5 mm深度、1e-7 mm²面积、1e-6 mm⁴能量数值容差；实际新穿透继续逐点硬拒绝。可靠视角P0 IoU≥.8允许下降≤.01/边界增量≤1px，全FIT最差下降≤.03/≤3px；总体目标还须改善。历史阈值统一应用，未按病例调参。

- 每配置 graph→normal→tangent→free，各2次真实Adam；单次最大位移.08 mm，总旧顶点位移≤1.2 mm；每方向9级二分回缩。失败恢复参数/Adam/对应并减小LR和信赖域。保留全部提议。
- 192长边区域正负损失+native可见双向轮廓，权重.5；原始可靠轴深锚权重.12、sigma=.2 mm，最多48个/每来源4个。固定FIT分母，按视频与方向均衡。
- 共识要求≥10°方向，分别过滤轮廓与独立确认原深度梯度；不要求两视频。候选以相同目标重新对应，经过native复核、P0质量底线、独立014稠密CAD/FCL和拓扑检查。
- 同拓扑完成后总体改善<1%，且存在多方向一致缺失轮廓，才允许有限新增几何诊断。该有限预算停滞不是不可表达性的数学证明。最多2个观测种子；每seed首个合法共享边界候选和首个自交Boolean重试，各强制4阶段×2步真优化并重验全FIT；其它候选保留为固定预算未运行。
- 三个同P0单因素消融使用观察诊断选出的局部过厚配置：去共识、去局部搜索、去原始深度锚。HOLDOUT仅报告。
- 原始HERO、相机、003偏置、DXY、FIT/HOLDOUT全部冻结；本轮不做HERO贴合或相机修改。严重初始CAD视频0优化步失败。
- 主实验和消融全部预测冻结后才允许访问GT。固定尺度独立SE(3)和固定P0对齐均报告，GT不参与选择任何预测。底盖语义未知不报体积IoU。

## 命令

```bash
bash experiments/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008/code/python008.sh experiments/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008/code/batch008.py
# 已冻结结果的独立复跑，设置本任务下的新目录，保留原始结果：
RF3D008_RUN_ROOT="$PWD/experiments/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008/runs/replay" bash experiments/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008/code/python008.sh experiments/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008/code/run008.py --index 6
```
