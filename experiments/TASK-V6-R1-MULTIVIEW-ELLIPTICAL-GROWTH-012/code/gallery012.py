"""Small local gallery of actual 012 FIT projections and postfreeze GT shapes."""
from pathlib import Path
import html
import json
import os
import sys

import matplotlib.pyplot as plt
import numpy as np

from cohort012 import T12, T8_FROZEN, sha
from posteval012 import require_freeze, arm_folder
from run012 import read
from gallery011 import show_mesh, equal_axes


def relative(path):
    return os.path.relpath(Path(path).resolve(),T12/'gallery').replace(' ','%20')


def rigid(vertices,matrix):
    T=np.asarray(matrix,float)
    if T.shape!=(4,4) or not np.allclose(T[3],[0,0,0,1]) or not np.allclose(T[:3,:3].T@T[:3,:3],np.eye(3),atol=1e-5):
        raise ValueError('NON_RIGID_GT_TRANSFORM')
    return np.asarray(vertices)@T[:3,:3].T+T[:3,3]


def gt_figure(case,score):
    if score['status']!='EVALUATED_ALIGNED_SHAPE':return None
    entry=score['GT_identity']
    code=T8_FROZEN/'code'
    if str(code) not in sys.path:sys.path.insert(0,str(code))
    import gt008
    gt008.asset(entry['mesh_path'],entry['sha256'])
    gt008.asset(entry['original_blend']['path'],entry['original_blend']['sha256'])
    _,_,load_gt=gt008._runtime();gt=load_gt(entry)
    GV=np.asarray(gt['V']);GF=np.asarray(gt.get('F_material',gt['F']))
    names=('P1','B0','B1','B2')
    bodies={'P1':dict(np.load(Path(case['source_folder'])/'P1.npz'))}
    for arm in ('B0','B1','B2'):
        bodies[arm]=dict(np.load(arm_folder(case,arm)/'P2.npz'))
    fig=plt.figure(figsize=(16,8))
    for row,alignment in enumerate(('independent','fixed_P0')):
        for column,name in enumerate(names):
            state=score['states'][name]
            T=state['T'] if alignment=='independent' else score['states']['P0']['T']
            body=bodies[name];V=rigid(body['V'],T)
            ax=fig.add_subplot(2,4,row*4+column+1,projection='3d')
            show_mesh(ax,GV,GF,'#777777',.35,1500)
            show_mesh(ax,V,body['F'],'#3aa78c' if name=='P1' else '#e5a238',.55,1500)
            equal_axes(ax,[GV,V]);ax.view_init(20,40)
            metric=state[alignment]
            if alignment=='fixed_P0':metric=metric['metrics']
            ax.set_title(name+' / '+alignment+'\nmean '+f"{metric['symmetric_mean_mm']:.2f}"+
                         ' mm, P95 '+f"{metric['symmetric_p95_mm']:.2f}"+' mm',fontsize=9)
            ax.tick_params(labelsize=6,pad=0)
    fig.suptitle(case['group']+' / '+case['configuration']+
                 ' · original Blender GT grey; P1 green; arm P2 orange · scale 1 · deployment pose unknown',fontsize=10)
    fig.tight_layout(rect=(0,0,1,.94))
    path=T12/'gallery/assets'/('GT_'+str(case['index'])+'.png')
    path.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(path,dpi=110,bbox_inches='tight');plt.close(fig)
    return path


def build():
    frozen=require_freeze()
    report=T12/'TECHNICAL_REPORT.md'
    if not report.exists():raise ValueError('012_REPORT_REQUIRED')
    gallery=T12/'gallery';gallery.mkdir(parents=True,exist_ok=True)
    table=[]
    for case in frozen['expected']:
        group=case['group'];conf=case['configuration'];index=case['index']
        score=read(T12/'runs/postfreeze'/group/conf/'GT_SHAPE.json')
        fit=read(T12/'runs/postfreeze'/group/conf/'FIT_HOLDOUT.json')
        figure=gt_figure(case,score)
        images=[]
        common=T12/'runs/common'/group/conf/'A_OVERVIEW.png'
        if common.exists():images.append(('A：细宽与较宽初始候选，真实 FIT 像素和网格',common))
        for arm in ('B1','B2'):
            picture=arm_folder(case,arm)/'B_OVERVIEW.png'
            if picture.exists():images.append((arm+'：联合方向、长度、椭圆截面候选',picture))
        if figure:images.append(('冻结后原始 Blender GT 形状对照',figure))
        cells=[]
        for arm in ('B0','B1','B2'):
            folder=arm_folder(case,arm)
            result=read(folder/'RESULT.json');growth=read(folder/'GROWTH.json')
            selected=growth.get('selected_candidate')
            attempt=growth['attempts'][selected] if selected is not None else None
            exposure=(attempt or {}).get('coarse_exposure',{}).get('exposed_stalk_length_mm')
            gt_state=score.get('states',{}).get(arm)
            metric=gt_state['independent']['symmetric_mean_mm'] if gt_state else None
            cells.append(dict(arm=arm,status=result['status'],exposure=exposure,GT_mean_mm=metric,
                              result=folder/'RESULT.json',growth=folder/'GROWTH.json'))
        title=group+' / '+conf
        parts=['<!doctype html><html lang="zh"><meta charset="utf-8"><title>'+html.escape(title)+'</title>',
               '<body style="max-width:1100px;margin:36px auto;font:15px/1.55 system-ui;color:#24342f">',
               '<p><a href="index.html">← 012 总览</a></p><h1>'+html.escape(title)+'</h1>',
               '<p>配置 '+str(index+1)+'/11 · '+html.escape(case['source_kind'])+' · '+
               html.escape(case['coordinate_status'])+' · SCREEN '+html.escape(case['SCREEN'])+'</p>',
               '<table border="1" cellspacing="0" cellpadding="6"><tr><th>臂</th><th>状态</th><th>SDF 外露 mm</th><th>GT 独立均值 mm</th><th>收据</th></tr>']
        for cell in cells:
            parts.append('<tr><td>'+cell['arm']+'</td><td>'+html.escape(cell['status'])+'</td><td>'+
                         (f"{cell['exposure']:.3f}" if cell['exposure'] is not None else 'NOT_EVALUABLE')+
                         '</td><td>'+(f"{cell['GT_mean_mm']:.3f}" if cell['GT_mean_mm'] is not None else 'NO_VERIFIED_3D_GT')+
                         '</td><td><a href="'+relative(cell['result'])+'">RESULT</a> · <a href="'+
                         relative(cell['growth'])+'">GROWTH</a></td></tr>')
        parts.append('</table><p>独立刚体对齐只测形状；部署位姿未知。图像来自真实 FIT 投影、实际生成网格与核验原 Blender GT。P2 只保存通过硬门的候选。</p>')
        parts.append('<p><a href="'+relative(T12/'runs/postfreeze'/group/conf/'FIT_HOLDOUT.json')+'">FIT/HOLDOUT</a> · '+
                     '<a href="'+relative(T12/'runs/postfreeze'/group/conf/'GT_SHAPE.json')+'">GT 形状收据</a></p>')
        for label,path in images:
            parts.append('<h2>'+html.escape(label)+'</h2><img style="max-width:100%;height:auto" src="'+relative(path)+'">')
        parts.append('</body></html>')
        page=gallery/(f'{index:02d}.html');page.write_text(''.join(parts),encoding='utf-8')
        table.append((index,group,conf,cells,score['status']))
    parts=['<!doctype html><html lang="zh"><meta charset="utf-8"><title>012 多视角椭圆生长</title>',
           '<body style="max-width:1100px;margin:36px auto;font:15px/1.55 system-ui;color:#24342f">',
           '<h1>012 多视角椭圆生长 pilot</h1>',
           '<p>固定 8 个物理息肉、11 个配置；三臂共用 P1、相机和预算。结果图包含实际 FIT 像素、BSplineSweep 网格及冻结后 GT。GT 是形状对齐，部署位姿未知。</p>',
           '<p><a href="../TECHNICAL_REPORT.md">技术报告</a> · <a href="../evidence/RESULTS.csv">完整配对指标</a> · '+
           '<a href="../evidence/DIRECTION_BINS.csv">分方向 FN/FP</a> · '+
           '<a href="../evidence/HERO_SOURCES.csv">HERO 来源</a></p>',
           '<table border="1" cellspacing="0" cellpadding="6"><tr><th>配置</th><th>坐标</th><th>B0</th><th>B1</th><th>B2</th><th>GT</th></tr>']
    for index,group,conf,cells,gt_status in table:
        parts.append('<tr><td><a href="'+f'{index:02d}.html'+'">'+html.escape(group+'/'+conf)+'</a></td><td>'+html.escape(frozen['expected'][index]['coordinate_status'])+'</td>'+''.join(
            '<td>'+html.escape(cell['status'])+'</td>' for cell in cells)+'<td>'+html.escape(gt_status)+'</td></tr>')
    parts.append('</table><p>004/005 在同一物理息肉内，不是两个独立组；无原始三维 GT 时明示 NO_VERIFIED_3D_GT。</p></body></html>')
    index=gallery/'index.html';index.write_text(''.join(parts),encoding='utf-8')
    print('012_GALLERY',index,len(table),flush=True)
    return index


if __name__=='__main__':build()
