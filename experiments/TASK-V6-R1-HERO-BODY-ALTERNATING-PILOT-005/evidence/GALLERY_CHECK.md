# 005 选图检查

六个独立息肉、10个配置（含一个同起点二维对照），已生成并目视检查24张PNG。每视频固定3帧含HOLDOUT，DXY/P0/P1/P2使用同一真实RGB、K/c2w及该视频冻结CAD。每配置仅一张同尺度几何与真实三角截面图。没有读取GT。

- IIa9.5联合及二维对照：投影差异较小，实际位移分布与毫米色标可区分；不是用图像相似代替形态评价。
- IIa4.5与IIa5.2：薄主体、来源错层与P0/P1/P2截面均保留，未扩大垂直尺度美化。
- Ip10.3：局部位移与头颈附近未解释观测可见；图没有额外补柄。
- Ip12两视频：NO_ACCEPTED_UPDATE完整展示，原有CAD冲突和轮廓不合保留。
- Is10.5/004：明确REJECT_VIDEO_SEVERE_RING_CAD；真实图出现工作体与Ring不合理遮挡，逐面冲突红标及截面穿入清楚，P0=P1=P2。005保持VIDEO_LOCAL，未与004强行共同展示。

高主体图例越出画布的问题已修正，仅重新渲染既有几何PNG；未增加图表、未重跑RGB或科研预测。所有COMPLETE登记文件在渲染后逐一复核SHA，无变化；详见GALLERY_CHECK.json。

建议报告链接：IIa9.5联合GEOMETRY_SECTIONS.png、同组JOINT_2D_CONTROL图、Is10.5/004的RGB_004.png及GEOMETRY_SECTIONS.png。其余完整小图集在gallery/index.html。

## 冻结后独立GT截面补充

经人工任务授权、核验2033aa8a0527…预测冻结后，仅为预定IIa4.5/JOINT与Ip10.3/JOINT各补一张GT_SECTION.png（总计26张PNG），并目视检查。左侧各状态独立SE(3)、右侧固定P0变换，统一GT原生XZ、bbox中心平面和同尺度。GT全原面黑色，预测材料面彩色、推断底盖点线；明确aligned-shape-only、mm、no absolute Ring pose。

IIa4.5的预测高度与GT仍有明显差距，Ip10.3的GT柄部未被当前工作体覆盖；均原样保留，不因误差更换角度或修改预测/评分。GT_SECTION_REVIEW及GT_SECTION_CHECK记录输入与评分SHA；普通观测图的GT访问前检查仍独立保留。
