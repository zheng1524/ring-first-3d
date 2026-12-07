# 交付回执

科研结果提交：`4b6ab1ab65b385db144c095cd420da231104df63`。
分支：`exp/AB-RING-SIFT-EXPAND-002`。
工作区：`/home/liu/ring_first_3d_ab_ring_sift_expand_002`。

已实际 push，`git ls-remote` 返回同一 SHA。GitHub 连接器已从该提交读取审计文件和两张最大分歧原尺寸 PNG，远端 Git blob ID 与本地一致；见 [远端回执](provenance/REMOTE_VERIFIED.json)。本回执作为后续小型提交，不改变科研结果。

[中文技术报告](TECHNICAL_REPORT.md) · [图表总览](index.html) · [最终验证](provenance/FINAL_VERIFICATION.json)

单命令重跑：`bash experiments/TASK-AB-RING-SIFT-EXPAND-002/run.sh all`。全部阶段已实际执行；24 项测试通过，审计复算 3,092 个有效预测、5,396 个方法状态行与 662 对差异排序。原五对回归与重建46对补充清单通过；未取得的随包 CSV 不声称已逐行核对。

复用原六面板和原生深度背景代码；新增34组中 Ring历史公制可用2,000/2,268对、覆盖30/34组，SIFT条件公制549/2,268对、覆盖18/34组。跨视频共同成功前三为Ip9.7/R5、Ip8.8/R5、Ip6.2/R5。最大差异为Ip12.0/R5 004/569→005/0，D_image=1；此例Ring真实B IoU0.5259、SIFT0.0012，共同纹理比较不可评。

大视频、完整预测/匹配缓存和环境留本地；提交的是完整数值表/哈希清单及精选图和小型数值见证。旧工作区和DXY保持只读。Ring历史可用不是本轮新验收；无独立真实3D精度结论。
