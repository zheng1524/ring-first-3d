# TASK-V6-R1-HISTORICAL-STALK-GROWTH-013 技术报告（首轮）

从指定 012 冻结提交建立独立分支；11/11 P1 文件与 SOURCE.json 哈希一致，未补跑或更改主体。已完成 8 个物理组、11 个配置的首轮。仅使用 FIT，尚未读取本轮 HOLDOUT/GT。首轮候选均为粗候选／未验收，正式预测待最终门裁决。

已有历史模块负责嵌入式椭圆样条、布尔连接、首次出界测长。每例独立从本例 P1 的可见 P 缺口生成根与方向；不使用历史 G01 第54种子、根坐标或旧形状。共同参数与选帧规则见 IMPLEMENTATION_PLAN.md。首轮覆盖表 evidence/FIRST_COHORT.csv；逐帧统计 evidence/FRAME_DETAIL.csv 和 FRAME_SUMMARY.csv。

首个 Ip12/005 候选在192px长边下局部误差由2.118降至1.478px，首次出界外露0.457mm；尚未经原生完整投影与物理验收。真实 FIT 局部及三维预览 gallery/FIRST_FIT_PREVIEW.png。图中三维单位mm，未使用GT；不能以预览宣称完整柄恢复。

可复跑入口：`bash reproduce.sh first`（已完成配置跳过）；后续 `bash reproduce.sh finish`。全部预测冻结后再评估。Python运行时缺失依赖已在主工作区 runtime/task013_packages 中隔离补齐，未更改旧科研资产；首例预览接口修复记录保留在 evidence/ENGINEERING_PREVIEW_FAILURE，实际候选几何未重跑。完成报告将补充最终状态、验收、GT与同步证据。
