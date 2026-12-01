"""Tables and technical interpretation from all six frozen cases, including failures."""
from common021 import *
import argparse,math

def md(headers,rows):return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']+['| '+' | '.join(map(str,r))+' |' for r in rows])+'\n'
def fmt(x,n=3):return f'{x:.{n}f}' if x is not None and np.isfinite(x) else 'NOT_EVALUABLE'

def main(run):
 rows=read(run/'RESULTS.json');capture=read(run/'CAPTURE_STATUS.json');aud=read(run/'POSTFREEZE_AUDIT.json');pairs={c['id']:[next(r for r in rows if r['case']==c['id'] and r['cell']==k) for k in ['AB_BASE','AB_2D']] for c in CASES};source_rows=[];frame_rows=[];nonhead=[]
 for case in CASES:
  f=run/case['id'];s=read(f/'registration/SELECTED.json');sel=read(f/'arcs/SELECTION.json');reg=read(f/'evaluation/REGISTRATION_ACCOUNTING.json');ca=next(r for r in capture if r['case']==case['id']);attempts=read(f/'registration/ATTEMPTS.json');best=max(attempts,key=lambda r:r['unique_area_mm2']);selected=[r for r in sel['rows'] if r['selected']]
  compact=lambda v:v['frame'].split('_single_refY_')[-1]
  source_rows.append([case['id'],f'{ca["available_N"]}/{ca["eligible_N"]}',f'{reg["candidate_geometric_pass_N"]}/{len(attempts)}',','.join(x['label']+':'+x['video'].split('_')[-1]+'/'+str(x['target_raw']) for x in s),'仅A/B；C/D=0','0',f'{best["unique_area_mm2"]:.3f} / {best["conflict_area_mm2"]:.3f}', '<br>'.join(compact(v) for v in selected) or '无 ≥24 点帧',fmt(sel['all_max_angle_deg'],2)+' / '+fmt(sel['selected_max_angle_deg'],2)])
  frame_rows.extend([dict(case=case['id'],all_FIT_max_angle_deg=sel['all_max_angle_deg'],selected_max_angle_deg=sel['selected_max_angle_deg'],**r) for r in sel['rows']])
  z=dict(np.load(f/'evaluation/RELEASED_FACES.npz'));w=np.repeat(z['face_area_mm2'][:,None]/3,3,axis=1);external=~z['head_proxy'];values=[float(w[external&z[k]].sum()) for k in ['old_inside','new_inside']];nonhead.append(dict(case=case['id'],external_proxy_area_mm2=float(w[external].sum()),old_included_external_mm2=values[0],new_included_external_mm2=values[1],change_mm2=values[1]-values[0],scope='same frozen AB head/nonhead nearest-sample proxy, not anatomical stalk annotation'))
  for r in rows:
   if r['case']==case['id']:r['AB_nonhead_included_mm2']=values[0 if r['actual_result']=='AB_BASE' else 1];r['AB_nonhead_total_mm2']=float(w[external].sum())
 table(run/'RESULTS.csv',rows);save(run/'RESULTS.json',rows);table(run/'FRAME_SELECTION_TABLE.csv',frame_rows);table(run/'NONHEAD_ACCOUNTING.csv',nonhead);save(run/'NONHEAD_ACCOUNTING.json',nonhead)
 improving=[c for c,(a,b) in pairs.items() if np.isfinite(a['HOLDOUT_edge_absolute_mean_px']) and b['HOLDOUT_edge_absolute_mean_px']<a['HOLDOUT_edge_absolute_mean_px']]
 p=['# TASK-021 v2｜六例多 HERO 与二维头缘粗试验\n',
 '**新增 HERO：本轮正式新增可信面积为 0 mm²。** 全部 202 份可用记录中 59 份通过严格 FIT/父帧筛选；保留12份冻结A/B，对其余47份作首轮配准检查。Is4.8 有5份候选通过几何连接/残差检查，但没有候选同时通过面积与冲突门槛。六例均为 `ONLY_TWO_SOURCES`。这是预先固定策略下的否定结果，不能推断所有第三视角均无价值；本轮没有可用于实证比较的三源/四源收益。\n',
 f'**额外二维调整：{len(improving)}/5 个可执行病例的留出头缘代理绝对误差降低；Is4.8 不可评价。** 该误差来自真实分割边界与DXY头部曲线的交集代理，不是人工解剖头缘真值。RGB复核发现Ip20少量疑似柄端进入代理，不能把代理改善直接等同于真实头部准确度全面改善。\n',
 '**仍有膨胀与支持损失：本轮不通过“稳定纠正头部且守住可信观测”的整体验收。** 五次更新体积全部增加。Ip20、Ip10.3、Ip8.8长轴略缩，其余轴增大；Ip12从224.37增至662.19 mm³，共同A/B头部包含率从92.42%降至64.35%，即便实拍轮廓和独立GT形状分数变好，也须保留为明显失败。没有拟合或生成柄。\n',
 '[Ip20重点图](figures/Ip20_R10_005_DETAIL.png) · [Ip10.3重点图](figures/Ip103_R5_DETAIL.png) · [其余四例总览](figures/OTHER_FOUR_OVERVIEW.png)\n',
 '## 两张主表\n',
 '### 1. 来源与二维帧（六个真实独立实体/配置）\n',
 '“几何过关”只计非A/B候选，要求可靠连接、偏移相容、校正后首交残差通过；正式纳入还要面积/冲突门槛通过。冻结A/B不重新验收。拒绝候选的独有面积不等于正式新增可信面积；最后一列依次为全FIT/实际选中方向最大夹角。\n',
 md(['病例','可用/合资格','候选几何过关/候选数','冻结来源原帧','实际来源','正式新增 mm²','最大独有候选：独有/冲突 mm²','选中二维FIT帧','全/选中角度°'],source_rows),
 '原帧、父帧、每源校正量、原面数、去重/冲突面积及未采用原因见 [SOURCE_TABLE.csv](run/SOURCE_TABLE.csv)（59份合资格来源）；完整候选连接、训练/验证点数与P95见各例 `registration/ATTEMPTS.json`。逐帧DXY身份、P/Q计数、共享HERO父帧、方向簇权重见 [FRAME_SELECTION_TABLE.csv](run/FRAME_SELECTION_TABLE.csv)。逐源进入头部与保留外伸样本见 [SOURCE_FIT_ACCOUNTING.csv](run/SOURCE_FIT_ACCOUNTING.csv)。\n',
 '### 2. 四格结果（24格，11个不同冻结头部；别名不重复拟合）\n',
 'AB_BASE=020双源基线，AB_2D=增加二维更新；MULTI两格均引用对应AB格。Is4.8二维格为未执行、保留基线，不是优化成功。三轴为模型固有轴的完整长度，截底后实体范围可能不同。头部包含率采用固定AB原面积域；前景包括真实分割内的柄，不能当纯头部召回率。\n']
 rr=[]
 for r in rows:
  rr.append([r['case'],r['cell']+(' → '+r['actual_result'] if r['alias'] else ''),' / '.join(fmt(x,2) for x in r['axes_full_mm']),fmt(r['long_short_ratio'],2),fmt(r['volume_mm3'],2),fmt(r['AB_head_inclusion']*100,2),fmt(r['HOLDOUT_edge_overshoot_mean_px'],2)+' / '+fmt(r['HOLDOUT_edge_undershoot_mean_px'],2),fmt(r['FIT_foreground_coverage']*100,2)+' / '+str(r['FIT_background_outside_N']),fmt(r['HOLDOUT_foreground_coverage']*100,2)+' / '+str(r['HOLDOUT_background_outside_N']),fmt(r['GT_symmetric_mean_mm'])+' / '+fmt(r['GT_symmetric_P95_mm']),fmt(r['GT_coverage_05mm']*100,1)+' / '+fmt(r['GT_precision_05mm']*100,1)])
 p+=[md(['病例','格/引用','三轴 mm','长短比','体积 mm³','共同头部包含%','留出过/欠伸 px','FIT覆盖%/BG像素','留出覆盖%/BG像素','GT双向均值/P95 mm','GT覆盖/精确率@0.5mm %'],rr),
 '完整精度及分母见 [RESULTS.csv](run/RESULTS.csv)：分列入选FIT、其余FIT、全部FIT及留出；头缘过/欠伸均值与P95、GT两个方向均值/P95、全AB/扩展域面积与包含率、推断底盖面积。C/D独有头部和外伸面积均为0。逐帧投影见 [PER_FRAME.csv](run/PER_FRAME.csv)；含分组重复行，应按病例/格/role/原帧去重，不能把FIT与FIT_SELECTED/REST相加重复统计。\n',
 '## 逐例解释与剩余外伸\n']
 for case,(a,b) in pairs.items():
  n=next(x for x in nonhead if x['case']==case);p.append(f'- **{case}**：长轴 {max(a["axes_full_mm"]):.3f}→{max(b["axes_full_mm"]):.3f} mm，体积 {a["volume_mm3"]:.2f}→{b["volume_mm3"]:.2f} mm³；共同头部包含 {(a["AB_head_inclusion"]*100):.2f}%→{(b["AB_head_inclusion"]*100):.2f}%。留出头缘代理绝对误差 {fmt(a["HOLDOUT_edge_absolute_mean_px"])}→{fmt(b["HOLDOUT_edge_absolute_mean_px"])} px；背景越界 {a["HOLDOUT_background_outside_N"]}→{b["HOLDOUT_background_outside_N"]} px。已包入非头部代理面积 {n["old_included_external_mm2"]:.3f}→{n["new_included_external_mm2"]:.3f} mm²。\n')
 p+=['Ip20原帧005/685留出保留；该帧背景越界116→80 px，前景覆盖20416→20604/22277。右下轮廓变化改善有限，头部并未整体缩小。Ip10.3全FIT视线跨度51.51°，实际入选跨度44.99°；侧视约束使长轴11.173→10.892 mm，独立GT双向均值0.423→0.295 mm，但不能证明柄根朝向正确。\n',
 'IIa4.5改善欠伸与HERO包含，代价为留出背景32→157 px，独立GT双向均值略增。Ip8.8同样有覆盖收益和背景45→85 px的代价。Is4.8共16张FIT只有4个DXY观测P点（仅3点过像素筛选），没有24点以上帧；其二维格、头缘指标保留NOT_EVALUABLE/NaN。\n',
 'Ip20/Ip10.3可见分离壁片与仍未由头部解释的前景，值得后续单独验证柄；但不能用它们证明“头缘代理未吞柄”。非头部代理包含面积只是几何诊断，无解剖标签。Ip12应先修正头部深度/位置与头柄分离，当前直接接柄可能掩盖头部支持丢失；本轮不继续拟合柄或扩大来源。\n',
 '## GT口径、冻结边界与实现\n',
 'GT使用原作者Blender导出的毫米网格，固定尺度1；每个不同预测独立24初始旋转×最多60轮对称点到真实三角面刚体ICP，面积采样每侧6000、种子5005，无镜像/非刚性。主分数比较预测材料面F与完整GT（未验证GT底盖语义），预测推断底盖另以2000点统计。完整GT可能含柄，因此GT→预测距离也含缺失柄，不能视为纯头部误差；未报告体积误差或IoU。Ip10.3恢复此形状评分。各例 `evaluation/GT.json` 保存原GT/Blender哈希、全部独立变换、候选与方向指标。\n',
 '展示摆位由该例AB_BASE对完整GT的独立配准一次确定。IIa4.5、Is4.8检测GT平面法向与冻结基底同侧；本轮基线及更新的最佳姿态均未翻底。若翻底，代码仅选择原24个候选中的同侧者，不按根部、底面质心或最低点平移；评分姿态仍原样保存。所有病例近最优候选可有接近180°旋转差，朝向未定，展示不是已知部署位姿。真实帧上没有GT投影。\n',
 '先完成六例全源捕获和首轮配准，写入SURFACE_FREEZE；再引用原四例020头部、对新增两例各拟合一次020基线、对五例各更新一次；写入PREDICTION_FREEZE后才打开留出RGB/Mask/DXY及GT。原四例56FIT+14留出，新增两例24FIT+6留出，总80/20。源码仅在独立工作树内添加fit_body可选残差/初值回调，默认020残差经逐元素回归相同。历史P1仅用于018原稳定区域筛选，头部拟合进程审计钩子禁止P0/P1/GT/留出读取。来源/相机/Ring/底面/AB身份在二维阶段保持冻结。\n',
 '统一预设门槛详见 [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md)：各边32训练+32验证点；候选自身相机轴向增量±0.15mm/累计±0.40mm；参考提议跨度≤0.20mm，首交残差中位≤0.20/P95≤0.40mm；独有面积≥max(0.30mm²,AB面积1%)、冲突≤25%。所有候选按同一规则，不因全拒绝而放宽门槛。原A/B错层保留，因此严格要求新源相容所有冻结旧源可能偏保守，不能把这轮失败解释为自然界无可用第三观测。\n',
 '二维弧采用DXY P距真实分割边界≤2px、距selected_curve≤4px，法线内外2px分别为前景/背景，排除Ring/未知。每帧至少24点，拟合至多96点；补弧Q权重0。以AB中心定义射线角度，先选最长真实弧再贪心补方向，<7.5°连通簇合并计权。原两初值×65 nfev/九参数预算，真实弧概率残差权重8；弧内4px处的可见HERO首交约束容差0.3mm、权重4。软约束未能在Ip12守住可信头部，这一点是结果而不是省略的失败。\n',
 '多源接口支持任意源归属、来源相机/颜色、重新计算特征，以及C/D包络与曲率头部筛选；三源原面谱系和远端侧壁不自动为头部有工程测试。但实际无源过门槛，故C/D到头部支持的真实端到端回归不可评价；重点图保留最大独有区拒绝候选的原面ID追踪，只作为未采用诊断。A/B原面与校正后顶点回归容差1e-12mm。\n',
 '## 执行记录与复跑\n',
 '审计证据边界：HEAD_IO.json仅持久化续接进程的读取列表；首次进程在Is4.8中断前的内存IO列表未落盘。动态黑名单有40个留出RGB/Mask路径，预测清单中的留出DXY路径为空，因此不能单凭动态钩子证明全DXY边界。冻结源码的load_fit/select仅遍历FIT、首轮与续接日志、冻结前后哈希及明确的后冻结DXY收据共同提供证据；不声称拥有缺失的完整IO日志。\n',
 'Is4.8缺弧使首轮驱动触发NO_TRUE_HEAD_ARC断言，随后补齐“无证据保留基线”与断点续接；前三例已完成头部完全保留，无额外优化。首次评价因预测清单刻意未提供留出DXY路径而中断；冻结后从同一历史DXY库按原帧/RGB/Mask哈希解析缓存，未运行新DXY算法或更改预测。评价复核把每帧≥24点门槛补到评分端，排除误导性的单点Is4.8分数。失败日志和修正说明均保留在evidence与POSTFREEZE_AUDIT。\n',
 '基线提交 `678e0a09255eb1d815d0c674b0e7ffdf357240c2`；首个实现提交 `6e96469d1`；预测冻结内保存实际源码SHA-256（首轮捕获时仍基于未提交工作文件，因此不把其base commit当作代码内容证明）。最终内容提交与ZIP摘要见 DELIVERY_RECEIPT.json，远端回读见 SYNC_VERIFICATION.json。\n',
 '```bash\ncd /home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-021\nsource experiments/TASK-021-MULTI-HERO-HEAD-REFINEMENT/env.sh\n"$TASK021_PYTHON" experiments/TASK-021-MULTI-HERO-HEAD-REFINEMENT/code/verify021.py\n# 需原工作站的只读历史缓存；输出目录必须不存在。此入口交付后不自动执行。\nbash experiments/TASK-021-MULTI-HERO-HEAD-REFINEMENT/reproduce021.sh /absolute/new/task021/run\n```\n',
 '复跑入口通过bash语法与阶段接口检查；为遵守每有效格一次粗试验预算，没有额外执行全流程复拟合。轻量ZIP含所有正式冻结曲面、头部、来源映射、GT展示、表格、配置、代码和收据；未打包全视频、完整候选池、虚拟环境或大权重，完整科学复跑须原工作站只读上游。ZIP内部MANIFEST.json校验其实际包含的文件；原始冻结收据还引用本地完整候选池，不能在精简包中声称全部缓存齐全。\n',
 '六例处理结束；不扩全量、不增第三轮优化、不自动开启柄任务。\n']
 (run.parent/'TECHNICAL_REPORT.md').write_text('\n'.join(p));(run.parent/'README.md').write_text('# TASK-021 v2 本地可视化入口\n\n[技术报告](TECHNICAL_REPORT.md)\n\n- [Ip20：真实帧与前/侧视](figures/Ip20_R10_005_DETAIL.png)\n- [Ip10.3：真实帧与前/侧视](figures/Ip103_R5_DETAIL.png)\n- [其余四例总览](figures/OTHER_FOUR_OVERVIEW.png)\n- [四格完整指标](run/RESULTS.csv)\n- [59份来源与父帧](run/SOURCE_TABLE.csv)\n- [二维帧选择与角度](run/FRAME_SELECTION_TABLE.csv)\n\nmesh：`run/<case>/delivery/{AB_surface,MULTI_surface,GT_display}.ply`；头部：`run/<case>/heads/{AB_BASE,AB_2D}/head.ply`。Is4.8没有AB_2D目录，按CELLS.json引用AB_BASE。所有MULTI格也是显式别名，无重复拟合。\n')
 print('REPORT_READY',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,default=TASK21/'run');main(p.parse_args().run)
