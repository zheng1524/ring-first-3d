"""Postfreeze evidence summaries only; never alter candidates, selection or frozen files."""
from pathlib import Path
import sys,csv,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'code'))
from context015 import *
from context005 import scene,cast,rays

def enhance():
    report=T/'TECHNICAL_REPORT.md';text=report.read_text();marker='## Ip10.3固定局部窗口的其余FIT'
    if marker in text:return
    text=text.replace('# TASK-015 技术报告\n','# TASK-015 技术报告\n\n**流程限制：原运行旧加载器在冻结前预加载过HOLDOUT数组；预测只使用FIT。严格隔离复跑入口及11配置输入等价核查已补齐，原I/O偏差仍须保留，详见末节。**\n',1)
    resultrows=list(csv.DictReader((T/'evidence/RESULTS.csv').open()));axes=[];native_actual=0
    for i in range(11):
        out=folder(i);first=read(out/'FIRST.json');r=read(out/'RESULT.json');source_data,_=source(i);fit=source_data[2];p1=source_data[4];sc=scene(p1['V'],p1['F_solid']);views={f['case']+'/'+f['id']:f for f in fit['frames']};native_actual+=len(list((out/'native').glob('*/NATIVE.json')))
        for c in first['candidates']:
            if c['status']!='GENERATED' or c['arm']!='EXPANDED':continue
            e=c['exposure'];control=np.asarray(read(Path(c['candidate_path']).parent/'EMBEDDING.json')['control']);g=np.asarray(c['generator_control_mm']);a=control[-1]-control[0];b=g[-1]-g[0];angle=float(np.degrees(np.arccos(np.clip(a@b/(np.linalg.norm(a)*np.linalg.norm(b)),-1,1))))
            exit=np.asarray(e['exit_point']);end=np.asarray(e['centerline_endpoint']);v=views[c['proposal']['support_view']];uv=project_world(exit[None],v['K'],v['C']);z=float(((exit-v['C'][:3,3])@v['C'][:3,:3])[2]);hit=float(cast(sc,rays(uv,v['K'],v['C']))[0][0]);direction=end-exit;direction/=np.linalg.norm(direction)
            axes.append(dict(index=i,candidate=c['id'],proposed_patch_root=c['proposal']['root']['root_mm'],proposed_patch_occluded=c['proposal']['root_hidden_from_support'],actual_exit_mm=exit,actual_endpoint_mm=end,actual_exposed_axis=direction,actual_exit_occluded_in_support=bool(hit<z-.05),exposed_length_mm=e['exposed_stalk_length_mm'],requested_control_length_mm=c['proposal']['length_mm'],embedded_total_centerline_length_mm=e['total_centerline_length_mm'],generator_vs_embedded_axis_deg=angle))
        for row in resultrows:
            if int(row['index'])==i:
                row['invalid_geometry_N']=row.pop('invalid_union_N',row.get('invalid_geometry_N',''))
    table(T/'evidence/ACTUAL_ATTACHMENT_AUDIT.csv',axes);table(T/'evidence/RESULTS.csv',resultrows)
    save(T/'evidence/NATIVE_EXECUTION_AUDIT.json',dict(actual_native_receipts_N=native_actual,final_effective_native_N=sum(int(r['native_N']) for r in resultrows),extra_diagnostic='Ip10.3 initially selected coarse-best BODY_0_3, then replaced by formal014 BODY_0_2 under the same final budget; original rejected receipt retained',effective_expanded_hypotheses_N=180,effective_generated_mesh_N=144,effective_invalid_geometry_N=36,engineering_generation_invocations_N=200,engineering_explanation='18 initial Ip10.3 attempts (13 stopped at inherited inward gate), followed by same18 corrected targets;2 identical IIa4.5 targets replayed after empty-boundary adapter. Old receipts preserved; no extra target chosen by GT.',max_actual_embedded_axis_change_deg=max(a['generator_vs_embedded_axis_deg'] for a in axes)))
    summary='''## 本轮直接结论

- 相机链：11配置数值一致，最大核查误差约6.6e-11；未发现本轮适配错误或足以暂停配置的上游冲突。独立图像证据覆盖有限，形状结论条件于冻结相机。
- 搜索：180个有效预算内提议，144个真实网格，35个空/畸形并集及1个非唯一首出口候选保留失败。最终61个原生竞争者，另有1个已归档的主体基线诊断收据；不是额外独立样本。
- 正式输出：6个主体形变、2个扩大外伸网格、3个精确P1。Ip20/005实际外露10.755mm、Ip5.6/004仅0.223mm；后者原生均值改善约0.004px，与P1接近。
- HERO：没有可评价轮廓排序被可靠轴向深度证据改变。Is4.8是在轮廓不可评价时由首交深度解除枚举平局，最终主体与014相同；它不是柄方向得到确认。

提议的附着patch、嵌入后的真实首出口和末端分别记录在evidence/ACTUAL_ATTACHMENT_AUDIT.csv。不能把“提议patch被挡”直接等同于“真实外露交界被挡”。所有扩大候选的实际嵌入轴向与生成器轴向已核对；实际外露长度与控制长度分列。有限搜索不排除其他未生成方向。

'''
    text=text.replace('## 相机链与真实观测',summary+'## 相机链与真实观测',1)
    rows=list(csv.DictReader((folder(2)/'IP103_FIXED_WINDOWS.csv').open()));fig=read(T/'evidence/FIGURE_RECEIPTS.json')[1];chosen=fig['candidate'];candidates=['P1','014_P2','014_VISIBLE_REFUTE',chosen];uids=[r['id'] for r in read(T14/'evidence/FIGURE_RECEIPTS.json')[:1][0].values() if isinstance(r,dict) and 'id' in r]
    uids=[read(T14/'evidence/FIGURE_RECEIPTS.json')[0][k]['id'] for k in ('support','refute')];by={(r['candidate'],r['id']):r for r in rows};other=sorted({r['id'] for r in rows}-set(uids));finite=lambda x:np.isfinite(float(x or 'nan'));common=[uid for uid in other if all(finite(by[c,uid]['after_px']) for c in candidates)]
    lines=[marker,'',f'以下使用同一组014固定原生窗口。两个指定帧之外共{len(other)}个FIT，其中四方案共同可评价局部边界{len(common)}帧；其余保持NaN。所有FIT均参与提出/筛选，不能称独立验证。015正式P2在Ip10.3与014主体完全相同。','', '|方案|004/1015 补回/越界px|005/1085 补回/越界px|其余共同FIT局部边界均值px|','|---|---:|---:|---:|']
    for c in candidates:
        a=by[c,uids[0]];b=by[c,uids[1]];mean=float(np.mean([float(by[c,uid]['after_px']) for uid in common]));lines.append(f"|{c}|{a['filled_polyp_px']}/{a['new_background_px']}|{b['filled_polyp_px']}/{b['new_background_px']}|{mean:.4f}|")
    lines+=['',f'图示{chosen}在005被挡、没有新增已知背景，但004仍有537px越界，另在004/880触发原生P0保护门限；可见性线索没有使它成为正式输出。其他新候选的逐帧排除证据见CANDIDATES.csv与各配置RESULT.json。','']
    text=text.replace('## 冻结后共同评价','\n'.join(lines)+'\n## 冻结后共同评价',1)
    text+='\n最终核查：10项聚焦测试通过，2294份冻结文件及代码哈希保持一致，11份正式网格单连通、封闭且朝向一致；获选收据FCL通过。两张本地PNG已人工式查看核对。验证状态为PASS_CHECKS_WITH_IO_PROTOCOL_DEVIATION，不能把它简写成整个任务协议无偏差通过。\n'
    report.write_text(text)
    save(T/'evidence/REPORT_AUDIT.json',dict(status='PASS_WITH_DISCLOSED_IO_DEVIATION',local_other_FIT_N=len(other),common_local_boundary_N=len(common),figure_candidate=chosen,figure_N=2,formal_mesh_checks='single component,watertight,consistent winding,positive closed volume; not a GT volume claim',test_log=Path('/tmp/task015_tests_final.log').read_text(),frozen_prediction_changed=False))

if __name__=='__main__':enhance()
