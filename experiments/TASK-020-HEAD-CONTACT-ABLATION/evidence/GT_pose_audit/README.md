# TASK-019 基底朝向复核

原分支为 zheng1524/ring-first-3d 的 exp/TASK-019-FROZEN-HERO-SOLID-FIT，提交 9faf5a7c12ab4e9780acc1de0e07b2fcbbe3975c。复核在该提交公布的四例输出上完成。原预测、来源曲面和相机保持冻结。三个 PLY 是重新摆位到各自预测坐标的 GT，单位 mm。与原结果包相应病例的 delivery/body_only.ply 原位叠加即可（勿单独居中）。

## 如何看图

每行同尺度正交侧视。左列使用旧的共同头部变换，右列将两个平面朝向实体一侧的法向对齐，并将底面面积质心重合。闭合轮廓是预测与 GT 三角面的投影；两条底盖线用来辨别方向。原始 GT 无人工底盖面标签，这里采用几何上可识别的外侧平面。Ip20 预测自身采用弱基底且接触面很小，右图是底面对照下的一个摆位，绕轴朝向和内镜中的绝对位置仍不确定。Ip10.3 未提取到满足本规则的大平面，保留未定状态。

## 计算与复核

audit.py 读取原包中每例的 delivery/body_only.ply、delivery/gt_aligned.ply、prediction/BASE.json 与 evaluation/GT.json。根据已保存的刚体变换恢复 GT 作者坐标里的顶点；在法向和面偏移相同的三角面中找最大面积组，再检验共面、全体 GT 顶点位于一侧、片面积至少占 GT 表面 1%。预测底面来自冻结平面与共面三角形。表中角度比较两侧指向实体内部的法向，旧版表内独立配准用同一对法向单独计算。预测与 GT 的高度分别沿自身法向从基底测至最高点。

新版仅刚体旋转和平移 GT。优先沿用已有独立对齐的同侧初值；若其朝向相反，则从历史共同头部候选中选几何残差最小的同侧初值。保留初值的面内方向，再使底面法向和面积质心重合。此口径便于比较高度、宽度、接触面积及头柄关系。它不代表唯一体内姿态，也不取代原报告的距离评分。输出核验包括刚体行列式、共面误差、顶点/面索引重读一致。orientation.csv 和 transforms.json 保存角度、尺寸与双版本变换。精确原网格 SHA 已与 TASK-019 结果包的交付清单逐项比对。

从解压后含 run 子目录的 TASK-019 工程/结果根运行

```bash
python audit.py /path/to/TASK-019-FROZEN-HERO-SOLID-FIT /path/to/new-review
```

依赖 Python、NumPy、SciPy、VTK、Matplotlib、Pillow。原任务和来源见 [TASK-019 技术报告](https://github.com/zheng1524/ring-first-3d/blob/9faf5a7c12ab4e9780acc1de0e07b2fcbbe3975c/experiments/TASK-019-FROZEN-HERO-SOLID-FIT/TECHNICAL_REPORT.md)。
