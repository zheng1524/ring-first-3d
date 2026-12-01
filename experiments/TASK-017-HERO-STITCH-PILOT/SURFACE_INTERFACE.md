# 具名局部曲面接口

文件：`run/prediction/BODY_FIRST_SURFACE.npz`、`STITCH_FIRST_SURFACE.npz`。受扰参照为 `DISTURBED_SURFACE.npz`。供后续更新器显式读取；本任务未将其接入主线。

- `V`: float64[N,3]，冻结 Ring 世界坐标，毫米。
- `F`: int64[M,3]，仅来自实际可见像素相邻三角片；开放且不保证连通/水密。
- `face_source`: int8[M]，0=A/005/raw_000000，1=B/004/raw_000224。
- `source_face`: int64[M]，对应该源完整像素片网格的原面编号。
- `vertex_source`: int8[N]，同源编号。
- `native_uv`: int64[N,2]，源图像的整数中心像素 (x,y)，640×360。删除重复面后可能存在未被F引用的顶点；消费者必须以F为准。

A/B 的原始相机、角色与ID在 `run/input/MANIFEST.json`，上游身份/hash在 `run/INPUT_FREEZE.json` 和 `run/evaluation_only/SOURCE_SCENE.json`。输入单位为合成理想轴向深度 mm，不是真实 HERO。

每一路 `*_A.npz` / `*_B.npz` 提供合并前校正片；`DOMAINS.npz` 保存稳定区、拟合/验证像素和B保留面域；`ESTIMATES.json` 保存逐源轴向量及一次共享平移。`PREDICTION_FREEZE.json` 可验证曲面未在评分后更改。来源图为两个观测、一个条件形状和一个物理摆位，不具有独立息肉统计意义。

两路共用A优先去重拓扑。它由观测间相对首交估计定义，不由GT定义；baseline只共享面归属，不使用相对估计校正其坐标。混合边缘面保留以避免抹掉独有区域，约1.926 mm²残余双覆盖在指标中只计一次。几何面积98.392 mm²不能当作有效覆盖；v2有效观测并集约92.228/92.617 mm²。
