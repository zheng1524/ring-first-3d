"""Compact local review: real RGB, frozen shape score, and failed proposals."""
from pathlib import Path
import argparse
import json
import sys

import numpy as np

T10=Path(__file__).resolve().parents[1]
INDEXES=(4,3,2,1)


def build(source_root):
    root=Path(source_root).resolve()
    t8=root/'experiments/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008'
    t7=root/'experiments/TASK-V6-R1-CONTOUR-SPARSE-HERO-GROWTH-007'
    for folder in (t8/'code',t7/'code'):
        if str(folder) not in sys.path:
            sys.path.insert(0,str(folder))
    import bootstrap008 as b8
    import gallery007
    import gallery008
    from run010 import save
    if not (T10/'PREDICTION_FREEZE.json').exists():
        raise ValueError('010_GALLERY_REQUIRES_FREEZE')
    gallery008.T8=T10
    gallery008.save=save
    vis=gallery007.vis
    destination=T10/'gallery'
    destination.mkdir(parents=True,exist_ok=True)
    links=[]
    for index in INDEXES:
        item=b8.items()[index]
        folder=T10/'runs/results'/item['group']/item['configuration']
        if not (folder/'GT_SHAPE.json').exists():
            raise ValueError('010_GT_SCORE_REQUIRED')
        states={name:dict(np.load(folder/(name+'.npz'))) for name in ('P0','P1','P2')}
        data=b8.load(item)
        rgb,selected=gallery007.render_rgb(folder,data,states)
        gt=gallery008.render_gt(folder)
        growth=json.loads((folder/'GROWTH.json').read_text())
        candidate=None
        failed=[(j,row) for j,row in enumerate(growth['attempts'])
                if row.get('status')=='REJECTED' and (folder/('candidate_'+str(j))/'AFTER_REOPT.npz').exists()]
        if failed:
            failed.sort(key=lambda pair:(len(pair[1].get('final',{}).get('reasons',[])),
                                         -pair[1].get('final',{}).get('direction',{}).get('video_balanced_net_fraction',-1e9)))
            j,row=failed[0]
            body=dict(np.load(folder/('candidate_'+str(j))/'AFTER_REOPT.npz'))
            fig=vis.plt.figure(figsize=(9,4.2));ax=fig.add_subplot(121,projection='3d');sec=fig.add_subplot(122)
            vis.show_mesh(ax,states['P2']['V'],states['P2']['F'],gallery007.COL['P2'],.32,len(states['P2']['F']))
            added=(body['F']>=len(states['P1']['V'])).any(1)
            if 'face_operand' in body:
                added |= np.asarray(body['face_operand'])==1
            if added.any():
                vis.show_mesh(ax,body['V'],body['F'][added],gallery007.COL['added'],.8,int(added.sum()))
            gallery007._equal3(ax,[states['P2']['V'],body['V']])
            origin=states['P1']['V'][np.unique(states['P1']['F'])].mean(0)
            normal=np.array([0.,1.,0.]);basis=np.array([[1.,0.],[0.,0.],[0.,1.]])
            curves=[gallery007._section(sec,states['P2']['V'],states['P2']['F'],normal,origin,basis,
                                        gallery007.COL['P2'],'frozen final'),
                    gallery007._section(sec,body['V'],body['F'],normal,origin,basis,
                                        gallery007.COL['added'],'rejected candidate','dashed')]
            gallery007._limits2(sec,curves)
            sec.set(xlabel='X / mm',ylabel='Z / mm',title='P1 centered actual triangle section')
            sec.legend(fontsize=7)
            fig.suptitle('REJECTED proposal · '+row['label']+' · '+', '.join(row['final']['reasons'][:2]),fontsize=8)
            fig.tight_layout(rect=(0,0,1,.89));candidate=folder/'REJECTED_CANDIDATE.png'
            fig.savefig(candidate,dpi=115,bbox_inches='tight');vis.plt.close(fig)
        save(folder/'REVIEW010.json',dict(RGB=[b8.asset(p) for p in rgb],
                                           GT=[b8.asset(p) for p in gt],
                                           candidate=b8.asset(candidate) if candidate else None,
                                           selected_frames=selected,GT_read=True,
                                           prediction_freeze_sha256=b8.sha(T10/'PREDICTION_FREEZE.json')))
        parts=['<p><a href="index.html">全部配置</a></p>',
               '<h1>'+vis.esc(item['group']+' / '+item['configuration'])+'</h1>',
               '<p>'+vis.esc(growth['status'])+'；新增材料面 '+str(len(states['P2']['F'])-len(states['P1']['F']))+
               '；单位 mm。GT 独立与固定 P0 SE(3) 仅评价形状，部署位姿未知。</p>']
        for filename,label in [('RESULT.json','结果'),('GROWTH.json','逐候选阶段账'),
                               ('SEEDS.json','种子'),('EVALUATION.json','FIT/HOLDOUT'),
                               ('GT_SHAPE.json','GT 双向形状指标')]:
            if (folder/filename).exists():
                parts.append('<a href="'+vis.relative(folder/filename,destination)+'">'+label+'</a> · ')
        for image in gt+rgb+([candidate] if candidate else []):
            parts.append('<img loading="lazy" src="'+vis.relative(image,destination)+'">')
        name=f'{index:02d}.html'
        (destination/name).write_text(vis.page('010 '+item['group'],''.join(parts)),encoding='utf-8')
        links.append('<li><a href="'+name+'">'+vis.esc(item['group']+' / '+item['configuration'])+'</a></li>')
        print('GALLERY010',index,len(gt),len(rgb),flush=True)
    intro='<p>四配置、三物理息肉；同名不同 Ring 条件不重复计入实体。预测和候选选择冻结后才读取原 Blender GT。每视频仅少量真实 RGB，另附真实三角截面与失败候选。</p>'
    intro+='<p><a href="../TECHNICAL_REPORT.md">技术报告</a> · <a href="../PREDICTION_FREEZE.json">预测冻结</a> · <a href="../evidence/THRESHOLD_PREFLIGHT.json">门槛预检</a></p>'
    page=destination/'index.html'
    page.write_text(vis.page('010 多方向连通生长',intro+'<ul>'+''.join(links)+'</ul>'),encoding='utf-8')
    return page


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source-root',required=True)
    print(build(p.parse_args().source_root))
