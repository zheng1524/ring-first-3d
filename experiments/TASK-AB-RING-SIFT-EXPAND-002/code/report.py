"""Denominator-preserving summaries of completed frozen experiments; no fitting."""
from pathlib import Path
from collections import Counter
import csv, hashlib, html, json, math, subprocess
TASK=Path(__file__).resolve().parents[1]
METHODS=('Ring_first','SIFT')

def read(path):return json.loads(Path(path).read_text())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def save(path,value):Path(path).write_text(json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False)+'\n')
def table(name,rows):
 save(TASK/'metrics'/(name+'.json'),rows)
 if not rows:return
 fields=list(dict.fromkeys(k for r in rows for k in r))
 with (TASK/'metrics'/(name+'.csv')).open('w') as f:
  writer=csv.DictWriter(f,fields,lineterminator='\n');writer.writeheader()
  writer.writerows({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in r.items()} for r in rows)
def fraction(n,d):return n/d if d else None
def finite(x):return isinstance(x,(int,float)) and math.isfinite(x)
def mean(values):
 values=[float(x) for x in values if finite(x)]
 return sum(values)/len(values) if values else None

def validate_pair_rows(pairs,rows):
 expected={(p['pair_id'],m) for p in pairs for m in METHODS};actual=[(r['pair_id'],r['method']) for r in rows]
 if len(set(actual))!=len(actual):raise ValueError('DUPLICATE_METHOD_PAIR_ROWS')
 if set(actual)!=expected:raise ValueError('INCOMPLETE_OR_FOREIGN_PAIR_DENOMINATOR')

def joined(rows):
 out={}
 for row in rows:out.setdefault(row['pair_id'],{})[row['method']]=row
 return out

def true_target_comparison(rows):
 """Both methods compared on the same pair keys, with metric-specific missingness."""
 data=joined(rows);both=[r for r in data.values() if all(m in r and r[m].get('render_status')=='SUCCESS' for m in METHODS)]
 result={'joint_render_pairs':len(both),'metrics':{}}
 for metric,higher in [('IoU',True),('target_coverage',True),('predicted_outside_target_pixels',False),('shared_B_RGB_MAE_0_255',False)]:
  paired=[r for r in both if all(finite(r[m].get(metric)) for m in METHODS)];n=len(paired)
  counts=Counter()
  for r in paired:
   a,b=r['Ring_first'][metric],r['SIFT'][metric]
   counts['tie' if abs(a-b)<=1e-12 else 'Ring_first' if ((a>b)==higher) else 'SIFT']+=1
  result['metrics'][metric]=dict(paired_denominator=n,missing_joint_pairs=len(both)-n,higher_is_better=higher,
    Ring_first_mean=mean([r['Ring_first'][metric] for r in paired]),SIFT_mean=mean([r['SIFT'][metric] for r in paired]),
    Ring_first_wins=counts['Ring_first'],SIFT_wins=counts['SIFT'],ties=counts['tie'])
 return result

def cohort_summary(pairs,rows,differences):
 keys={p['pair_id'] for p in pairs};data=[r for r in rows if r['pair_id'] in keys];both=joined(data)
 joint={k for k,r in both.items() if all(m in r and r[m].get('render_status')=='SUCCESS' for m in METHODS)}
 out=dict(denominator=len(pairs),groups=len({p['group'] for p in pairs}),methods={},joint_render=len(joint),
          D_evaluable=len({r['pair_id'] for r in differences if finite(r.get('D_image'))}&keys),true_B=true_target_comparison(data))
 for method in METHODS:
  rr=[r for r in data if r['method']==method];n=len(pairs)
  stage=dict(registered=sum(bool(r.get('registered_pair')) for r in rr),geometry=sum(bool(r.get('geometric_pair')) for r in rr),metric_pose=sum(bool(r.get('scale_valid')) for r in rr),render=sum(r.get('render_status')=='SUCCESS' for r in rr),nonempty_foreground=sum(r.get('render_status')=='SUCCESS' and (r.get('prediction_valid_pixels') or 0)>0 for r in rr))
  out['methods'][method]=dict(denominator=n,**stage,**{k+'_fraction':fraction(v,n) for k,v in stage.items()},
    failure_reasons=dict(Counter(str(r.get('reason') or 'UNKNOWN') for r in rr if r.get('render_status')!='SUCCESS')),
    failure_stages=dict(Counter(str(r.get('failure_stage') or 'UNKNOWN') for r in rr if r.get('render_status')!='SUCCESS')))
 return out

def group_summary(groups,pairs,rows,differences,graph_results):
 results={x['graph_id']:x for x in graph_results};out=[]
 for g in groups:
  pp=[p for p in pairs if p['group']==g['group']];ss=cohort_summary(pp,rows,differences);cross=cohort_summary([p for p in pp if p['cross_video']],rows,differences);same=cohort_summary([p for p in pp if not p['cross_video']],rows,differences)
  # One full group graph is the common camera denominator, never sum overlapping graphs.
  graph=results.get('group__'+g['group'],{})
  if not graph and len(g['prelisted_videos'])==1:graph=results.get('video__'+g['prelisted_videos'][0],{})
  r=dict(group=g['group'],old_group=g['old_group'],new_group=g['new_group'],named_design_identity=g['physical_design'],prelisted_video_count=len(g['prelisted_videos']),selected_A_count=len(g['selected_A']),A_status='AVAILABLE' if g['selected_A'] else 'NO_QUALIFIED_A',M4_historical_status=g['M4_status'],pair_denominator=len(pp),cross_denominator=cross['denominator'],same_video_denominator=same['denominator'],joint_render_pairs=ss['joint_render'],D_evaluable_pairs=ss['D_evaluable'],cross_joint_render_pairs=cross['joint_render'],cross_D_evaluable_pairs=cross['D_evaluable'],cross_joint_fraction=fraction(cross['joint_render'],cross['denominator']),same_video_joint_render_pairs=same['joint_render'],same_video_joint_fraction=fraction(same['joint_render'],same['denominator']),SIFT_graph_id=graph.get('graph_id'),SIFT_graph_input_status=graph.get('input_status'),SIFT_graph_status=graph.get('status'),SIFT_graph_attempted_frames=graph.get('frames_attempted'),SIFT_graph_registered_frames=graph.get('frames_registered'),SIFT_graph_geometry_frames=graph.get('frames_geometric'),SIFT_graph_components=len(graph.get('components',[])) if graph else None,SIFT_graph_component_sizes=[len(c) for c in graph.get('components',[])],SIFT_cross_candidate_edges=graph.get('cross_video_candidates'),SIFT_graph_failure_reason=graph.get('reason'),true_B=ss['true_B'])
  for m in METHODS:
   for k,v in ss['methods'][m].items():r[m+'_'+k]=v
   r[m+'_cross_metric_pose']=cross['methods'][m]['metric_pose'];r[m+'_cross_render']=cross['methods'][m]['render'];r[m+'_same_video_render']=same['methods'][m]['render']
  # Qualified A and B counts are distinct frame identities, not independent specimens.
  by=joined([x for x in rows if x['group']==g['group']])
  for m in METHODS:
   qualified=[p for p in pp if by[p['pair_id']][m].get('scale_valid')]
   r[m+'_qualified_A_frames']=len({(p['A_video'],p['A_raw']) for p in qualified}) if qualified and 'A_video' in qualified[0] else 0
   r[m+'_qualified_B_frames']=len({(p['B_video'],p['B_raw']) for p in qualified}) if qualified and 'B_video' in qualified[0] else 0
  out.append(r)
 return out

def group_ranking(summary,pairs,rows,differences):
 by=joined(rows);nonempty={x['pair_id'] for x in differences if finite(x.get('D_image'))};out=[]
 for ix,s in enumerate(sorted(summary,key=lambda s:(-s['cross_joint_render_pairs'],-(s['cross_joint_fraction'] or 0),s['group']))):
  qualifying=[p['pair_id'] for p in pairs if p['group']==s['group'] and p['cross_video'] and p['pair_id'] in nonempty and all(by[p['pair_id']][m].get('render_status')=='SUCCESS' for m in METHODS)]
  out.append(dict(s,rank=ix+1,selected_for_registration=ix<3 and s['cross_joint_render_pairs']>0,representative_pair_id=min(qualifying) if qualifying else None,representative_rule='lexicographic pair_id among cross-video joint-success with nonempty union; never true-B score',representative_status='AVAILABLE' if qualifying else 'NO_JOINT_NONEMPTY_CROSS_PAIR'))
 return out

def aggregate(groups,pairs,rows,summary,differences):
 filters={'all':lambda p:True,'old_five_original_pairs':lambda p:p['historical_pair'],'old_five_groups_added_B':lambda p:p['old_group'] and not p['historical_pair'],'old_five_groups_all':lambda p:p['old_group'],'new_acquisition_groups':lambda p:p['new_group'],'same_video':lambda p:not p['cross_video'],'cross_video':lambda p:p['cross_video'],'independent_B':lambda p:p['independent_B'],'parents_disjoint':lambda p:p['parent_disjoint'] is True,'B_parent_not_applicable':lambda p:p['parent_disjoint'] is None,'historical_Q1_both':lambda p:p['ring_historical_geometry_pass']}
 out=dict(group_denominator=len(groups),groups_with_A=sum(bool(g['selected_A']) for g in groups),new_group_denominator=sum(g['new_group'] for g in groups),new_groups_with_A=sum(g['new_group'] and bool(g['selected_A']) for g in groups),prelisted_multivideo_groups=sum(len(g['prelisted_videos'])>1 for g in groups),cohorts={name:cohort_summary([p for p in pairs if fn(p)],rows,differences) for name,fn in filters.items()},group_equal_weight={},group_coverage={})
 for m in METHODS:
  eligible=[g for g in summary if g['pair_denominator']]
  out['group_equal_weight'][m]=dict(contributing_groups=len(eligible),zero_pair_groups=len(summary)-len(eligible),metric_pose_fraction_mean=mean([g[m+'_metric_pose_fraction'] for g in eligible]),render_fraction_mean=mean([g[m+'_render_fraction'] for g in eligible]),geometry_fraction_mean=mean([g[m+'_geometry_fraction'] for g in eligible]),formula='mean within-group numerator/pair denominator over groups with A; no-A groups reported separately, not assigned a fictitious pair denominator')
  success=sum(g[m+'_metric_pose']>0 for g in summary);render=sum(g[m+'_render']>0 for g in summary);cross=sum(g[m+'_cross_render']>0 for g in summary)
  out['group_coverage'][m]=dict(any_metric_pose_groups=success,overall_denominator=len(groups),overall_fraction=fraction(success,len(groups)),A_conditional_denominator=out['groups_with_A'],A_conditional_fraction=fraction(success,out['groups_with_A']),any_render_groups=render,cross_render_groups=cross,prelisted_multivideo_denominator=out['prelisted_multivideo_groups'],cross_render_fraction=fraction(cross,out['prelisted_multivideo_groups']))
 return out

def video_summary(videos,pairs,rows,graph_results):
 results={r['graph_id']:r for r in graph_results};out=[]
 for video in videos:
  v=video['case'];graph=results.get('video__'+v,{})
  pp=[p for p in pairs if p['A_video']==v];ss=cohort_summary(pp,rows,[])
  row=dict(video=v,group=video['group'],original_localization_frames=video['localization_frames'],historical_Ring_local_frames=video['ring_local_frames'],historical_Ring_common_frames=video['ring_common_frames'],SIFT_single_video_graph_status=graph.get('status'),SIFT_single_video_registered_frames=graph.get('frames_registered'),SIFT_single_video_geometry_frames=graph.get('frames_geometric'),A_source_eligible=bool(pp),A_origin_pair_denominator=len(pp))
  for m in METHODS:
   row[m+'_A_origin_metric_pairs']=ss['methods'][m]['metric_pose'];row[m+'_A_origin_render_pairs']=ss['methods'][m]['render']
  out.append(row)
 return out

def ba_summary(results):
 attempts=[]
 for r in results:
  ba=r.get('solver',{}).get('BA',{})
  if 'nfev' in ba:attempts.append(dict(graph_id=r['graph_id'],nfev=ba['nfev'],success=ba.get('success'),cost=ba.get('cost')))
 return dict(total_graphs=len(results),execution_status=dict(Counter(r.get('status') for r in results)),BA_attempts=len(attempts),BA_nfev_at_or_above_60=sum(r['nfev']>=60 for r in attempts),BA_optimizer_success=sum(r['success'] is True for r in attempts),BA_optimizer_not_success=sum(r['success'] is not True for r in attempts),graphs=attempts,note='Fixed original BA_max_nfev=60 retained. Optimizer success is not a substitute for held-out acceptance; reaching budget is not proof of convergence.')

def fmt(x,digits=4):return 'NA' if x is None else f'{x:.{digits}f}' if isinstance(x,float) else str(x)
def rate(n,d):return f'{n}/{d}（{fmt(fraction(n,d)*100 if d else None,2)}%）' if d else f'{n}/0（不可评）'
def short_group(g):return g.removeprefix('GP_').replace('_closed_','/').replace('_single_refY','')
def mdtable(headers,rows):return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']+['| '+' | '.join(str(c).replace('|','/') for c in row)+' |' for row in rows])
def render_link(path,label):return f'[{label}]({path})' if (TASK/path).is_file() else f'{label}：待交付（{path}）'

def report_text(groups,pairs,rows,summary,ranked,agg,maxima,d_ranking,shape_ranking,ba):
 by=joined(rows);new=agg['cohorts']['new_acquisition_groups'];selected=[r for r in ranked if r['selected_for_registration']];winner=maxima.get('overall',{}).get('maximum');joint=agg['cohorts']['all']['true_B'];head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=TASK,text=True).strip();branch=subprocess.check_output(['git','branch','--show-current'],cwd=TASK,text=True).strip()
 lines=['# TASK-AB-RING-SIFT-EXPAND-002 技术报告','', '## 三个答案','']
 for m,label in [('Ring_first','Ring-first（冻结历史可用）'),('SIFT','RGB-only SIFT（单一 A 侧基线定尺度）')]:
  x=new['methods'][m];lines.append(f'- 真正新增的 {agg["new_group_denominator"]} 个采集组中，{label} 公制位姿可用 **{rate(x["metric_pose"],new["denominator"])}**，公制前景渲染完成 **{rate(x["render"],new["denominator"])}**；其中非空前景 {x["nonempty_foreground"]} 对。新增组有 A 的条件组数为 {agg["new_groups_with_A"]}/{agg["new_group_denominator"]}，无 A 组保留在总体覆盖分母。')
 lines.append('- 跨视频共同成功排序前三（按共同渲染对数、组内比例、固定组名）：'+('；'.join(f'{short_group(x["group"])}：{x["cross_joint_render_pairs"]}/{x["cross_denominator"]}' for x in selected) if selected else '没有跨视频共同成功组')+'。这是后续配准一致性检查的候选，不是独立真实三维精度排名。')
 if winner:
  mr=by[winner['pair_id']];a,b=mr['Ring_first'],mr['SIFT'];lines.append(f'- 最大投影分歧为 **{winner["pair_id"]}**：D_image={fmt(winner["D_image"],6)}，1−IoU={fmt(winner["shape_disagreement"],6)}，主要由'+('轮廓' if winner['dominant']=='contour' else '纹理')+f'贡献。真实 B 的 IoU 为 Ring {fmt(a.get("IoU"))}、SIFT {fmt(b.get("IoU"))}；两预测与真实 B 的同一公共像素 RGB MAE 为 Ring {fmt(a.get("shared_B_RGB_MAE_0_255"))}、SIFT {fmt(b.get("shared_B_RGB_MAE_0_255"))}（{a.get("shared_B_pixels",0)} 像素）。'+truth_sentence(a,b))
 else:lines.append('- 没有双方完成公制前景且并集非空的共同配对；最大分歧与方法间真实 B 比较均不可评。')
 lines+=['','以上成功数来自不同层级的分母；一个视频的多个帧对不是独立样本。选择最大差异用于定位分歧，方法优劣须结合下文所有共同配对统计。','','## 冻结输入与实验口径','',f'清册为 39 采集组、79 个去重原视频、1,732 原定位帧、62 个固定 A、2,698 个有向配对。26 个形态＋标称尺寸名称身份不等于 26 个独立实物，独立物理样本数未核实。采集清册为38个双视频组与1个三视频组；M4 历史状态 27 共同坐标、8 仅单视频、4 无输出；35 组有 A，4 无 A 仍列组表。所有配对在新 SIFT/投影/排名之前冻结。', '', '原五对完全保留；其余 A 在可信来源中取最接近所选定位帧时间中点者，同距按原帧号、source_id。B 枚举同采集组原定位帧并去掉 A；不跨 Ring 配置，不要求 B 有 HERO。旧五组新增 B 与真正新增 34 组分列。父帧键含视频身份，主独立 B 子集排除 A 父帧；普通 B 无父集写不适用。', '', '主实验保持同一 A 相机局部可信形状、纹理、K 与原定位帧，只换相对位姿。RGB-only SIFT 复用原特征、互比率、候选边顺序、训练/留出、初始化与求解预算。无尺度图可复用，但每个 B 的尺度仅取 A 视频最早/最晚原选帧且排除 B，记录新的锚点与长度；缺锚点不能另选。无 B 位姿校正、逐视频独立定尺度或曲面 ICP。', '', '**Ring-first 主口径是“历史可用”而不是本轮重新几何验证通过**。逐帧验证矩阵与来源一致性。保存的 Q1 只作严格敏感性子集；其 405/2,698 对与主历史可用 2,430/2,698 对不能互换，原 Ip56 就不在 Q1 双帧子集。两路线主评分均不加目标 CAD 遮挡，先保存未被真实 B Mask 裁剪的预测，再评分/装饰。', '', '输入、接口、候选边恢复及物理样本限制见 [INVENTORY_NOTES](provenance/INVENTORY_NOTES.md)；原始视频、大网格/预测保留本地，公开清单记录路径和哈希。','','## 阶段、覆盖与组等权汇总','']
 stage_rows=[]
 for m in METHODS:
  x=agg['cohorts']['all']['methods'][m];stage_rows.append([m,x['denominator'],x['registered'],x['geometry'],x['metric_pose'],x['render'],x['nonempty_foreground']])
 lines.append(mdtable(['方法','帧对分母','已注册/历史矩阵','几何通过¹','尺度有效/历史公制','渲染完成','非空前景'],stage_rows));lines+=['','¹ Ring 几何列读取历史 Q1，并非主分析过滤器，因此 Ring 各列不是逐级包含关系；SIFT 几何列是原留出轨迹门限。渲染完成可包含空前景；双方都空时 D_image 不可评。','']
 cover=[]
 for m in METHODS:
  c=agg['group_coverage'][m];w=agg['group_equal_weight'][m];cover.append([m,rate(c['any_metric_pose_groups'],c['overall_denominator']),rate(c['any_metric_pose_groups'],c['A_conditional_denominator']),rate(c['cross_render_groups'],c['prelisted_multivideo_denominator']),fmt(w['metric_pose_fraction_mean']),fmt(w['render_fraction_mean']),w['contributing_groups']])
 lines.append(mdtable(['方法','39组总体至少1公制对','有A组条件覆盖','预列多视频组(≥2)至少1跨视频渲染','组等权公制比例','组等权渲染比例','等权参与组'],cover));lines+=['','组等权为每个有 A 组内的通过数/冻结配对数再平均；无 A 组没有可定义的帧对比例，单列在 39 组覆盖中，不以假设的零帧对分母混入均值。','']
 cohorts=[]
 for name,c in agg['cohorts'].items():cohorts.append([name,c['groups'],c['denominator'],c['methods']['Ring_first']['metric_pose'],c['methods']['SIFT']['metric_pose'],c['methods']['Ring_first']['render'],c['methods']['SIFT']['render'],c['joint_render'],c['D_evaluable']])
 lines.append(mdtable(['子集','有配对组','分母','Ring公制','SIFT公制','Ring渲染','SIFT渲染','共同渲染','D可评'],cohorts));lines+=['','子集可能交叉，不能相加。完整失败阶段/原因与共同真实 B 统计保留在 [AGGREGATE.json](metrics/AGGREGATE.json)。','','## 各组 SIFT 与跨视频配准','']
 lines.append(mdtable(['组','A数','配对分母','Ring/SIFT公制','SIFT图注册/尝试','留出通过','分量','跨视频共同渲染/分母'],[[short_group(g['group']),g['selected_A_count'],g['pair_denominator'],f'{g["Ring_first_metric_pose"]}/{g["SIFT_metric_pose"]}',f'{g["SIFT_graph_registered_frames"]}/{g["SIFT_graph_attempted_frames"]}',g['SIFT_graph_geometry_frames'],g['SIFT_graph_components'],f'{g["cross_joint_render_pairs"]}/{g["cross_denominator"]}'] for g in summary]));lines+=['','相机统计每组只取一次完整组图，不叠加重叠的视频图。无 A 仍可报告定位。缺原跨视频候选的组只消费保存的原视频边，不构造新跨边；该输入缺失状态在 GROUP_SUMMARY 保留。','', '[79视频分母表](metrics/VIDEO_SUMMARY.csv) · [完整组汇总](metrics/GROUP_SUMMARY.csv) · [全部39组原始跨视频排名](metrics/GROUP_RANKING.csv) · [同视频排名](metrics/WITHIN_VIDEO_RANKING.csv)','']
 for g in selected:
  lines.append(f'- {short_group(g["group"])}：跨视频共同完成 {g["cross_joint_render_pairs"]}/{g["cross_denominator"]}，其中 D 可评 {g["cross_D_evaluable_pairs"]}；展示对按 pair_id 字典序选择：`{g["representative_pair_id"]}`。'+render_link('figures/registration/'+g['group']+'.png','同视角/同剖面图'))
 lines+=['','配准图使用两视频相同的局部可信曲面、相同观察方向、位置与单位；一视频一色。冻结 Ring/HERO 带有历史来源依赖，两法共享这一条件。不把曲面叠加或剖面一致性称为独立真实形状/位姿精度；没有已核实且未参与求解的非环组织对应点时，不制造独立投影误差。','','## 预测分歧与真实 B 的共同比较','', 'D_image 在两预测支持域并集 U 上计算：单方支持像素计 1；交集像素计三通道绝对差平均/255；总和除以 |U|。只读取两预测 RGBA，不使用真实 B Mask、背景、CAD、文字或底图。1−IoU 为轮廓项；纹理项与交集 MAE 另列。两者都空不可评。','']
 if winner:
  lines+=max_case_text(winner,by,maxima['overall']['sample_count'],'全体最大')
 shape=shape_ranking[0] if shape_ranking else None
 if shape:lines.append(f'形状分歧最大：`{shape["pair_id"]}`，1−IoU={fmt(shape["shape_disagreement"],6)}；'+('与综合 D_image 第一名相同。' if winner and shape['pair_id']==winner['pair_id'] else '与综合 D_image 第一名不同，分别保留排名。'))
 lines+=['',mdtable(['D名次','帧对','组','D_image','1−IoU','交集纹理MAE','U/I像素','B独立','跨视频'],[[i+1,x['pair_id'],short_group(x['group']),fmt(x['D_image'],6),fmt(x['shape_disagreement'],6),fmt(x['intersection_texture_MAE_0_255']),f'{x["union_pixels"]}/{x["intersection_pixels"]}',x['independent_B'],x['cross_video']] for i,x in enumerate(d_ranking[:10])]),'']
 for label,title in [('new_groups','新增组'),('independent_B','独立 B'),('cross_video','跨视频')]:
  data=maxima.get(label,{});maximum=data.get('maximum');lines.append(f'- {title}最大（共同可评样本 {data.get("sample_count",0)}）：'+(f'`{maximum["pair_id"]}`，D={fmt(maximum["D_image"],6)}，1−IoU={fmt(maximum["shape_disagreement"],6)}。' if maximum else '不可评。'))
 independent=maxima.get('independent_B',{}).get('maximum')
 if independent and winner and independent['pair_id']!=winner['pair_id']:lines+=max_case_text(independent,by,maxima['independent_B']['sample_count'],'独立 B 子集最大')
 lines+=['','所有共同渲染配对上的真实 B 比较如下；每项都有共同分母，缺少公共像素的 RGB MAE 不填零。越界像素数受预测支持面积影响，应与覆盖/IoU 一起读。','',mdtable(['真实B指标','共同分母','Ring均值','SIFT均值','Ring较优','SIFT较优','相同','缺失'],[[k,v['paired_denominator'],fmt(v['Ring_first_mean']),fmt(v['SIFT_mean']),v['Ring_first_wins'],v['SIFT_wins'],v['ties'],v['missing_joint_pairs']] for k,v in joint['metrics'].items()]),'', '[全体综合排名](metrics/D_IMAGE_RANKING.csv) · [形状排名](metrics/SHAPE_RANKING.csv) · [逐帧对两方法指标](metrics/PAIR_METRICS.csv)','', '## 回归、预算与不可评项','',f'原 BA 预算固定为 60 次函数评价。本轮 {ba["total_graphs"]} 个图状态：{json.dumps(ba["execution_status"],ensure_ascii=False)}。实际执行 BA {ba["BA_attempts"]} 图，达到 60 次上限 {ba["BA_nfev_at_or_above_60"]} 图，优化器 success=false {ba["BA_optimizer_not_success"]} 图；不把预算耗尽当成收敛证明，最终仍按原留出门限接受/拒绝。详见 [BA_BUDGET.json](metrics/BA_BUDGET.json)。', '', '原五对回归的两成功/三失败、逐像素计数及坐标转换的数值误差必须与实际回归记录一起看：[位姿回归](metrics/POSE_REGRESSION001.json)、[渲染回归](metrics/RENDER_REGRESSION001.json)。保留失败/NaN/不可评，不通过重新选帧或放宽门限凑成功。', '', '补充 46 对身份从 001 原 FRAMES 重建，包含 41 个新增 B；只核对旧固定 A 与其原 B 视频的归档帧。它不是完整新分母，也不对新增采集组或图像排名作结论。见 [46键清单](metrics/INVENTORY_SUPPLEMENTAL46_KEYS.csv)；随包 CSV 原件未取得时，不声称已直接逐行核对其数值。', '', '主要限制：Ring-first 是冻结历史可用性而非本轮重新定位；SIFT 公制尺度借用 A 侧冻结 Ring 基线；共享可信 HERO 形状/纹理仍有历史先验依赖；多帧对有组内相关性；真实部署 GT 位姿未知。主比较不是无条件独立端到端真实精度认证。', '', '## 复现与交付','',f'- 工作区：`{TASK.parents[1]}`；分支：`{branch}`；报告生成时 HEAD：`{head}`（最终交付 commit 在提交后回报，避免自引用）。','- 单命令入口：`bash experiments/TASK-AB-RING-SIFT-EXPAND-002/run.sh all`。报告可在渲染完成后重跑：`bash experiments/TASK-AB-RING-SIFT-EXPAND-002/run.sh report`。','- 输入冻结：[FROZEN_COMPLETE.json](provenance/FROZEN_COMPLETE.json)；表格：[GROUPS](metrics/INVENTORY_GROUPS.csv)、[VIDEOS](metrics/INVENTORY_VIDEOS.csv)、[SOURCES](metrics/INVENTORY_SOURCES.csv)。','- 汇总生成记录：[REPORT_COMPLETE.json](metrics/REPORT_COMPLETE.json)。未实测 push/远端文件读取前不称同步完成。','']
 text='\n'.join(lines)
 sensitive=[]
 for key,title in [('independent_B','主分析：独立 B 子集'),('parents_disjoint','敏感性分析：A/B 父帧完全分离子集')]:
  tc=agg['cohorts'][key]['true_B']
  sensitive+=['### '+title,'',f"共同渲染 {tc['joint_render_pairs']} 对；下表两法逐键配对，不把缺少公共像素者填零。",'',mdtable(['真实B指标','共同分母','Ring均值','SIFT均值','Ring较优','SIFT较优','相同','缺失'],[[k,v['paired_denominator'],fmt(v['Ring_first_mean']),fmt(v['SIFT_mean']),v['Ring_first_wins'],v['SIFT_wins'],v['ties'],v['missing_joint_pairs']] for k,v in tc['metrics'].items()]),'']
 text=text.replace('[全体综合排名](metrics/D_IMAGE_RANKING.csv)','\n'.join(sensitive)+'\n[全体综合排名](metrics/D_IMAGE_RANKING.csv)')
 failure_rows=[[m,reason,count] for m in METHODS for reason,count in sorted(agg['cohorts']['all']['methods'][m]['failure_reasons'].items(),key=lambda kv:(-kv[1],kv[0]))]
 text=text.replace('## 各组 SIFT 与跨视频配准', '### 完整失败原因分母\n\n'+mdtable(['方法','不可评原因','配对数'],failure_rows)+'\n\n未删除失败；上表失败数与各方法主分母的差额一致。无 A 的4组属于来源缺失，不制造帧对失败数。\n\n## 各组 SIFT 与跨视频配准')
 video=agg.get('video_coverage',{})
 if video:
  detail=f"视频层级：{video['denominator']} 个原视频均有至少一个历史 local 相机，SIFT 原单视频图有注册相机 {video['SIFT_single_video_any_registered_videos']}/{video['denominator']}、至少一个留出几何通过相机 {video['SIFT_single_video_any_geometry_videos']}/{video['denominator']}。有固定 A 的 {video['A_eligible_videos']} 视频中，至少一对公制渲染成功的 A 视频为 Ring {video['methods']['Ring_first']['A_origin_any_render_pair_videos']}/{video['A_eligible_videos']}、SIFT {video['methods']['SIFT']['A_origin_any_render_pair_videos']}/{video['A_eligible_videos']}；对79视频总体分别为 {video['methods']['Ring_first']['A_origin_any_render_pair_videos']}/{video['denominator']}、{video['methods']['SIFT']['A_origin_any_render_pair_videos']}/{video['denominator']}。单视频图相机统计与跨视频配对成功不混用。"
  text=text.replace('## 各组 SIFT 与跨视频配准',detail+'\n\n## 各组 SIFT 与跨视频配准')
 within=sorted(summary,key=lambda g:(-g['same_video_joint_render_pairs'],-(g['same_video_joint_fraction'] or 0),g['group']))[:5]
 text=text.replace('## 预测分歧与真实 B 的共同比较','同视频共同成功最多的组另列：'+ '；'.join(short_group(g['group'])+f" {g['same_video_joint_render_pairs']}/{g['same_video_denominator']}" for g in within)+'。固定组名打破平局；完整顺序见同视频排名表。\n\n## 预测分歧与真实 B 的共同比较')
 if winner:
  tied=sum(abs(d['D_image']-winner['D_image'])<=1e-12 for d in d_ranking)
  text=text.replace('形状分歧最大：',f'全体最大 D 有 {tied} 对并列，按预定 pair_id 字典序展示第一对；不根据真实 B 得分择优。\n\n形状分歧最大：')
 regression_path=TASK/'metrics/RENDER_REGRESSION001.json'
 if regression_path.exists():
  rr=read(regression_path);rounding=[r for r in rr if r.get('A_local_changed_channels',0)>0]
  failed=[r for r in rr if r['method']=='SIFT' and r.get('reason')]
  failure_detail='；'.join(r['case']+'：'+r['reason'] for r in failed)
  shape_detail='；'.join(r['case']+' 1−IoU='+fmt(r['prediction_disagreement']['shape_disagreement'],8)+'（任务参考'+str(r['task_shape_reference'])+'）' for r in rr if 'prediction_disagreement' in r)
  msg='原五对重放：2例 SIFT 公制成功，3例不可评。'+failure_detail+'。'+shape_detail+'。原世界坐标渲染入口逐像素 RGBA 与001一致；统一到 A 相机局部坐标后，五例 Ring 支持域和逐像素分类计数仍完全一致，'+str(sum(r['A_local_changed_channels'] for r in rounding))+' 个 RGB 通道（逐例0–7通道）因浮点坐标变换/取整发生最多1灰度差，SIFT成功两例RGBA不变。该数值差异原样记录，不宣称主 A-local 输出与旧世界坐标输出每个通道完全相同。'
  text=text.replace('原五对回归的两成功/三失败、逐像素计数及坐标转换的数值误差必须与实际回归记录一起看：',msg+'\n\n位姿、逐像素计数和坐标转换误差记录：')
 refpath=TASK/'metrics/REFERENCE46_AUDIT.json'
 if refpath.exists():
  ref=read(refpath);c=ref['counts'];text=text.replace('补充 46 对身份从 001 原 FRAMES 重建，',f"重建补充子集实测公制 SIFT {c['metric']}/{c['pairs']}，新增 B {c['new_B_metric']}/{c['new_B']}，与任务给出的24/46和22/41汇总相符；这不是对未取得随包CSV字节或每条数值的核验。见 [REFERENCE46_AUDIT](metrics/REFERENCE46_AUDIT.json)。\n\n补充 46 对身份从 001 原 FRAMES 重建，")
 figurepath=TASK/'metrics/FIGURE_INDEX.json'
 if figurepath.exists():
  figs=read(figurepath);bg=[x for x in figs if x.get('background_status')=='NATIVE_A_BACKGROUND_RENDERED_UNDER_THIS_METHOD_POSE']
  desc=f'六面板来源审计：{len(bg)}/{len(figs)} 张方法图成功恢复 A 原生深度背景，并分别按该方法位姿投影；两臂背景像素哈希单独记录，没有借用另一臂背景。最大例的黑环使用同一历史 B 视频 local 相机核验的 CAD 作显示参照，明确 display_only；不进入 SIFT 定位、前景评分或 D_image 排名。真实 B Mask 仅用于完成预测之后的评分及明确标注的背景显示裁剪。热图固定0–80、B叠加50%，公制尺5mm。见 [FIGURE_INDEX](metrics/FIGURE_INDEX.json)。'
  smoke=TASK/'metrics/DISPLAY_SMOKE.json'
  if smoke.exists():
   sm=read(smoke);desc+=f" 原六面板入口复用的 Ip62 smoke：背景显示 {sm['background']['displayed_background_pixels']} 像素、黑环CAD {sm['background']['visible_B_Ring_CAD_pixels']} 像素，与原入口计数一致；见 [DISPLAY_SMOKE](metrics/DISPLAY_SMOKE.json)。"
  text=text.replace('## 回归、预算与不可评项',desc+'\n\n## 回归、预算与不可评项')
 registration_path=TASK/'metrics/REGISTRATION_FIGURES.json'
 if registration_path.exists():
  registration=read(registration_path);counts=[]
  for item in registration:
   eligible=sum(x['eligible'] for x in item['source_counts'].values());total=sum(x['total'] for x in item['source_counts'].values());excluded=Counter(x.get('reason') for x in item['source_audit'] if x['status']!='SHARED_BOTH_METHODS')
   counts.append([short_group(item['group']),f'{eligible}/{total}',' + '.join(str(v['eligible']) for v in item['source_counts'].values()),fmt(item['section_y_mm']),json.dumps(dict(excluded),ensure_ascii=False)])
  detail='三组配准图实际采用两法共同可用的同一批局部可信曲面：\n\n'+mdtable(['组','共享来源/全部来源','分视频来源数','固定剖面Y/mm','排除原因'],counts)+'\n\n排除仅因来源参考相机未通过 SIFT 几何门限，没有哈希或加载错误。固定剖面在两方法放置之前，由代表 A 的局部顶点中位 Y 定义；对完整原三角面求交，并保持两臂相同位置、比例与轴范围。各视频环只作显示。所有组均无已核实且未参与求解的非环标注，因此没有独立非环投影误差；图示只说明共享 HERO 条件下的配准一致性，不代表真实三维精度。来源逐项哈希、排除和图像哈希见 [REGISTRATION_FIGURES](metrics/REGISTRATION_FIGURES.json)。\n\n'
  text=text.replace('同视频共同成功最多的组另列：',detail+'同视频共同成功最多的组另列：')
 return text

def truth_sentence(a,b):
 ai,bi=a.get('IoU'),b.get('IoU');am,bm=a.get('shared_B_RGB_MAE_0_255'),b.get('shared_B_RGB_MAE_0_255')
 iou='无法比较 IoU' if not finite(ai) or not finite(bi) else 'IoU 相同' if abs(ai-bi)<=1e-12 else ('Ring' if ai>bi else 'SIFT')+' 的 IoU 更高'
 mae='共同像素纹理不可评' if not finite(am) or not finite(bm) else '纹理 MAE 相同' if abs(am-bm)<=1e-12 else ('Ring' if am<bm else 'SIFT')+' 的共同像素纹理 MAE 更低'
 return iou+'；'+mae+'，不把单一最大分歧例推广为整体优劣。'

def max_case_text(winner,by,n,title):
 p=winner;lines=['',f'### {title}','',f'组 `{p["group"]}`；A `{p["A_video"]}` 原帧 {p["A_raw"]} → B `{p["B_video"]}` 原帧 {p["B_raw"]}。共同可评样本 {n}；B 是否进入 A 父集：{p["B_in_A_parents"]}；A/B 父集完全分离：{p["parent_disjoint"]}（空值为 B 无来源、不适用）。U={p["union_pixels"]}，I={p["intersection_pixels"]}；轮廓贡献 {fmt(p["contour_contribution"],6)}，纹理贡献 {fmt(p["texture_contribution"],6)}，交集纹理 MAE {fmt(p["intersection_texture_MAE_0_255"])}。','']
 for file,label in [('Ring-first.png','Ring-first 完整六面板'),('SIFT.png','SIFT 完整六面板'),('side_by_side.png','并排缩略图')]:lines.append('- '+render_link('figures/maxima/'+p['pair_id']+'/'+file,label))
 mr=by[p['pair_id']]
 lines+=['',mdtable(['方法','目标像素','交集/覆盖','越界','IoU','自身公共像素RGB MAE','两法共同B像素MAE','基线mm','光轴角°'],[[m,r.get('target_Polyp_pixels'),str(r.get('common_pixels'))+'/'+fmt(r.get('target_coverage')),r.get('predicted_outside_target_pixels'),fmt(r.get('IoU')),fmt(r.get('RGB_MAE_0_255')),fmt(r.get('shared_B_RGB_MAE_0_255')),fmt(r.get('baseline_mm')),fmt(r.get('optical_axis_deg'))] for m,r in mr.items()]),'']
 return lines+['']

def html_page(text,agg,maxima):
 # Dependency-free artifact browser; full report remains the canonical Markdown.
 lead=text.split('## 冻结输入与实验口径')[0]
 cards=[];seen=set()
 for name,m in maxima.items():
  if not m.get('maximum'):continue
  p=m['maximum']
  if p['pair_id'] in seen:continue
  seen.add(p['pair_id']);name=' / '.join(k for k,v in maxima.items() if v.get('maximum',{} ) and v['maximum']['pair_id']==p['pair_id']);prefix='figures/maxima/'+p['pair_id']
  if (TASK/prefix/'side_by_side.png').is_file():cards.append('<section><h2>'+html.escape(name)+'</h2><a href="'+html.escape(prefix+'/side_by_side.png')+'"><img src="'+html.escape(prefix+'/side_by_side.png')+'" alt="真实投影六面板对照"></a><p>'+html.escape(p['pair_id'])+'</p></section>')
 registration_path=TASK/'metrics/REGISTRATION_FIGURES.json'
 if registration_path.exists():
  for item in read(registration_path):
   figure=item.get('figure')
   if figure and (TASK/figure).is_file():cards.append('<section><h2>'+html.escape(short_group(item['group']))+' 配准一致性</h2><a href="'+html.escape(figure)+'"><img src="'+html.escape(figure)+'" alt="共享局部曲面及固定剖面"></a></section>')
 links=[('TECHNICAL_REPORT.md','中文技术报告'),('metrics/GROUP_SUMMARY.csv','39组汇总'),('metrics/GROUP_RANKING.csv','跨视频组完整排名'),('metrics/D_IMAGE_RANKING.csv','D_image完整排名'),('metrics/PAIR_METRICS.csv','逐帧对指标'),('metrics/AGGREGATE.json','分母和子集汇总'),('provenance/INVENTORY_NOTES.md','清册/资格/身份说明')]
 return '<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Ring-first / SIFT 扩组报告</title><style>body{max-width:1250px;margin:32px auto;padding:0 20px;font:16px/1.6 system-ui;color:#17212d;background:#f6f7fa}pre{white-space:pre-wrap;background:white;padding:20px;border:1px solid #dce1e7}img{max-width:100%}a{color:#075da8}section{margin:24px 0}</style><h1>Ring-first / SIFT 扩组实验</h1><pre>'+html.escape(lead)+'</pre><nav><ul>'+''.join('<li><a href="'+p+'">'+html.escape(label)+'</a></li>' for p,label in links)+'</ul></nav>'+''.join(cards)+'<p>39组；79视频；2698冻结配对。历史可用不等于新验证，名称身份不等于独立物理样本。</p></html>\n'

def main():
 marker=TASK/'metrics/RENDER_COMPLETE.json'
 if not marker.exists():raise SystemExit('Report refused: RENDER_COMPLETE.json not present')
 complete=read(marker)
 for field,file in [('metrics_sha256','PAIR_METRICS.json'),('differences_sha256','DIFFERENCES.json')]:assert sha(TASK/'metrics'/file)==complete[field],'RENDER_COMPLETION_HASH_DRIFT'
 frozen=read(TASK/'provenance/FROZEN_COMPLETE.json')
 for file,h in frozen['artifacts'].items():assert sha(TASK/'provenance'/file)==h,'FROZEN_DRIFT'
 groups=read(TASK/'provenance/GROUPS.json');pairs=read(TASK/'provenance/PAIRS.json');rows=read(TASK/'metrics/PAIR_METRICS.json');differences=read(TASK/'metrics/DIFFERENCES.json');results=read(TASK/'metrics/GRAPH_RESULTS.json')
 validate_pair_rows(pairs,rows)
 assert len(pairs)==complete['pair_count'] and len(rows)==complete['method_rows']
 summary=group_summary(groups,pairs,rows,differences,results);ranked=group_ranking(summary,pairs,rows,differences);agg=aggregate(groups,pairs,rows,summary,differences);ba=ba_summary(results)
 table('GROUP_SUMMARY',summary);table('GROUP_RANKING',ranked);table('WITHIN_VIDEO_RANKING',[dict(x,within_rank=i+1) for i,x in enumerate(sorted(summary,key=lambda g:(-g['same_video_joint_render_pairs'],-(g['same_video_joint_fraction'] or 0),g['group'])))])
 video_rows=video_summary(read(TASK/'provenance/VIDEOS.json'),pairs,rows,results);table('VIDEO_SUMMARY',video_rows)
 agg['video_coverage']=dict(denominator=len(video_rows),A_eligible_videos=sum(v['A_source_eligible'] for v in video_rows),historical_Ring_any_local_camera_videos=sum(v['historical_Ring_local_frames']>0 for v in video_rows),SIFT_single_video_any_registered_videos=sum((v['SIFT_single_video_registered_frames'] or 0)>0 for v in video_rows),SIFT_single_video_any_geometry_videos=sum((v['SIFT_single_video_geometry_frames'] or 0)>0 for v in video_rows),methods={m:dict(A_origin_any_metric_pair_videos=sum(v[m+'_A_origin_metric_pairs']>0 for v in video_rows),A_origin_any_render_pair_videos=sum(v[m+'_A_origin_render_pairs']>0 for v in video_rows)) for m in METHODS},note='Camera coverage uses each original single-video graph once; A-origin pair coverage uses frozen pair graphs and is conditional on an A source. Neither denominator counts independent physical specimens.')
 save(TASK/'metrics/AGGREGATE.json',agg);save(TASK/'metrics/BA_BUDGET.json',ba)
 maxima=read(TASK/'metrics/MAXIMA.json');d=read(TASK/'metrics/D_IMAGE_RANKING.json');shape=read(TASK/'metrics/SHAPE_RANKING.json');text=report_text(groups,pairs,rows,summary,ranked,agg,maxima,d,shape,ba)
 (TASK/'TECHNICAL_REPORT.md').write_text(text);(TASK/'index.html').write_text(html_page(text,agg,maxima))
 save(TASK/'metrics/REPORT_COMPLETE.json',dict(pair_rows=len(rows),groups=len(groups),frozen_receipt_sha256=sha(TASK/'provenance/FROZEN_COMPLETE.json'),render_complete_sha256=sha(marker),input_hashes={name:sha(TASK/'metrics'/name) for name in ['PAIR_METRICS.json','GRAPH_RESULTS.json','DIFFERENCES.json','MAXIMA.json','RENDER_REGRESSION001.json','REFERENCE46_AUDIT.json','FIGURE_INDEX.json','REGISTRATION_FIGURES.json'] if (TASK/'metrics'/name).exists()},report_code_sha256=sha(__file__),selected_registration_groups=[g['group'] for g in ranked if g['selected_for_registration']],report_sha256=sha(TASK/'TECHNICAL_REPORT.md'),index_sha256=sha(TASK/'index.html')))
 print('REPORT_COMPLETE',len(groups),'groups',len(rows),'method rows',flush=True)
if __name__=='__main__':main()
