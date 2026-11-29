"""One final verification, concise report and compact source-preserving delivery."""
from context003 import *
from consume003 import load_configuration,corrected_source
from collections import Counter
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
import csv,tarfile,shutil

def main():
 freeze=read(T/'evidence/FREEZE.json');assert freeze['scientific_key']==scientific_key();asset(freeze['pilot']['path'],freeze['pilot']['sha256'])
 rows=[];source_rows=[];index=[];deps={it['path']:it['sha256']for it in LOCK};states=Counter();stages=['original002','base_first','source_corrected','final'];consumed=None
 import common
 for it in common.LEGACY_LOCK:deps[it['path']]=it['sha256']
 for p in (common.OLD/'runtime/pinned').rglob('*.py'):deps[str(p)]=sha(p)
 qp=BASE_T/'evidence/REGISTRATION_QUALIFICATION.json';deps[str(qp)]=sha(qp)
 for item in configuration_rows():
  out=T/'runs/results'/item['group']/item['configuration'];data=load_configuration(out/'RESULT.json');r=data['record'];old=read(item['path']);a=read(out/'ALIGNMENT.json');base=data['base'];body=data['body'];ev=read(out/'EVALUATION.json');review=read(out/'REVIEW.json');frames,sources=old_views(r)
  assert ev['code_sha256']==sha(T/'code/review003.py') and review['code_sha256']==sha(T/'code/review003.py')
  for it in ev['files']+review['files']:asset(it['path'],it['sha256'])
  assert len(sources)==len(r['bias']) and r['videos']==old['videos'];np.testing.assert_array_equal(r['video_transforms'],old['video_transforms'])
  for path,h in zip(r['source_indices'],r['source_index_sha256']):
   deps[path]=h;vi=read(path)
   for it in [vi['camera'],vi['cad']]:deps[it['path']]=it['sha256']
   for f in vi['frames']:
    for k in ['RGB','Mask','DXY','curves','observations_2D']:deps[f[k]['path']]=f[k]['sha256']
    dp=Path(f['DXY']['path']).parent/'COMPLETE.json';deps[str(dp)]=sha(dp)
    for it in read(dp)['files']:deps[it['path']]=it['sha256']
   for s in vi['sources']:
    for it in [s['observations'],*s['source_files']]:deps[it['path']]=it['sha256']
  for it in read(out/'COMPLETE.json')['files']:deps[it['path']]=it['sha256']
  deps[item['path']]=item['sha256'];deps[r['upstream_complete']['path']]=r['upstream_complete']['sha256']
  for it in read(r['upstream_complete']['path'])['files']:deps[it['path']]=it['sha256']
  b0=np.array([x['previous_b_mm']for x in r['bias']]);b=np.array([x['b_mm']for x in r['bias']]);d=b-b0;assert (abs(d)<=CONFIG['delta_bound_mm']+1e-8).all() and(abs(b)<=CONFIG['total_bound_mm']+1e-8).all()
  for s,x in zip(sources,a['sources']):
   assert s['meta']['case']in r['videos'] and s['meta']['source_id']==x['source_id']
   if x['support_N']<CONFIG['min_source_points']:assert abs(x['delta_mm'])<1e-8
   if x['scope']!='FOREGROUND_AND_SUPPORTED_BACKGROUND_INCREMENT':assert x['background_delta_mm']==0
   source_rows.append(dict(group=r['group'],configuration=r['configuration'],**x))
  fixed=sum(len(s['D'])for s in sources)
  for st in stages:
   ss=ev['stages'][st]['summary'];assert ss['fixed_N']==fixed and ss['fixed_N']==ss['valid_N']+ss['invalid_N']
  for st in r['stages']:assert st['objective_after']<=st['objective_before']+1e-8
  cap=int(body['inferred_base_faces'].sum());assert len(body['F_solid'])==len(body['inferred_base_faces'])
  if base['apply']:
   plane=np.array(base['plane']);assert np.min(body['V'][np.unique(body['F_solid'])]@plane[:3]+plane[3])>=-1e-6
   np.testing.assert_allclose(plane,normalize(np.array(base['original_plane'])),atol=1e-12)
  arrays=dict(np.load(out/'CORRECTED_OBSERVATIONS.npz'));ss0=0
  for i,s in enumerate(sources):
   take=arrays['source_index']==i;np.testing.assert_allclose(arrays['raw_X'][take],s['raw_X'],atol=1e-10);np.testing.assert_allclose(arrays['corrected_X'][take],corrected_points(s['rays'],s['D'],b[i]),atol=1e-10)
  if consumed is None and sources:
   cc=corrected_source(out/'RESULT.json',sources[0]['meta']['source_id']);used=np.unique(cc['F']);C=cc['C'];A=(cc['original_V'][used]-C[:3,3])@C[:3,:3];B=(cc['V'][used]-C[:3,3])@C[:3,:3];rayerr=float(np.max(abs(A[:,:2]/A[:,2,None]-B[:,:2]/B[:,2,None])));zerr=float(np.max(abs(A[:,2]-B[:,2]-cc['bias']['b_mm'])));assert rayerr<1e-10 and zerr<1e-10;consumed=dict(source_id=sources[0]['meta']['source_id'],ray_error=rayerr,Z_error=zerr,original_face_ID_preserved=True)
  before=ev['stages']['original002']['summary'];after=ev['stages']['final']['summary'];states[base['working_status']]+=1
  row=dict(group=r['group'],configuration=r['configuration'],coordinate_frame=r['coordinate_frame'],sources=len(sources),working_status=base['working_status'],original_002_cut=bool(old['base_applied']),actual_cap_faces=cap,fixed_N=fixed,old_invalid_N=before['invalid_N'],final_invalid_N=after['invalid_N'],old_FIT_IoU=before['FIT_mean_IoU'],final_FIT_IoU=after['FIT_mean_IoU'],old_HELD_IoU=before['HOLDOUT_mean_IoU'],final_HELD_IoU=after['HOLDOUT_mean_IoU'],old_CAD_penetration_mm=before['CAD_penetration_max_mm'],final_CAD_penetration_mm=after['CAD_penetration_max_mm'],fixed_overlap_N=a['correspondence_fixed_N'],attempted_overlap_sample_N=a['attempted_sample_N'],overlap_median_before_mm=a['overlap_before']['median_abs_mm'],overlap_median_after_mm=a['overlap_after']['median_abs_mm'],surface_recast_before_mm=a['surface_recast_before']['complete_mean_mm'],surface_recast_after_mm=a['surface_recast_after']['complete_mean_mm'],surface_missing_before_N=a['surface_recast_before']['missing_N'],surface_missing_after_N=a['surface_recast_after']['missing_N'],changed_source_N=int((abs(d)>1e-8).sum()),shared_background_N=sum(abs(x['background_delta_mm'])>1e-8 for x in r['bias']),bias_bound_N=int((abs(b)>.39).sum()),delta_bound_N=int((abs(d)>.145).sum()),crossview_alpha=a['crossview_alpha'],GT='NOT_EVALUABLE');rows.append(row)
  flags=[]
  if after['invalid_N']>before['invalid_N']:flags.append('UNEXPLAINED_OBSERVATIONS_INCREASED')
  if after['FIT_mean_IoU']<before['FIT_mean_IoU']-.02:flags.append('FIT_OUTLINE_WORSE_THAN_002')
  if after['CAD_penetration_max_mm']>.05:flags.append('CAD_PENETRATION_REMAINS')
  if (abs(b)>.39).any():flags.append('BIAS_NEAR_BOUND')
  index.append(dict(group=r['group'],configuration=r['configuration'],input_kind=r['input_kind'],hero_source_count=r['source_N'],videos=r['videos'],coordinate_frame=r['coordinate_frame'],video_transforms=r['video_transforms'],result=asset(out/'RESULT.json'),body=asset(out/'BODY.npz'),mother=asset(out/'FINAL_UNCUT.npz'),work_body=asset(out/'WORK_BODY.npz'),base=asset(out/'BASE.json'),alignment=asset(out/'ALIGNMENT.json'),upstream_002=r['upstream_result'],original_002_body=asset(Path(item['path']).parent/'BODY.npz'),review_flags=flags,status='WORKING_INITIALIZATION_NOT_GT_VALIDATED',scientific_success_not_implied=True))
 assert len(rows)==93 and len({r['group']for r in rows})==39
 for p,h in deps.items():asset(p,h)
 def csvout(name,rr):
  keys=list(dict.fromkeys(k for r in rr for k in r))
  with (T/'evidence'/name).open('w',newline='')as f:
   w=csv.DictWriter(f,fieldnames=keys,lineterminator='\n');w.writeheader();w.writerows([{k:json.dumps(clean(v),ensure_ascii=False)if isinstance(v,(dict,list))else v for k,v in r.items()}for r in rr])
 csvout('CONFIGURATIONS.csv',rows);csvout('SOURCE_CORRECTIONS.csv',source_rows);csvout('PRESERVE_DEPENDENCIES.csv',[dict(path=p,sha256=h,policy='RETAIN_READONLY')for p,h in sorted(deps.items())])
 paired=[r for r in rows if r['surface_recast_before_mm']is not None]
 summary=dict(groups=39,videos=79,singles=79,joints=14,configurations=93,working_states=states,actual_cuts=sum(r['actual_cap_faces']>0 for r in rows),old_cuts=sum(r['original_002_cut']for r in rows),only_2D=sum(r['sources']==0 for r in rows),relative_evaluable=len(paired),surface_recast_improved=sum(r['surface_recast_after_mm']<r['surface_recast_before_mm']-1e-6 for r in paired),surface_recast_worsened=sum(r['surface_recast_after_mm']>r['surface_recast_before_mm']+1e-6 for r in paired),median_recast_before_mm=float(np.median([r['surface_recast_before_mm']for r in paired])),median_recast_after_mm=float(np.median([r['surface_recast_after_mm']for r in paired])),corrected_sources=sum(r['changed_source_N']for r in rows),shared_background_sources=sum(r['shared_background_N']for r in rows),near_total_bound=sum(r['bias_bound_N']for r in rows),near_increment_bound=sum(r['delta_bound_N']for r in rows),fixed_observations=sum(r['fixed_N']for r in rows),old_unexplained=sum(r['old_invalid_N']for r in rows),final_unexplained=sum(r['final_invalid_N']for r in rows),held_outline_improved=sum(r['final_HELD_IoU']>r['old_HELD_IoU']+1e-6 for r in rows),held_outline_worsened=sum(r['final_HELD_IoU']<r['old_HELD_IoU']-1e-6 for r in rows),CAD_remaining=sum(r['final_CAD_penetration_mm']>.05 for r in rows),no_review_flags=sum(not x['review_flags']for x in index))
 save(T/'evidence/SUMMARY.json',summary);save(T/'ALIGNED_INITIALIZATION_INDEX.json',dict(schema='R1_BASE_FIRST_003',units='mm',consumer='code/consume003.py',configuration_count=93,qualification=asset(BASE_T/'evidence/REGISTRATION_QUALIFICATION.json'),scientific_key=scientific_key(),configs=index,full_DXY_process=str(BASE_T/'runs/review/index.html'),contract='Fixed qualified video transforms; original trusted face IDs; source axial totals plus optional background increments; inferred cap never observed depth'))
 # Check local links, including links to the untouched 002 complete DXY pages.
 class Links(HTMLParser):
  def __init__(self):super().__init__();self.links=[]
  def handle_starttag(self,tag,attrs):self.links += [v for k,v in attrs if k in ['href','src']and v]
 broken=[];linkN=0
 for p in (T/'gallery').glob('*.html'):
  h=Links();h.feed(p.read_text())
  for x in h.links:
   u=urlsplit(x)
   if u.scheme or not u.path:continue
   linkN+=1
   if not(p.parent/unquote(u.path)).exists():broken.append([str(p),x])
 assert not broken
 save(T/'evidence/VERIFICATION.json',dict(configurations=93,files_rehashed=len(deps),source_samples=sum(r['fixed_N']for r in rows),stage_fixed_denominators=True,old_002_qualification_unchanged=True,consumer_test=consumed,html_links=linkN,broken_links=broken,scientific_key=scientific_key()))
 figs=T/'figures';figs.mkdir(exist_ok=True)
 for label,g,c in [('THIN','GP_IIa_4.5mm_closed_R10_single_refY','004'),('JOINT','GP_IIa_14.0mm_closed_R5_single_refY','JOINT'),('CONFLICT','GP_IIa_5.2mm_closed_R10_single_refY','001')]:
  for name in ['RGB_PROJECTIONS.png','GEOMETRY_SECTIONS.png']:shutil.copyfile(T/'runs/results'/g/c/name,figs/(label+'_'+name))
 s=summary
 report=f'''# 003 截断优先与多 HERO 相对对齐

完成39组、79本地单视频与14合格联合，共93配置。基础提交 `{BASE_COMMIT}`；执行冻结见 `evidence/FREEZE.json`。002、R1、M4、DXY及原Raw/Clean只读。未重跑上游或开启高自由度变形。

## 本轮直接结论

相对HERO对齐多数小幅有效；截断优先没有带来整体覆盖改善，不能把62个工作裁体直接升级为已验证初体。需要先解决薄体基底位置与覆盖矛盾，再决定下一轮形变输入。

- 实际带推断底盖的截断由002的{s['old_cuts']}个变为{s['actual_cuts']}个；状态分布 `{dict(states)}`。其余保留无支持平面或平面不与母体相交的明确状态。工作基底不等于真实基底。
- {s['relative_evaluable']}配置有固定真实曲面重叠证据，实际三角面重投射完整均值改善{s['surface_recast_improved']}个、恶化{s['surface_recast_worsened']}个，其余不变。按配置汇总的中位均值为{s['median_recast_before_mm']:.4f}→{s['median_recast_after_mm']:.4f}mm；不是39个独立物理组的总体精度统计。
- 新校正涉及{s['corrected_sources']}个来源配置，其中{s['shared_background_sources']}个有前景/背景增量共享证据；{s['only_2D']}个纯二维配置没有HERO校正。累计偏置触界提示{s['near_total_bound']}个，增量触界提示{s['near_increment_bound']}个，未将这些解释为精确标定。
- 共同非椭球残差没有作为修正目标消除。每配置保存固定重叠对的共同/差分残差与全部校正点；只允许每来源一个轴向标量，未将HERO吸到椭球，未做逐点或逐面形变。但这不证明共同残差就是真实形状。

## 复用与统一方法

直接调用002正式消费者及完整DXY+HERO+CAD目标，复用009基底证据、010精确三角裁切。起点是明确冻结的002最终九参数母体，不从其他历史中间态拼装。原002母体/原交付体链接保留，工作体和最终完整母体分别保存。M4不重新求解；79单视频LOCAL和14合格组件的变换逐项保持。

保留侧采用原方向证据，或至少80%原观察相机在定向背景平面的正侧；薄体突出高度不再被当作方向本身。IIa4.5/R10即旧突出高度门槛失败、相机侧明确的例子。本轮公共平面固定，修正次数0，不让主体与平面追逐。方向不明、裁空或无有效平面的情况回退完整体；真实切侧观测从不删除。

相对对齐从002已有偏置之后的HERO开始，增量与最终总偏置分开保存；图中Raw仍是原始零校正观测。真实可信三角面提供对称重投射对应，冻结对应与法向后求来源轴向增量。距离≤0.8mm、法向一致≥0.7、观察方向差≥2°、每对至少8点、每来源至少12点；候选来源按相机邻域统一选取，来源/视频/方向及Target/Support相关性沿用002权重。所有尝试和未使用对应保留计数，不只输出成功匹配。新增偏置≤0.15mm，累计≤0.4mm，弱增量先验和共同偏移约束保留尺度规范。

背景单独使用实际相邻区域和局部法向，避免把不同位置坡度当偏差。只有背景与前景增量相符、固定背景残差不恶化、公共基底背景MAE不增加超过0.03mm时，才共享新增偏置；其余背景保持原始值。既有002前景偏置不自动扩散到背景。局部背景平面可重估作证据，公共基底不改。

来源校正接受检查使用其他真实相机的固定FIT观测域：Mask外溢比例最多增加0.02、外溢距离均值最多增加0.5px；距官方P/Q≤6px的固定域分别检查P外侧和Q法向区间外侧，均值最多增加0.5px。内部曲面点不强制落在轮廓上，缺P/Q域明确NOT_EVALUABLE。HELD只评价，不选择校正。保存同一域的真实三角面前后重投射，新增无交点仍计入分母并赋固定0.8mm失配代价，另外保留缺失数。

最后固定偏置和平面，只允许中心±0.2mm、旋转向量±0.08rad、log轴长±0.06、max_nfev=20的短程theta细化（有限差分另有调用），以同一完整FIT目标接受。优化下降不等于真实形状通过。原型阶段出现DXY消费者字段及任务写入边界适配失败，根因及修复测试保留于 `evidence/RECOVERED_INTERFACE_FAILURE.log`；未改上游库。

## 负例与使用限制

固定来源采样分母{s['fixed_observations']}（单/联合有重复），原未解释{s['old_unexplained']}，最终未解释{s['final_unexplained']}。二维留出轮廓改善{s['held_outline_improved']}、恶化{s['held_outline_worsened']}；{s['CAD_remaining']}配置仍有>0.05mm的顶点CAD穿入。薄体截断可能使交点/轮廓覆盖显著变差，即使相对HERO错层减少，也不能称主体改善；IIa4.5/R10等失败保留。全部四阶段固定分母数值见 [配置表](evidence/CONFIGURATIONS.csv) 和 [四阶段表](evidence/EVALUATION_SUMMARY.csv)。条件MAE必须与无交点/底盖/切侧数量一起看。

真实GT不可评价，DXY内部可靠性不等于形状GT；HERO共享Target/Support及单/联合重复观测不是独立样本。HELD仅从本轮显式二维项和接受检查留出，上游相机/HERO仍可能使用同帧。线性点到面改善须同时查看真实三角recast和跨视角指标。公共基底可能系统偏移；本轮保持其工作假设，不靠额外自由度吸收问题。

## 交付与下一步

本地图集 `gallery/index.html`（完整图集保留本地）沿用002两类最终图：最多六张真实RGB视角（仅紫二维/绿三维）、已有两空间视图和两真实截面；没有增加中间状态面板，002完整二维过程仅链接复用。精选：[薄体截面](figures/THIN_GEOMETRY_SECTIONS.png)、[合格联合投影](figures/JOINT_RGB_PROJECTIONS.png)、[冲突例截面](figures/CONFLICT_GEOMETRY_SECTIONS.png)。

`ALIGNED_INITIALIZATION_INDEX.json`与`code/consume003.py`提供当前工作网格、完整母体、原002引用、基底证据、来源总偏置/背景增量及可信原面ID。所有配置标记为工作候选；{s['no_review_flags']}个未触发当前比较提示，不表示人工验收通过。出现覆盖下降/CAD穿入/偏置触界的配置带review_flags，供下轮明确选择，不作为自动形变准入。

下一轮最值得验证：先确认薄体公共基底的系统位置，再研究多来源共同支持的局部残差；不要以增加形变自由度掩盖基底错误。已验证的是来源链、资格隔离、有界相对校正及可调用接口；部分重叠改善属初步有效，真实形状/基底绝对准确性仍不可评价。
'''
 (T/'TECHNICAL_REPORT.md').write_text(report)
 files=[p for p in (T/'runs/results').rglob('*')if p.is_file()and p.suffix in ['.json','.npz']]
 dest=T/'evidence/CORE_RESULTS.tar.gz'
 with tarfile.open(dest,'w:gz',compresslevel=6)as tf:
  for p in sorted(files):tf.add(p,arcname=str(p.relative_to(T)),recursive=False)
 members=[]
 with tarfile.open(dest)as tf:
  for m in tf.getmembers():
   p=T/m.name;h=hashlib.sha256(tf.extractfile(m).read()).hexdigest();assert h==sha(p);members.append(dict(path=m.name,sha256=h,bytes=m.size))
 save(T/'evidence/ARCHIVE_MANIFEST.json',dict(archive=asset(dest),members=members,scope='All 93 compact scientific outputs; upstream data and 002 retained by references; PNG selectively committed'))
 print('DELIVERED',json.dumps(clean(summary),ensure_ascii=False),'archive_bytes',dest.stat().st_size,flush=True)
if __name__=='__main__':main()
