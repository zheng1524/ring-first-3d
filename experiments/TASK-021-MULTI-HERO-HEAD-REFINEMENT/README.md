# TASK-021 v2 本地可视化入口

[技术报告](TECHNICAL_REPORT.md)

- [Ip20：真实帧与前/侧视](figures/Ip20_R10_005_DETAIL.png)
- [Ip10.3：真实帧与前/侧视](figures/Ip103_R5_DETAIL.png)
- [其余四例总览](figures/OTHER_FOUR_OVERVIEW.png)
- [四格完整指标](run/RESULTS.csv)
- [59份来源与父帧](run/SOURCE_TABLE.csv)
- [二维帧选择与角度](run/FRAME_SELECTION_TABLE.csv)

mesh：`run/<case>/delivery/{AB_surface,MULTI_surface,GT_display}.ply`；头部：`run/<case>/heads/{AB_BASE,AB_2D}/head.ply`。Is4.8没有AB_2D目录，按CELLS.json引用AB_BASE。所有MULTI格也是显式别名，无重复拟合。
