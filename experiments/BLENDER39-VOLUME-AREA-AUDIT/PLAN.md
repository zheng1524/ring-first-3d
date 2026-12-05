# 39 组 Blender 核对与复算执行计划

授权：用户 2026-12-06 转交任务书并要求按任务书独立测算。测量定义直接采用任务书；不重做 Dxy 或 HERO 科研实验。

- [x] 从三个指定 Git 对象提取冻结输入并记录 commit、blob、SHA256；原始目录独立列组，Blender 目录独立列候选。
- [x] 从 Blender evaluated mesh 应用单位和世界变换，检查闭合、方向、退化面、组分；输出全部候选的毫米尺度 H/V/S。
- [x] 依据原始采集名、建模记录、尺寸区分候选；明确 Is6.5 与 Ip2.9 别名，实体身份保持未验证。
- [x] 固定配对样本；测试设计留一隔离、设计等权、真高复用系数，再输出 39 行表、汇总与折参数。
- [x] 完整重跑、独立网格公式交叉核验、源哈希复核、中文结论及关键图。

交付按任务书指定分支；提交与实测推送的最终 SHA 在人工回报中提供，不在本文件预先声明已同步。

文件：`collect_inputs.py` 读取冻结源与清单；`extract_blender.py` 原件 evaluated mesh；`audit_math.py` 几何及统计；`recompute.py` 两张表与图；`test_audit.py` 单位几何、分折和权重验证；`inputs/` 小型冻结表和审计证据；`results/` 逐组表、汇总表、折参数；`TECHNICAL_REPORT.md` 中文结论与方法。原件与网格保留本机，不提交。

验证：`python3 -m unittest discover -s . -p test_audit.py -v`；`python3 recompute.py --output /tmp/blender39-replay` 后逐文件比对；Blender 二次导出数值一致及原件哈希不变。所有未求值结果保留 NaN 与原因，所有主要统计明确共同样本和独立设计分母。
