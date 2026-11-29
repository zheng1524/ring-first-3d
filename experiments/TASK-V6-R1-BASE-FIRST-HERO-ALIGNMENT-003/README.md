# 截断优先与 HERO 相对对齐 003

从002冻结提交`5a3b02446d76d681eed3521560fe3b99d1312362`与其本地正式消费者读取93配置。独立输出，不写上游、不重求M4、不重跑DXY/HERO。公共基底本轮固定，只有真实重叠支持的来源可增加有界轴向校正。

```bash
cd /home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-R1-BASE-FIRST-003/experiments/TASK-V6-R1-BASE-FIRST-HERO-ALIGNMENT-003
bash run_python.sh -m unittest discover -s code -p 'test_*.py'
# FREEZE.json记录已完成的五组样例与统一源码/配置；已有完整缓存先验证再复用。
bash run_python.sh code/batch003.py --workers 2
bash run_python.sh code/batch003.py --workers 2 --review
bash run_python.sh code/deliver003.py
```

单配置：`bash run_python.sh code/run003.py --groups GP_IIa_4.5mm_closed_R10_single_refY --configuration 004`。

审阅入口：`gallery/index.html`。两类最终图保持原布局；四阶段数值留在EVALUATION.json，不增加中间状态面板。原始002及其完整二维过程通过链接保留。

接口：`ALIGNED_INITIALIZATION_INDEX.json`、`code/consume003.py::load_configuration`和`corrected_source`。原002交付体、完整母体、先裁WORK_BODY、最终BODY以及基底平面各自可核验。主体底盖始终是推断面，不能作为实测HERO深度。每来源只作参考相机射线上的整体轴深度偏置；累计b和相对002新增delta分开记录。可共享的背景仅作用于该来源原背景像素，不扩展到Ring或其他来源。

`OVERLAP.npz`保存固定真实三角面对应的原面ID、barycentric、原始点、射线、法向、来源，以及背景局部邻居；`ALIGNMENT.json`保存拟合支持、缺对应、跨视角FIT P/Q/Mask接受检查、前后真实三角recast和共同/差分形状残差。无证据保留002，不用同源投影不变证明质量。所有旧输入/变换保持原尺度、原身份。

源码与绝对路径绑定由冻结锁保护；异机恢复需显式映射原002/R1依赖，不能将本机结果冒充可无输入重现。`evidence/PRESERVE_DEPENDENCIES.csv`和`ARCHIVE_MANIFEST.json`列需要保留的文件。真实GT未参与且不可评价。
