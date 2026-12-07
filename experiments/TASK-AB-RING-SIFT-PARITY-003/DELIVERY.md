# 修正实验交付回执

科研结果提交：`b062bd72f70b1e7a071cdf0e7a1346eed09232b9`。
分支：`exp/AB-RING-SIFT-PARITY-003`。
本地工作区：`/home/liu/ring_first_3d_ab_ring_sift_parity_003`。

已实际push并用git ls-remote核验同一SHA。GitHub连接器已从该提交读取中文报告、审计JSON和两张最大分歧PNG，远端blob标识与本地相同。见[远端验证](provenance/REMOTE_VERIFIED.json)。本回执为后续小提交，不改变科研数据。

[中文技术报告](TECHNICAL_REPORT.md) · [可视化总览](index.html) · [图目录](figures) · [最终审计](metrics/AUDIT.json)

Ring正式结果只读冻结R1/M4。SIFT主配对81次HERO、配准展示追加100次HERO均成功，分别生成自己的深度/曲面并使用相同主线网格、可信清理和固定CAD投影规则。追加100次不改变2698配对分母。Ring适配器smoke复现的深度、网格与可信面片均exact。

614对完成独立曲面共同投影；原662对有SIFT公制位姿中的48对因原支持相机未通过保留不可评。新增34组中Ring主线投影2000/2268对、30/34组；SIFT独立曲面投影530/2268对、17/34组。

在相同614对上，无CAD SIFT平均IoU从旧固定曲面的0.7334变为独立曲面的0.8209；主线CAD口径Ring0.8352、SIFT0.8082。独立B主分析536对的IoU为Ring0.8325、SIFT0.8053；公共像素RGB MAE为20.4276、20.3048。不能据此宣称独立真实3D精度。

12项测试通过；3044份有效预测、5396方法状态行、614差异排名、181个新HERO任务及5张主图的来源/坐标/哈希审计通过。最大分歧为Ip12.0/R5 004/569→005/67，D=0.7352。三组配准为Ip9.7/R5、Ip8.8/R5、Ip12.0/R5，最后一组B视频仅2/21源合格，未隐藏失败或调整对齐。

单命令：`bash experiments/TASK-AB-RING-SIFT-PARITY-003/run.sh all`。全阶段已实际分步执行。旧结果保留；大原件、完整新深度和预测缓存留本地，仅精选数值见证和图进入Git。
