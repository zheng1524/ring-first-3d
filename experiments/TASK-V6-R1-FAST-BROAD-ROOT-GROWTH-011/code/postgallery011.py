"""Postfreeze local visual review of P1 growth, Ring and aligned Blender GT."""
from pathlib import Path
import argparse
import html
import json

import matplotlib.pyplot as plt
import numpy as np

from gt011 import require_freeze
from run011 import T11,init_source,source,model_for,select_for_b,sha
from gallery011 import show_mesh,equal_axes,page
from evidence010 import ProjectionEvidence
from search010 import describe
from sweep007 import mapping_for


def rigid(vertices,matrix):
    transform=np.asarray(matrix,float)
    if transform.shape!=(4,4) or not np.allclose(transform[3],[0,0,0,1]) or not np.allclose(transform[:3,:3].T@transform[:3,:3],np.eye(3),atol=1e-5):
        raise ValueError('NON_RIGID_GT_TRANSFORM')
    return np.asarray(vertices)@transform[:3,:3].T+transform[:3,3]


def candidate_for(folder,p1,roots):
    growth=json.loads((folder/'GROWTH.json').read_text())
    number=growth.get('selected_candidate')
    if number is None:
        number=growth.get('best_provisional')
    if number is None or not (folder/('final_candidate_'+str(number))/'CANDIDATE.npz').exists():
        return None,None,None
    final=folder/('final_candidate_'+str(number))
    body=dict(np.load(folder/'P2.npz' if growth['selected_candidate'] is not None
                      else final/'CANDIDATE.npz'))
    mapping_path=final/'MAPPING.json'
    if mapping_path.exists():
        mapping=json.loads(mapping_path.read_text())
    else:
        a=json.loads((folder/'A_CANDIDATES.json').read_text())['candidates']
        b=json.loads((folder/'B_PROGRESS.json').read_text())['candidates']
        row=select_for_b([x for x in a+b if x.get('score',-1e9)>-1e8])[number]
        model=model_for(p1,roots[row['root']],row)
        _,reconstructed,_=describe(model,p1)
        if not np.array_equal(reconstructed['V'],body['V']):
            raise ValueError('PROVISIONAL_MODEL_NOT_RECONSTRUCTED')
        mapping=mapping_for(model,p1,body)
    return body,mapping,number


def multiview(folder,p1,body,mapping,data_fit,parent_native):
    evidence=ProjectionEvidence(data_fit,p1,parent_native,reliable_iou=0.,long_side=128)
    risk=evidence.evaluate(body,mapping['new_material_face_ids'],[])
    frames=risk['frames']
    chosen=[]
    for row in (max(frames,key=lambda x:x['new_face_FN_recovered']),
                min(frames,key=lambda x:x['net_fraction'])):
        if row['id'] not in chosen:chosen.append(row['id'])
    for video in sorted({x['video'] for x in frames}):
        options=[x for x in frames if x['video']==video and x['id'] not in chosen]
        if options and len(chosen)<3:chosen.append(max(options,key=lambda x:x['new_face_FN_recovered'])['id'])
    for row in frames:
        if len(chosen)>=3:break
        if row['id'] not in chosen:chosen.append(row['id'])
    current=evidence._rebuild(body)
    fig=plt.figure(figsize=(15,8))
    for j,uid in enumerate(chosen[:3]):
        old=evidence.base[uid]['predicted'];now=current[uid]
        target=now['target'];known=~now['unknown'];pred=now['predicted']
        picture=np.ones((*target.shape,3))*.16
        picture[target&known]=[.5,.5,.5]
        picture[old&known]=[.2,.6,.4]
        picture[target&pred&~old&known]=[.25,.9,.3]
        picture[~target&pred&~old&known]=[.95,.25,.2]
        ax=fig.add_subplot(2,3,j+1);ax.imshow(picture);ax.axis('off')
        row=next(x for x in frames if x['id']==uid)
        ax.set_title(uid.split('/')[-1]+f" / P1 net {row['net_fraction']:+.4f}\n"
                     f"new FN {row['new_face_FN_recovered']}, FP {row['FP_added']}",fontsize=9)
    ids=np.asarray(mapping['new_material_face_ids'],int)
    sweep_faces=body['F'][ids]
    center=body['V'][np.unique(sweep_faces)].mean(0)
    cad=next(iter(data_fit['video_cads'].values()))
    for j,(elev,azim) in enumerate(((5,25),(5,115),(65,35))):
        ax=fig.add_subplot(2,3,j+4,projection='3d')
        show_mesh(ax,cad['V'],cad['F'],'#777777',.16,1000)
        show_mesh(ax,p1['V'],p1['F'],'#328d68',.22,1600)
        show_mesh(ax,body['V'],sweep_faces,'#ec9f38',.9,1000)
        radius=2.5
        ax.set_xlim(center[0]-radius,center[0]+radius)
        ax.set_ylim(center[1]-radius,center[1]+radius)
        ax.set_zlim(center[2]-radius,center[2]+radius)
        ax.set_box_aspect((1,1,1));ax.view_init(elev,azim)
        ax.set(xlabel='X/mm',ylabel='Y/mm',zlabel='Z/mm')
        ax.set_title('local root / Ring grey (if in crop), P1 green, new orange',fontsize=9)
    fig.suptitle(folder.parent.name+' / '+folder.name+' · P1→candidate actual known FIT / 128 px; actual triangles and mm',fontsize=10)
    fig.tight_layout(rect=(0,0,1,.94))
    output=folder/'FINAL_MULTIVIEW.png';fig.savefig(output,dpi=125,bbox_inches='tight');plt.close(fig)
    return output


def gt_compare(folder):
    score=json.loads((folder/'GT_SHAPE.json').read_text())
    if score['status']!='EVALUATED_ALIGNED_SHAPE':
        return None
    export=folder/'GT_ALIGNED.npz'
    if sha(export)!=score['gt_export']['sha256']:
        raise ValueError('GT_EXPORT_CHANGED')
    gt=dict(np.load(export));body=dict(np.load(folder/'P2.npz'))
    V=np.asarray(gt['GT_V_mm']);F=np.asarray(gt['GT_F_material'],int)
    transforms=[('independent SE(3)',score['states']['P2']['T']),
                ('fixed P0 SE(3)',score['states']['P0']['T'])]
    fig=plt.figure(figsize=(13,8))
    for row,(label,T) in enumerate(transforms):
        Q=rigid(body['V'],T)
        for col,(elev,azim) in enumerate(((0,0),(0,90),(75,35))):
            ax=fig.add_subplot(2,3,row*3+col+1,projection='3d')
            show_mesh(ax,V,F,'#777777',.40,1800)
            show_mesh(ax,Q,body['F'],'#2c936d',.40,1800)
            equal_axes(ax,[V,Q]);ax.view_init(elev,azim)
            ax.set_xticks([-5,0,5]);ax.set_yticks([-5,0,5]);ax.set_zticks([-5,0,5])
            ax.tick_params(labelsize=6,pad=0)
            if col==0:ax.set_xticklabels([])
            if col==1:ax.set_yticklabels([])
            ax.set_title(label+' / GT grey, P2 green',fontsize=9)
    fig.suptitle(folder.parent.name+' / '+folder.name+' · frozen P2 vs original Blender GT · scale=1, deployment pose unknown',fontsize=10)
    fig.tight_layout(rect=(0,0,1,.94))
    output=folder/'GT_COMPARE.png';fig.savefig(output,dpi=120,bbox_inches='tight');plt.close(fig)
    return output


def build(source_root):
    frozen=require_freeze()
    for record in frozen['files']:
        if sha(record['path'])!=record['sha256']:
            raise ValueError('FROZEN_PREDICTION_CHANGED:'+record['path'])
    env=init_source(source_root)
    for expected in frozen['expected']:
        index=expected['index']
        item,_,fit,_,p1,_,parent_native=source(index,env)
        folder=T11/'runs/results'/item['group']/item['configuration']
        if not (folder/'GT_SHAPE.json').exists():
            raise ValueError('GT_EVALUATION_REQUIRED')
        roots=json.loads((folder/'ROOTS.json').read_text())['roots']
        candidate,mapping,_=candidate_for(folder,p1,roots)
        images=[folder/'A_OVERVIEW.png']
        if candidate is not None:
            images.append(multiview(folder,p1,candidate,mapping,fit,parent_native))
        images.append(gt_compare(folder))
        page(folder,item['group']+' / '+item['configuration'],expected['status'],images,
             [('RESULT.json','结果'),('A_CANDIDATES.json','A 级候选'),
              ('B_PROGRESS.json','B 级生长'),('GROWTH.json','接纳与 PROVISIONAL'),
              ('EVALUATION_POSTFREEZE.json','FIT/HOLDOUT'),
              ('GT_SHAPE.json','GT 形状指标')])
        print('011_GALLERY',index,len([x for x in images if x is not None]),flush=True)
    entries=[]
    for item in frozen['expected']:
        filename=item['configuration']+'_'+item['group']+'.html'
        label=item['group']+' / '+item['configuration']
        entries.append('<li><a href="'+html.escape(filename)+'">'+html.escape(label)+'</a> — '
                       +html.escape(item['status'])+'</li>')
    index=T11/'gallery/index.html'
    index.write_text('<!doctype html><html lang="zh"><meta charset="utf-8"><title>011 广搜根点 pilot</title>'
                     '<body style="max-width:960px;margin:40px auto;font:16px/1.65 system-ui;color:#25352e">'
                     '<h1>011 广搜根点与参数化生长</h1>'
                     '<p>四个配置，三个独立物理组；Ip12/005 与 /004 接受约 1.3 mm 外露生长，'
                     'Ip10.3 保留 PROVISIONAL，IIa4.5 停在 A 级。预测冻结后才评估 HOLDOUT 与 GT。</p>'
                     '<p><a href="../TECHNICAL_REPORT.md">技术报告</a> · '
                     '<a href="../evidence/RESULTS.csv">结果表</a> · '
                     '<a href="../evidence/DIRECTION_BINS.csv">分方向 FN/FP</a> · '
                     '<a href="../evidence/GT_PAIRED.csv">GT 与原生评价</a></p>'
                     '<ul>'+''.join(entries)+'</ul>'
                     '<p>图像使用真实 FIT 投影、预测三角网格和冻结后 Blender GT。'
                     'GT 图仅为固定尺度形状对齐；部署位姿未知。单位和颜色见各图。</p></body></html>',encoding='utf-8')
    return index


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source-root',required=True)
    print(build(p.parse_args().source_root))
