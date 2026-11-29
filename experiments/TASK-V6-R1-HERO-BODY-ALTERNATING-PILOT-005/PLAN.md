# 005 精简执行协议

**目标**：六个不同息肉，从003真实工作网格执行有HERO参与的图形变，保留拒绝，再冻结后独立评估形态。
**基点**：01561e9144447205ae9598b61733146006326ed6；独立分支/工作树。GT在预测冻结前不读取。
**实现**：复用历史Graph/SmoothARAP、PyTorch3D、Open3D、003来源配准；CPU有限步torch.optim，视频坐标和CAD固定。

| 复用资产 | 本轮用途 | 适配 |
|---|---|---|
| 003 consume003/ALIGNED_INITIALIZATION_INDEX | 身份校验、P0 BODY、冻结相机和来源 | 005独立保存；不改003全局变量 |
| 历史STRUCTURED-BODY-UPDATE-002 Graph/SmoothARAP | 真正低频网格自由度及正则 | 003材料/推断盖、CPU、小预算 |
| PyTorch3D rasterize_meshes；018轴深度约定 | 可见面/重心与同相机Z毫米 | 原生K/c2w转屏幕，重心世界点再转相机Z |
| 003 foreground/background/crossview | A1来源整体复查 | 新增量≤0.05mm，总偏置≤0.4mm；无逐点吸附 |
| Open3D三角投影/自交、冻结CAD | 完整域验收及视频筛查 | 面面积、深度、连通、真实遮挡；保留旧冲突 |
| 003/002现有gallery绘图 | 真实图像P0/P1/P2 | 3–4帧/视频、少量几何图；不做新站 |

- [x] 首先固定CASES.json六实体，逐视频和联合三角CAD筛查。深度>0.25mm且穿入面积>max(1mm²,材料面积3%)且连通面积>1mm²为严重；另记录图像遮挡，002/003差异。不因普通接触排除。
- [x] code/context005.py负责只读消费；code/model005.py负责原生投影、可见对应、真实graph优化；code/guards005.py负责几何；code/run005.py负责A0/B1/A1/B2/P2与固定域记录。先坐标/深度/梯度/拒绝控制测试，再运行。
- [x] 固定配置统一执行合格JOINT；未合格分VIDEO_LOCAL；被拒视频不更新。至少一个同起点2D-only对照。每轮完整FIT域验收、HELD只报告。生长以多方向真实证据触发并优化验收。
- [x] 保存P0/P1/P2、参数、逐候选/来源日志、固定分母、输入和预测hash，冻结全部代码参数预测状态，随后才查GT。
- [x] 统一多初值尺度1刚体形态评价，另固定P0对齐诊断漂移；无法核验GT则NOT_EVALUABLE。更新已有gallery模板，独立审阅后提交增量push并验证远端SHA。

复现入口：bash code/python005.sh code/run005.py（在本实验目录执行）；评估与绘图单独入口，仅冻结后读取GT。

预检补充（正式形变前、GT未读）：仅用主体总面积比例会漏掉局限于细Ring带的灾难性遮挡。固定第二拒绝分支：深度>0.25mm、面积/最大连通>1mm²，且至少3个FIT帧各有>=100采样Ring像素、>25%错误前后遮挡。所有病例同一判定；保留初版几何筛查。首个方法smoke发现软栅格blur过大且top4截断导致内部alpha不足；用密集球控制复现，统一改为sigma=0.01pixel²、top16，而非按病例调整。

独立审阅后、正式批次前修正：每视频使用自身冻结CAD并同步M4变换，分开查询SDF，禁止把重叠Ring并成一mesh。HERO参考索引与原始Target/Support帧号通过原始帧身份匹配，任一触及HOLDOUT的来源均仅评价；A1也排除所有相关pair，FIT相关度权重在子集重算。P2两来源需方向分离且Target/Support父图Jaccard<0.5。原003起点可能已用留出RGB，不能将本轮HELD指标称作完全独立端到端泛化。
