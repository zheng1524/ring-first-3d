"""Generate the human storage map from measured before/after evidence."""
from pathlib import Path
import os,json,gzip,csv,html,hashlib
from inventory import TASK,OUT,HOME,save,digest
G=1024**3
def read(name):return json.loads((OUT/name).read_text())
def gib(x):return f'{x/G:.3f}'

def main():
    after=read('PROTECTED_AFTER_SUMMARY.json');assert not after['failures']
    verified=read('CLEANUP_VERIFICATION.json');assert verified['status']=='PASS'
    before=read('SPACE_BEFORE.json');start=read('EXECUTION_START.json')
    s=os.statvfs(HOME);available=s.f_bavail*s.f_frsize
    batches=read('EXECUTION_BATCHES.json')
    summary=dict(status='PASS',available_before_inventory_bytes=before['available_bytes'],available_before_deletion_bytes=start['available_bytes'],
       available_after_verification_bytes=available,net_available_gain_bytes=available-before['available_bytes'],
       accounted_released_file_blocks=sum(r['accounted_released_blocks'] for r in batches),
       protected_paths=after['paths'],protected_hash_failures=0,duplicate_aliases=34835,retired_tensor_files=58,
       regenerated_cache_and_rotated_log_files=11254,dangling_aliases=0,
       dxy_tests=dict(passed=19,skipped=1,full39_fresh_inference_rerun=False,frozen790_input_hashes_verified=True),
       dxy_tables=read('dxy_table_check.log')['validation'],
       ab003_audit=dict(status='PASS',pairs=2698,method_rows=5396,predictions_recomputed=3044,independent_HERO_jobs=181),
       latest004_figures=8,scientific_code_changed=False,destructive_guard_tests=4)
    save('FINAL_SUMMARY.json',summary)
    roots=read('ROOT_SPACE_BEFORE_AFTER.json')
    root_table='\n'.join(f"| `{r['path'].replace('/home/liu/','')}` | {gib(r['before_bytes'])} | {gib(r['after_bytes'])} | {gib(r['released_bytes'])} |" for r in roots if r['before_bytes']>=500*1024**2)
    mainline=read('PROTECTED_BEFORE_SUMMARY.json')['categories']
    names=[('DXY_MAINLINE','DXY-MID 自有代码、790 帧、冻结结果和专用 venv'),
      ('DXY INIT checkpoint;R1 protocol','共享 INIT 分割权重'),('R1 79-video manifest','原始 79 视频清单引用的采集资产'),
      ('R1_FROZEN','R1 冻结相机、HERO 深度、原面与清理结果'),('R1_INPUT_CACHE','R1 原始输入/选帧缓存'),
      ('TASK-V6-R1-M4-REGISTRATION-MAINLINE-002','M4 共同坐标与配准'),
      ('TASK-V6-R1-DXY-HERO-BODY-INIT-002','BODY-INIT-002 正式主体初始化'),
      ('TASK-V6-R1-BASE-FIRST-HERO-ALIGNMENT-003','BASE-FIRST-003 基底校正'),
      ('TASK-021-MULTI-HERO-HEAD-REFINEMENT','TASK-021 冻结 A/B 与头部结果'),
      ('TASK-023B-FAST-STAGED-UPDATE','TASK-023B 后续更新'),('TASK-024-REGISTERED-HERO-HEIGHT','TASK-024 高度及来源记录'),
      ('HERO checkpoint;R1 protocol','HERO 官方权重'),('SHARED_RUNTIME','三维共享运行库'),
      ('RAW_GT_AND_RETAINED_MAINLINE','原始/GT/既有主线引用资产仓'),('LATEST_AB_COMPARISONS','最新 A/B 与 SIFT/HERO 对比三个工作区，含 001–004')]
    category_table='\n'.join(f"| {label} | {gib(mainline[key]['allocated_bytes'])} | {mainline[key]['files']:,} |" for key,label in names)
    report=f'''# TASK-STORAGE-MAINLINES-005：逐文件空间清理与主线保护

执行日：2026-12-07。用户明确授权深入各大目录，保留 DXY、三维主线及后续对比实验，清理已无用内容。

**清理后复验时可用空间 {gib(available)} GiB；相对本轮盘点起点 {gib(before['available_bytes'])} GiB，净增加 {gib(available-before['available_bytes'])} GiB。** 文件分配块台账实际回收 {gib(summary['accounted_released_file_blocks'])} GiB。两者差额包含本任务审计产物、链接元数据和其他进程活动；不以逻辑文件大小冒充 `df` 增量。

[可搜索的逐目录总览](index.html) · [最终验收数字](audit/FINAL_SUMMARY.json) · [科研大目录 CSV](audit/LARGE_DIRECTORIES.csv) · [分批空间账](audit/EXECUTION_BATCHES.json)

## 已完成的清理

| 类别 | 实际数量 | 回收分配块 GiB | 保留/恢复依据 |
|---|---:|---:|---|
| 旧 `old_model/*/old_outputs.npz` | 58 文件 | {gib(batches[0]['accounted_released_blocks'])} | 两处各 29 个；每个文件与原始 ZIP 成员逐字节 SHA256 一致；没有主线引用或打开句柄 |
| 同内容二进制副本 | 34,835 路径 | {gib(batches[1]['accounted_released_blocks'])} | 保留 12,653 个实际内容文件；原路径使用相对符号链接兼容；已扣除链接占用 |
| 旧网络缓存、缩略图、轮转代理日志 | 11,254 文件 | {gib(batches[2]['accounted_released_blocks'])} | 超过 7 天、无打开/映射句柄；保留当前 Code 缓存桶 9、应用会话和配置 |

执行前分别核验文件 inode、大小、修改时间、SHA256、保护交集、打开/映射状态。没有按任务号或目录名递归删除，没有清理 Git 对象、分支或未提交源码。未改研究算法、相机或推理参数。

原始 ZIP 保留于 `/home/liu/polyp_research/smart_endoscope_20260805.zip`，SHA256 为 `daff4f3ecaeba826490c5de3b352d188f115a0bc34b1abe1b0da69f31776c6e2`。本轮重新核验整包 SHA 和全部 29 个相关成员，另将一个旧张量实际恢复到临时目录并校验。没有删除原视频、人工标注或 GT 的唯一内容。

## 深入目录后的实际空间变化

下表是同一盘点程序的文件分配块统计，跨根目录硬链接仅计算一次，不含目录元数据；因此不与独立 `du` 相加。全部研究目录扫描了 555,799 个文件路径、99,077 个目录；详细表包含 697 个至少 50 MiB 的科研分支。共享/其他项目另深入五层，列出 384 个至少 50 MiB 的分支。

| `/home/liu/` 下的目录 | 清理前 GiB | 清理后 GiB | 回收 GiB |
|---|---:|---:|---:|
{root_table}

并非因为重要工作树含关键实验就整棵保留：BODY-INIT-002 工作树由 2.074 降至 1.401 GiB，BASE-FIRST-003 由 1.645 降至 0.994 GiB，M4 工作树由 0.384 降至 0.356 GiB。保留对应主线实验的实际文件，合并内部继承的其他任务压缩包、图、网格和数组副本。最新 001–004 对比实验没有因为名称类似而被删除。

## 准确识别的技术主线与依赖空间

DXY 正式入口是 `/home/liu/new-polyp-dxy` 中的 `dxy-mid` / `python -m dxy_mid`，机器清单为 `mainline/MAINLINE_MANIFEST.json`：V9.1 Geometry + 原图 Mid Scale + 视频等权中位聚合；790 帧、39 组，33 帧失败继续保留 NaN。发布的 HERO 场景代码/画廊位于 `/home/liu/new-polyp-dxy-hero-scene`。

三维正式依赖为 Ring-first 相机 → 原始 HERO → 可信原面/开放曲面 → R1/M4 配准及后续主体/基底/高度流程；源工作区为 `/home/liu/ring_first_3d_workspace`，M4/BODY/BASE 等具体任务位于 `.config/superpowers/worktrees/ring_first_3d_workspace/`。未把未验收 Hull 或 Oracle 指标提升为主线。

后续对比为 `/home/liu/ring_first_3d_ab_ring_hero_001`、`..._sift_expand_002`、`..._sift_parity_003`；004 无 CAD 圆环显示在最后一个工作区的 `experiments/TASK-AB-HERO-NOCAD-VIS-004` 中。保留 SIFT 原始图、尺度依据、相机、81+100 次独立 HERO 深度/网格/清理证据、全部配对失败状态，以及最新 8 张可视化。

以下为明确用途的逐文件保护类别。**类别可能交叠，不应直接相加**；全部保护文件的 inode 去重合计约 19.534 GiB，共 119,293 个路径，另有下述共享环境、Git 历史、原始 ZIP 及非主线资产。

| 主线资产类别 | 文件分配块 GiB | 文件数 |
|---|---:|---:|
{category_table}

DXY 的 790 帧图像/Mask 独立子集为 1,580 文件、0.110 GiB；上表 DXY 自有总量包含其专用 venv 和其他冻结证据。原始 ZIP 约 3.70 GiB 单独保留。12,653 个去重后的内容源还记录于 `audit/RETAINED_DUPLICATE_COPIES.json`，后续清理必须连同它们的链接使用者一起判断，不能仅按所在工作树名删除。

## 其他大目录：内部识别与处置

| 目录/组成 | 判断与处置 |
|---|---|
| `miniconda3` 约 23.6 GiB | 已进入各环境和包缓存。`息肉检测` 约 9.1 GiB，含 Torch/CUDA/Open3D 等；DXY venv 的基础解释器来自它，但这不等于其所有第三方包都是 DXY 必需。`vpo` 约 7.5 GiB，HERO venv 启用了其 system-site-packages，必须保留运行链。另有标注/视觉环境。Conda 官方 dry-run 返回可清理 tarball/未使用包为 0，故未卸载未确认退役的科研包。 |
| `polyp_research/ring_anchor_3d/.venv` 约 1.97 GiB；`runtime/task013_packages` 等 | 实际三维运行库，保留；HERO 权重与 vendor 从具体入口追溯保留。 |
| `.local/lib/python3.8/site-packages` 约 5.89 GiB | 逐包发现 NVIDIA 约 2.65、Torch 约 1.56、Triton 约 0.54 GiB；属于系统 Python/其他视觉项目安装内容，不当作下载缓存删除。其代理服务轮转日志则已按文件清理。 |
| `.config` | 科研工作树内实减约 3.90 GiB；Code 的旧 CacheStorage 桶 7/8/10/11/12 已清理，当前桶 9、User 配置/会话保留。Lark 内含更新安装与用户状态，未证明失效，不删除。 |
| `.codex` 约 4.9 GiB | 其中会话约 2.6 GiB、程序包约 1.63 GiB；会话承载研究过程，程序版本可能被当前服务引用，未按“缓存”名称清空。 |
| `.npm/_npx` 约 1.39 GiB | 实际是 dsh 与 Node 的可执行安装，不是空闲下载包；保留，避免破坏其他工作流。 |
| `continuum_robot_hardware_bringup` 约 7.05 GiB | 已深入球磁标定（约 3.22 GiB）和标注会话（约 0.95 GiB），包含原始采集、校准、失败隔离记录及模型。属于另一科研项目的唯一成果，没有把“非 DXY”当作“无用”。 |
| `ultralytics-main` 约 1.84 GiB、`sam2` 约 1.03 GiB | 区分数据集、训练 checkpoint、预测结果和 SAM2 权重；独有训练/对比资产保留，没有未经证据移除 baseline。 |
| `Documents/Reference-Ring-Paper` 约 1.50 GiB | 进入引用 PDF、补充资料、图及 build；含论文源资料与当前打开的 PDF，保留。`.cache/.fr-*` 中当前打开的文章文件同样未删除。 |
| `文档/xwechat_files` 约 3.29 GiB、`下载` 约 1.80 GiB | 分解到消息附件/视频/数据库、下载文件；这些不能仅因不在主线被判定无用，未删除私人资料。 |
| Blender、OpenCV、`.vscode`、系统 `/usr`/`opt` | 分别核查安装、构建和扩展占用；Blender 用于真实 GT，编辑器当前运行。保留软件与驱动，不做包级卸载。 |
| 两个主科研仓库 `.git` 各约 5 GiB | Git 历史和本地分支保留，没有 prune/gc/force 操作，避免丢掉尚未上传的成果。 |

逐层数字见 [其他大目录清单](audit/SHARED_LARGE_DIRECTORIES.json)。这些保留项是分类后的明确边界，不声称已经证明整台机器所有其他项目都已废弃。

## 删除后验证

- 119,293 个主线/对比文件重新逐项 SHA256 校验，缺失 0、变化 0；DXY 790 帧和最新 004 的 8 张图均在内。
- 34,835 个新兼容链接全部可解析到保留文件，内容错误 0、断链 0。原先修改中的跟踪文件被清理触碰数为 0。
- 实际恢复 1 个旧分割张量及 2 个合并副本，SHA 完全相同，临时恢复件已删除；见 [恢复记录](audit/RESTORE_VERIFICATION.json)。
- DXY 实际测试 19 项通过、1 项跳过。跳过的是未在本轮启用的全 39 组重新推理；本轮没有冒称重算 790 帧。原始输入哈希、公开真实样例、失败行为、视频等权聚合及冻结 CSV/Excel 检查均通过，见 [测试日志](audit/dxy_tests.log)、[表格检查](audit/dxy_table_check.log)。
- 003 原审计入口实际重跑通过：2,698 对、5,396 方法状态、3,044 预测重评分、614 共同配对、81 主 HERO + 100 配准 HERO，来源/坐标/权重哈希均通过；见 [审计日志](audit/ab003_audit.log)。
- 4 项删除防护测试通过，覆盖受保护文件、用户修改、错误保留副本及重复执行拒绝。

## 使用与恢复

兼容链接面向既有冻结/历史读取。若以后要原地重跑这些旧输出，先恢复为独立文件，避免通过链接覆盖其他任务共用的内容。恢复到**新的**输出路径：

```bash
/home/liu/new-polyp-dxy/.venv/bin/python experiments/TASK-STORAGE-MAINLINES-005/code/restore_file.py \\
  --path '/原来被清理或合并的完整路径' --output '/新的恢复路径'
```

完整逐文件执行账为 [EXECUTION_LEDGER.jsonl.gz](audit/EXECUTION_LEDGER.jsonl.gz)，封存计划为 [CLEANUP_PLAN.json.gz](audit/CLEANUP_PLAN.json.gz)。原始逐文件盘点、清理前后大保护清单留本地 `audit/`，以 [本地证据哈希索引](audit/LOCAL_EVIDENCE_HASHES.json) 定位。清理脚本拒绝重复执行；复验和单文件恢复可独立运行。
'''
    (TASK/'TECHNICAL_REPORT.md').write_text(report)
    with (OUT/'LARGE_DIRECTORIES.csv').open() as f:large=list(csv.DictReader(f))
    rows=''.join('<tr>'+''.join(f'<td>{html.escape(str(v))}</td>' for v in [r['path'],gib(int(r['before_bytes'])),gib(int(r['after_bytes'])),gib(int(r['released_bytes']))])+'</tr>' for r in large)
    shared=''.join(f"<tr><td>{html.escape(r['path'])}</td><td>{gib(r['allocated_bytes'])}</td></tr>" for r in read('SHARED_LARGE_DIRECTORIES.json'))
    (TASK/'index.html').write_text(f'''<!doctype html><meta charset="utf-8"><title>主线空间清理审计</title><style>body{{font:15px sans-serif;margin:30px}}td,th{{padding:7px;border-bottom:1px solid #ddd;text-align:left}}table{{border-collapse:collapse}}input{{width:70%;padding:10px;position:sticky;top:0;background:#fff}}td:first-child{{overflow-wrap:anywhere}}</style><h1>DXY、三维主线与后续对比：空间清理</h1><p>净增 {gib(available-before['available_bytes'])} GiB，可用 {gib(available)} GiB。119,293 个保护路径零内容变化；34,835 个兼容链接无断链。</p><p><a href="TECHNICAL_REPORT.md">完整技术报告与保留依据</a> · <a href="audit/FINAL_SUMMARY.json">验收数字</a> · <a href="audit/LARGE_DIRECTORIES.csv">下载目录表</a></p><input id="filter" placeholder="输入目录或任务名称过滤" oninput="document.querySelectorAll('tbody tr').forEach(r=>r.hidden=!r.textContent.toLowerCase().includes(this.value.toLowerCase()))"><h2>科研目录逐层前后对照（文件分配块 GiB，父子目录不能相加）</h2><table><thead><tr><th>目录</th><th>之前</th><th>之后</th><th>回收</th></tr></thead><tbody>{rows}</tbody></table><h2>共享环境与其他大目录（清理后 du GiB，父子不能相加）</h2><table><thead><tr><th>目录</th><th>GiB</th></tr></thead><tbody>{shared}</tbody></table>''')
    hashes={str(p.relative_to(TASK)):digest(p) for p in OUT.iterdir() if p.is_file() and p.name!='LOCAL_EVIDENCE_HASHES.json'}
    save('LOCAL_EVIDENCE_HASHES.json',hashes)
    print('REPORT',summary['net_available_gain_bytes']/G,'GiB net; available',available/G,flush=True)

if __name__=='__main__':main()
