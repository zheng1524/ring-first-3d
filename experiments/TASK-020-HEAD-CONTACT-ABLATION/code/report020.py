"""Compact four-case before/after report and local visualization index."""
from pilot020 import *
import html

def table(headers,rows):return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']+['| '+' | '.join(map(str,r))+' |' for r in rows])+'\n'
def main(run):
 out=run.parent;summary=read(run/'SUMMARY.json');rel=read(run/'RELEASED_AREA.json');bycase={c:{r['arm']:r for r in summary if r['case']==c} for c in CASES};freeze=read(run/'PREDICTION_FREEZE.json');fr=read(out/'figures/IP20_REAL_FRAME.json');parts=[]
 parts.append('''# TASK-020｜取消头部强制触底，修正 GT 摆位

四例各完成一次新增粗拟合，已经停止实验。唯一损失变化是取消头部在基底上方时的向下接触罚项；原平面、防埋入项、初始化、权重和预算不变。**强制触底对 Ip20 的过度膨胀影响明显，对 Ip10.3 影响很小，IIa4.5 和 Is4.8 无变化。** 缩小 Ip20 大幅减少背景越界，但确实损失部分真实前景与可信头部支持，不能把所有释放区域认定为柄。

[一页四例多视角对照](figures/FOUR_CASE_COMPARISON.png) · [Ip20 最有判别力实拍](figures/IP20_REAL_FRAME.png) · [本地可视化入口](INDEX.html) · [结果包](delivery/TASK-020_RESULTS.zip)

## 四例前后指标表

全部箭头为 **019 → 新头部**。包含公差 0.15 mm；HERO 分母为完整冻结 A/B 原面面积，保留分离片和初始化未采用区域。离底间隙为导出网格顶点到同一冻结基底平面的最小非负距离。FIT 和留出单独累计，不把像素或展示方向当独立病例。
''')
 headers=['病例（FIT/留出）','体积 mm³','离底 mm','HERO 包含 %','FIT 前景覆盖 %','FIT 背景越界 px','留出前景覆盖 %','留出背景越界 px'];rows=[]
 for c in CASES:
  a,b=bycase[c]['OLD'],bycase[c]['NEW'];n='8/2' if c=='Ip20_R10_005' else '16/4';rows.append([c+' ('+n+')',f"{a['volume_mm3']:.3f} → {b['volume_mm3']:.3f}",f"{a['bottom_gap_mm']:.3f} → {b['bottom_gap_mm']:.3f}",f"{a['HERO_coverage']*100:.2f} → {b['HERO_coverage']*100:.2f}",f"{a['FIT_foreground_coverage']*100:.2f} → {b['FIT_foreground_coverage']*100:.2f}",f"{a['FIT_background_outside_N']} → {b['FIT_background_outside_N']}",f"{a['HOLDOUT_foreground_coverage']*100:.2f} → {b['HOLDOUT_foreground_coverage']*100:.2f}",f"{a['HOLDOUT_background_outside_N']} → {b['HOLDOUT_background_outside_N']}"])
 parts.append(table(headers,rows))
 parts.append('''4 枚物理息肉、4 配置、8 个原 HERO 来源；每臂 56 FIT、14 留出，逐帧成对共 140 行，见 [PER_FRAME.csv](run/PER_FRAME.csv)。共同前景分母（FIT/留出像素）：Ip20 218227/48851，Ip103 171909/48361，IIa 43344/10936，Is 47753/12025。Ring 遮挡与未知像素独立保留，完整数值见 [SUMMARY.csv](run/SUMMARY.csv)。

Ip20 体积减少 4719.521 mm³（60.07%），留出背景越界减少 9074 px（97.93%），代价是留出前景净损失 3872 px、覆盖下降 7.93 个百分点；FIT 背景越界下降 96.86%，前景覆盖下降 7.96 个百分点。HERO 总包含率提高 13.55 个百分点，说明变化不是简单从原实体上削去体积，而是同一初始化和预算下，优化的中心、朝向及轴长共同改变。控制变量仅一个罚项，这一结果包含粗优化轨迹的影响，不是对体积作解析因果分解。

Ip103 体积仅下降 0.617 mm³（约 0.13%），留出背景像素不变，前景覆盖下降约 0.019 个百分点。IIa、Is 的新旧参数/网格几何逐元素一致。四个新头部均闭合、单连通、朝向一致、非零体积且无非邻接三角面自交。Ip20 新头部没有推断底盖；最低网格间隙 12.192 mm，解析椭球间隙 12.167 mm，差异来自离散网格采样。其余仍与原平面相交并按旧逻辑封底。

## 原 HERO 面的释放与头部代价

“释放”定义为同一原面同一积分点在旧头部内/边界公差内，而在新头部外；每面三个对称重心点按原面积积分。下图和导出 `hero_released_faces.ply` 用同一洋红色标出相关原面，原面 ID/来源 ID 保存在 RELEASED_FACES.npz。显示会涂满含释放点的整个三角面，定量面积仅计释放部分；两者不混用。

头部/非头部区由 019 冻结头部支持点在同来源内最近邻延拓到积分点，仅为几何代理。法向可靠性也沿用冻结特征；未根据新预测或 GT 改标签。
''')
 parts.append(table(['病例','旧包住→新释放 mm²','其中原头部代理 mm²','其中可靠内法向头部代理 mm²','原非头部代理 mm²','新增包含 mm²'],[[r['case'],f"{r['released_area_mm2']:.4f}",f"{r['released_head_proxy_area_mm2']:.4f}",f"{r['released_reliable_head_proxy_area_mm2']:.4f}",f"{r['released_nonhead_proxy_area_mm2']:.4f}",f"{r['newly_gained_area_mm2']:.4f}"] for r in rel[:2]]))
 parts.append('''Ip20 释放的 23.897 mm² 非头部代理区域包含下方分离/外伸片，可能有柄壁，值得作为下一轮候选检查；但其中的解剖身份与连接位置尚未证实。7.898 mm² 在原头部支持内，其中 7.446 mm² 有可靠内向法向，属于必须保留的头部损失反证。原头部代理的整体包含率由 69.53% 升至 90.09%，所以局部损失与整体改善同时存在。新增包含 111.273 mm² 抵消并超过释放的 31.794 mm²，不能只报净增而隐藏损失。

Ip103 仅释放 0.0711 mm²（头部代理 0.0211，外部代理 0.0500），不足以声称解除触底后暴露了新柄结构；原外伸仍值得未来依赖 FIT 侧壁证据检查，但本轮消融几乎没有改变它。IIa/Is 没有释放面。
''')
 parts.append(f'''Ip20 展示帧为 **005/{fr['frame']['id']}（真正留出）**：旧/新背景越界 {fr['OLD']['background_outside_N']}/{fr['NEW']['background_outside_N']} px，逐像素消除背景 {fr['removed_background_N']} px、新增背景 {fr['added_background_N']} px；损失前景 {fr['lost_foreground_N']} px、新增前景 {fr['gained_foreground_N']} px。图上损失不仅位于下方外伸投影，也包括头部右下边缘窄带。因此不能把全部实拍前景损失解释成“去掉多余柄”。帧在冻结后，从两个留出帧中按背景变化与前景计数变化之和/前景分母选择，仅用于展示，不回流拟合。\n''')
 parts.append('''## 同侧 GT 摆位与双向距离

严格复用用户提供 `TASK019_GT_pose_audit.zip` 的 `original_GT_mm_to_prediction` 矩阵和三个 `*_gt_same_side.ply`，原矩阵不改，不重新 ICP，不把 GT 底部平移到新头部最低点。核验了审计包引用的 019 body/原对齐 GT SHA、作者公制 GT/Blender SHA、旋转正交性与行列式，以及原 GT 经矩阵变换与提供 PLY 的逐点一致性。尺度始终为 1。

这是几何基底同侧、面积质心对齐的参考摆位，绕基底法向的朝向及真实内镜绝对位姿仍不唯一，尤其 Ip20 基底本来较弱。Ip103 没有可靠几何大平面，**朝向未定，GT 距离记 NaN，不展示强行摆位的 GT**。这里只比较三例在完全相同摆位下的新旧头部，不能把参考摆位当端到端定位结果。

沿用 019 同一口径：预测非推断底盖面 `F` 对完整原 GT 面；GT 缺少作者语义盖标签，因此可能含作者底面。每侧 6000 个面积均匀样本，同随机种子 5005；以下均值/P95 单位 mm。新悬空头部的完整闭合表面属于头部表面，不凭 GT 定义新的裁剪。整物体积误差/IoU 仍不因几何基底审核而自动变得语义可比，本轮不报告。
''')
 gtrows=[];caprows=[]
 for c in CASES:
  gt=read(run/c/'evaluation/GT.json')
  for arm in ['OLD','NEW']:
   if gt[arm] is None:gtrows.append([c,arm,'NaN','NaN','朝向未定']);continue
   m=gt[arm]['material'];cap=gt[arm]['inferred_cap'];gtrows.append([c,arm,f"{m['pred_to_GT']['mean_mm']:.3f} / {m['pred_to_GT']['p95_mm']:.3f}",f"{m['GT_to_pred']['mean_mm']:.3f} / {m['GT_to_pred']['p95_mm']:.3f}",'同一审计包矩阵']);caprows.append([c,arm,f"{cap['area_mm2']:.3f}",f"{cap['mean_mm']:.3f} / {cap['P95_mm']:.3f}" if cap['area_mm2'] else 'NaN：无推断底盖'])
 parts.append(table(['病例','臂','预测→GT mean / P95','GT→预测 mean / P95','状态'],gtrows))
 parts.append('推断底盖单列（到完整 GT 的距离，仅描述几何位置，不是盖精度）：\n'+table(['病例','臂','盖面积 mm²','盖→GT mean / P95 mm'],caprows))
 parts.append('''在固定同侧摆位下，Ip20 新头部的预测→GT均值略降，但 GT→预测均值变大；GT 的柄及头部位置差仍未解释。不能因新头部缩小就宣布 GT 形状恢复成功。IIa/Is 的评价变化仅来自本轮采用纠正后的 GT 摆位，新旧头部本身相同，不能把它算作拟合改善。

## 运行、冻结与验证
''')
 parts.append(f'''基线 `{BASE}`；预测执行提交 `{freeze['code_commit']}`；四例冻结时间 `{freeze['UTC']}`。修改仅为 `fit019.py::fit_body` 中 `[max(0,height-extent+.05), ...]` 的第一项替换为 `0.0`，残差向量长度不变。旧臂直接读取原 019 冻结预测，不重跑。四次新调用各保留原来两初值、每初值最多 65 次 nfev；没有重启调参、增加来源/管体或逐帧优化。四例选中初值的 nfev 依次为 16、13、7、9，均正常满足停止条件；这仍是有边界的粗拟合，不代表全局最优。\n''')
 parts.append('''冻结原 A/B、相机、Ring、FEATURES、BASE，逐元素核对新旧初始化与 Q0 完全相同。每次先写 FIT_STARTED，输出目录已存在时禁止再次拟合。FIT 阶段沿用 019 访问禁令，不解码留出与 GT；四例 40 个输出/账本文件及核心源码哈希冻结后，才打开审计包、留出 RGB/Mask 和 GT。旧臂 FIT 投影与 019 记录完全一致，留出由相同函数重新算，两臂共同分母。

图均由实际 PLY 渲染；前/右两正交视角沿 A 相机轴，同一病例全部对象共用取景中心、宽度、毫米/像素，保留分离片和 GT；不同病例按自身尺寸定视野。相机参数、底面示意圆及渲染器 SHA 见 figures/CAMERAS.json。实拍图只投影预测与 Ring，不投影 GT。

基线测试 8+11 项通过；新增 6 项测试先出现预期两项失败，唯一罚项修改后通过。资产验证见 [VERIFICATION.json](run/VERIFICATION.json)：原 019 的 252 个冻结文件、020 的 40 个冻结输出、初始化、每臂 56/14 帧、原面映射、三份原样 GT 矩阵、网格/图像均核对。绘图阶段曾因 Trimesh 只读质心数组的原地操作失败，改用数组副本后生成，失败日志保留；未改预测或重新拟合。单智能体自审，未声称独立审查。原脏工作区状态计数保持不变，历史冻结项目只读。

复核：`bash reproduce.sh --verify`。复跑：`bash reproduce.sh /绝对路径/全新输出目录`，只在显式执行时产生新四例，现有冻结目录不可覆盖。原工作站需要指定 019 真实数据与原环境、历史 git 几何内核、018 渲染器、以及本包保留的 GT 审计资产。复跑不会重新选择/求解 GT 摆位。轻量 ZIP 保留新头部 NPZ/PLY、旧头部/冻结曲面/同侧 GT PLY、原面释放映射、表格、图、源码和哈希；不含全量视频、环境和大权重。最终代码提交记录于 delivery/PACKAGE_MANIFEST.json。

本轮结论：Ip20 值得在下一轮明确批准的任务中，针对原侧壁和分离片检验局部连接，并同时保护损失的头缘；Ip103 不支持把触底惩罚视为主要外伸问题。IIa/Is 无需因本次消融再改头部。本轮四例交付后停止，不拟合柄、不扩批。
''')
 (out/'TECHNICAL_REPORT.md').write_text('\n'.join(parts))
 head='<tr>'+''.join('<th>'+html.escape(x)+'</th>' for x in headers)+'</tr>';body=''.join('<tr>'+''.join('<td>'+html.escape(str(x))+'</td>' for x in row)+'</tr>' for row in rows)
 links=''.join('<li>'+c+': '+ ' · '.join(f'<a href="run/{c}/delivery/{name}.ply">{label}</a>' for name,label in [('new_head','新头部'),('old_head','019头部'),('hero_released_faces','释放面着色HERO')])+ (' · <a href="run/'+c+'/delivery/gt_same_side.ply">固定同侧GT</a>' if c!='Ip103_R5' else ' · GT朝向未定')+'</li>' for c in CASES)
 (out/'INDEX.html').write_text('''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>TASK-020 四例消融</title><style>body{font:16px/1.7 system-ui,sans-serif;max-width:1600px;margin:auto;padding:25px;color:#253345;background:#f5f7f8}img{width:100%;background:white}table{border-collapse:collapse;width:100%;font-size:14px;background:white}th,td{border:1px solid #d7dfe5;padding:8px}a{color:#1265a8}.scroll{overflow-x:auto}</style><h1>TASK-020｜只取消头部强制触底</h1><p>四例已结束。Ip20 体积下降60.07%，留出背景越界下降97.93%，但前景覆盖下降7.93个百分点；Ip103变化很小，IIa/Is不变。GT保持给定同侧摆位，Ip103朝向未定。</p><p><a href="TECHNICAL_REPORT.md">技术报告</a> · <a href="run/SUMMARY.csv">前后指标CSV</a> · <a href="run/PER_FRAME.csv">逐帧FIT/留出CSV</a> · <a href="delivery/TASK-020_RESULTS.zip">结果ZIP</a></p><div class="scroll"><table>'''+head+body+'</table></div><h2>四例同尺度多视角</h2><a href="figures/FOUR_CASE_COMPARISON.png"><img src="figures/FOUR_CASE_COMPARISON.png"></a><h2>Ip20 真实留出对照</h2><a href="figures/IP20_REAL_FRAME.png"><img src="figures/IP20_REAL_FRAME.png"></a><h2>原位网格（mm）</h2><ul>'+links+'</ul></html>')
 print('REPORT_AND_INDEX_READY',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,default=TASK20/'run');main(p.parse_args().run)
