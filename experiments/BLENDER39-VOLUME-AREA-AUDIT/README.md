# BLENDER39-VOLUME-AREA-AUDIT

[一页中文结论](CONCLUSION_ZH.md) · [完整技术报告](TECHNICAL_REPORT.md) · [逐组39行](results/GROUP_RESULTS.csv) · [误差汇总](results/ERROR_SUMMARY.csv)

便于阅读：[单页 PDF](results/CONCLUSION_ZH.pdf) · [Excel 工作簿](results/AUDIT_TABLES.xlsx)。数值权威版本为 CSV。

新增 2026-12-07 体积椭球对比：[六案例总览](figures/ellipsoids/SIX_CASE_COMPARISON.png) · [Ip12/R10 三维及轮廓详情](figures/ellipsoids/IP12_R10_DETAIL.png)。完整39组的可旋转交互 HTML、39页 PDF 和逐组PNG留在本机 `local_visualizations/`；该目录含原始网格显示数据，未上传。详细定义见技术报告第7节。

所有统计使用任务书冻结 DXY-MID、HERO group maximum height。主表为相同34组/23设计，面积补充表为35组/24设计；所有39组均在 GROUP_RESULTS 中，缺失值写为 `nan`，原因独立列出。表面积含原作者底面。GT高列仅用于误差归因。

## 仅复算两张表（无需 Blender 或原件）

```bash
cd experiments/BLENDER39-VOLUME-AREA-AUDIT
python3 -m unittest discover -s . -p test_audit.py -v
python3 recompute.py --output /tmp/blender39-recomputed
diff -u results/GROUP_RESULTS.csv /tmp/blender39-recomputed/GROUP_RESULTS.csv
diff -u results/ERROR_SUMMARY.csv /tmp/blender39-recomputed/ERROR_SUMMARY.csv
```

数值复算仅需 Python 3 + NumPy（本次 Python 3.8.10、NumPy 1.24.4）。`inputs/blender_measurements.json` 是本次原件测量的全部小型数值元数据；冻结表为逐字节 Git 对象导出。旧 GT 仅提供交叉核对列，不参与预测目标的生成。

## 本机从原始文件重新审计

以下命令需要 `inputs/local_roots.json` 中的本机源目录、指定 Git 对象和 Blender 5.0.1。执行前如迁移环境请调整 `collect_inputs.py` 中只读源根；原始文件不随本交付发布。

```bash
python3 collect_inputs.py
/home/liu/blender/blender-5.0.1-linux-x64/blender \
  --background --factory-startup --disable-autoexec --threads 2 \
  --python extract_blender.py -- \
  --cache /home/liu/tmp/blender39_meshes --output inputs/blender_measurements.json
python3 bind_designs.py
python3 recompute.py
python3 verify_audit.py
python3 make_figures.py
python3 export_readables.py
```

`verify_audit.py` 额外依赖 SciPy、Trimesh 4.11.5，检查原件哈希、几何独立实现、拟合独立闭式解和逐字节重现；`make_figures.py` 依赖 Matplotlib，身份图还需要本地网格缓存。脚本不写入源 Blender、不做修网格或尺度拟合。

`export_readables.py` 额外依赖 OpenPyXL、ReportLab，从 CSV/中文结论导出工作簿和单页 PDF；PDF 单位用 `mm^3`、`mm^2` 表示以兼容中文字体。

## 文件说明

| 文件 | 用途 |
|---|---|
| `inputs/raw_groups.csv`, `raw_files.csv` | 从原始采集目录独立清点及哈希 |
| `inputs/blend_inventory.csv` | 全部84个候选/负模/教程文件清单 |
| `inputs/blender_measurements.json` | 31个息肉候选逐对象的世界毫米几何及哈希 |
| `inputs/design_bindings.csv`, `identity_evidence.json` | 设计绑定、歧义判定和源记录证据 |
| `results/DESIGN_GT.csv` | 25设计的H/V/S一次计算结果 |
| `results/GROUP_RESULTS.csv` | 39行覆盖、源行、预测和全部误差 |
| `results/ERROR_SUMMARY.csv` | 主34组和面积补充35组的两种权重汇总 |
| `results/AREA_FOLDS.csv` | 主23折及2个排除设计展示预测的参数、训练清单 |
| `results/AREA_ALL_HERO_RESULTS.csv`, `AREA_ALL_HERO_FOLDS.csv` | 面积35组/24设计重新留一验证 |
| `results/LOW_HEIGHT_DIAGNOSTIC.csv` | 真高≤2 mm子集的有符号偏差 |
| `results/GEOMETRY_CROSSCHECK.csv`, `VERIFICATION.json` | 几何、来源、重现验证证据 |

所有 SHA256 均指文件字节；`mesh_sha256` 指世界毫米 float64 顶点与 int32 三角索引的规范字节拼接。CSV 的 V 单位为 mm³，S 为 mm²，D/H 为 mm，百分比列是百分数（不是0–1比例）。`physical_specimen_identity=NOT_VERIFIED` 和 `GT_pose=UNKNOWN_EVALUATION_ONLY` 必须随结果解释保留。

## 重建椭球对比可视化

需要前述本地世界毫米网格缓存。Plotly 5.24.1 的本地 JS 库只用于构建离线交互文件，HTML 打开后无需联网；Matplotlib 负责静态科学图。

```bash
python3 -m unittest test_ellipsoid_visuals -v
python3 ellipsoid_visuals.py \
  --plotly-js /home/liu/tmp/blender39_visual_deps/plotly/package_data/plotly.min.js
python3 verify_ellipsoid_viewer.py
```

输出：`local_visualizations/ELLIPSOID_VIEWER.html`（浏览器打开，可切换39组/三种方法/GT叠加，左右旋转同步）；`ALL_39_GROUPS.pdf`（39页）；`groups/`（39张PNG）。复建需要本机GT缓存，不能仅从已公开的小型数值表还原真实形状。浏览器检查额外需要 Google Chrome、Python websocket-client；未改科研环境。
