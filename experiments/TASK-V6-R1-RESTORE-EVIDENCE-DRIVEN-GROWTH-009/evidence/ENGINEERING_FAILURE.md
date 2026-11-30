# 首次后优化接口故障（保留，不计入正式结果）

Ip12/004 初次运行已通过局部触发并生成 2 个种子、10 个共享边界 sweep 候选，但首个共享边界候选与一个 embedded Boolean 候选在 graph chart 初始化处均以 0 次实际后优化结束。完整原记录保留在 `runs/diagnostics/Ip12_004_initial_graph_failure/`，标准输出见 `runs/logs/04_MAIN_retry1.txt`。该失败不可记作物理门控拒绝。

可复现入口：从该归档的 `growth/CANDIDATE_0/BEFORE_REOPT.npz` 读取真实候选，用 008 `search008.Chart(V,F_solid,'graph',pin,search_cfg)` 初始化。历史 `deformation_graph.py:25` 在保留但不被任何面引用的旧顶点上报：

```text
ValueError: shape mismatch: value array of shape (1,24) could not be broadcast to indexing result of shape (1,4)
```

根因是 `np.argsort(eu,axis=1)[:neighbors]` 截取行，而 `ids[bad]` 需要每行的前 `neighbors` 列。009 `graph_patch009.py` 对 SHA256 为 `511e83ba522c025a5da5ef8b9aa939c70733f307a9f292d2d635890800748e41` 的原 002 源码仅在内存中改为 `[:,:neighbors]`。原文件不写入。真实候选 graph chart 检查得到 883 顶点 × 4 近邻；`test_graph009.py` 覆盖含孤立保留顶点的回归例。随后从原核验 P0/P1 重跑，而非从故障候选热启动。
