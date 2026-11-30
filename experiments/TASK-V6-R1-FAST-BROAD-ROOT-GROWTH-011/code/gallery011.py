"""Small local pilot review; figures are actual FIT pixels and triangle meshes."""
from pathlib import Path
import html

import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

T11 = Path(__file__).resolve().parents[1]


def show_mesh(ax, vertices, faces, color, opacity, limit=1800):
    faces=np.asarray(faces)
    step=max(1,int(np.ceil(len(faces)/limit)))
    triangles=np.asarray(vertices)[faces[::step]]
    ax.add_collection3d(Poly3DCollection(triangles,facecolor=color,
                                         edgecolor='none',alpha=opacity))


def equal_axes(ax, vertices):
    points=np.concatenate([np.asarray(v) for v in vertices])
    center=(points.min(0)+points.max(0))/2
    radius=max(.5,float(np.ptp(points,axis=0).max())*.55)
    ax.set_xlim(center[0]-radius,center[0]+radius)
    ax.set_ylim(center[1]-radius,center[1]+radius)
    ax.set_zlim(center[2]-radius,center[2]+radius)
    ax.set_box_aspect((1,1,1))
    ax.set(xlabel='X/mm',ylabel='Y/mm',zlabel='Z/mm')


def overview(folder, p1, evidence, candidates):
    if not candidates:
        return None
    selected = candidates[:3]
    lead = selected[0][0]
    frames = lead['risk']['frames']
    uid = max(frames, key=lambda row:row['new_face_FN_recovered'])['id']
    baseline = evidence.base[uid]
    fig = plt.figure(figsize=(13, 8))
    for j, (row, body, mapping) in enumerate(selected):
        now = evidence._rebuild(body)[uid]
        old = baseline['predicted'];pred = now['predicted'];target = now['target'];known = ~now['unknown']
        picture = np.ones((*target.shape, 3), float)*.18
        picture[target & known] = [.47,.47,.47]
        picture[old & known] = [.24,.61,.42]
        picture[target & pred & ~old & known] = [.24,.85,.3]
        picture[~target & pred & ~old & known] = [.93,.27,.18]
        ax = fig.add_subplot(2,3,j+1);ax.imshow(picture);ax.set_axis_off()
        ax.set_title(f"#{j+1} root {row['root']} / P1 net {row['net']:+.4f}\n"
                     f"exposed {row['exposure'].get('exposed_stalk_length_mm')} mm",fontsize=9)
        ax = fig.add_subplot(2,3,j+4,projection='3d')
        show_mesh(ax,p1['V'],p1['F'],'#419671',.25)
        faces=body['F'][np.asarray(mapping['new_material_face_ids'],int)]
        show_mesh(ax,body['V'],faces,'#efaa3c',.9)
        equal_axes(ax,[p1['V'],body['V']])
        ax.set_title(f"{row['length_mm']:.1f} mm control / ellipse {row['radii']}",fontsize=9)
    fig.suptitle('A stage · 128 px FIT known region / '+uid+'\n'
                 'grey target, green P1, bright green recovered gap, red new FP; '
                 '3D green P1, orange new sweep / axes mm',fontsize=10)
    fig.tight_layout(rect=(0,0,1,.90))
    path=folder/'A_OVERVIEW.png';fig.savefig(path,dpi=120,bbox_inches='tight');plt.close(fig)
    return path


def page(folder, title, status, images, links):
    root=T11/'gallery';root.mkdir(parents=True,exist_ok=True)
    rows=['<h1>'+html.escape(title)+'</h1>', '<p>'+html.escape(status)+'</p>']
    for name,label in links:
        if (folder/name).exists():
            rows.append('<p><a href="../'+str((folder/name).relative_to(T11)).replace(' ','%20')+'">'+html.escape(label)+'</a></p>')
    for picture in images:
        if picture is not None and picture.exists():
            rows.append('<img style="max-width:98%;height:auto" src="../'+str(picture.relative_to(T11))+'">')
    name=folder.name+'_'+folder.parent.name+'.html'
    path=root/name
    path.write_text('<!doctype html><html lang="zh"><meta charset="utf-8"><title>'+html.escape(title)+'</title><body>'+''.join(rows)+'</body></html>',encoding='utf-8')
    pages=sorted(root.glob('*.html'))
    index=root/'index.html'
    entries=['<li><a href="'+p.name+'">'+html.escape(p.stem)+'</a></li>' for p in pages if p.name!='index.html']
    index.write_text('<!doctype html><html lang="zh"><meta charset="utf-8"><title>011 广搜根点 pilot</title><body><h1>011 广搜根点 pilot</h1><p>本地图仅展示真实 FIT 投影、实际网格与冻结后 GT；单位见图注。候选状态见收据。</p><ul>'+''.join(entries)+'</ul></body></html>',encoding='utf-8')
    return index
