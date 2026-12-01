"""User-requested display of frozen TASK-015 P2 surfaces, without scientific reruns."""
from pathlib import Path
import hashlib
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from matplotlib.patches import Patch
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

OUT = Path(__file__).resolve().parent
T = OUT.parents[1]

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    plt.rcParams.update({'font.family': 'Noto Sans CJK JP', 'axes.unicode_minus': False})
    cases = []
    for path in T.glob('runs/*/*/P2.npz'):
        result = json.loads((path.parent / 'RESULT.json').read_text())
        assert sha(path) == result['P2_sha256']
        cases.append((result['index'], path, result))
    assert len(cases) == 11
    cases.sort()
    fig = plt.figure(figsize=(18, 19), facecolor='#f3f6fa')
    fig.suptitle('TASK-015｜本轮息肉主体与正式外伸网格', fontsize=22, y=.985, fontweight='bold')
    fig.text(.5, .955, '8 枚实体 · 11 个配置 · 每格两个固定视角 · 直接读取冻结 P2', ha='center', fontsize=12, color='#45546a')
    gs = fig.add_gridspec(4, 3, left=.025, right=.975, bottom=.09, top=.93, hspace=.16, wspace=.055)
    rows = []
    states = {'BODY_SELECTED': '主体更新', 'STALK_SELECTED': '主体＋外伸网格', 'CANDIDATES_REJECTED': '保留 P1'}
    for i, path, result in cases:
        data = dict(np.load(path, allow_pickle=False))
        V, F = data['V'], data['F']
        assert np.isfinite(V).all() and F.min() >= 0 and F.max() < len(V)
        sweep = np.zeros(len(F), dtype=bool)
        mapping_path = None
        if result['status'] == 'STALK_SELECTED':
            selected = Path(result['selected']['candidate_path'])
            candidate = np.load(selected, allow_pickle=False)
            assert np.array_equal(V, candidate['V']) and np.array_equal(F, candidate['F'])
            mapping_path = selected.parent / 'MAPPING.json'
            mapping = json.loads(mapping_path.read_text())
            sweep[np.asarray(mapping['new_sweep_material_face_ids'], dtype=int)] = True
            assert np.array_equal(sweep, data['face_operand'] == 1)
        used = V[np.unique(F)]
        lo, hi = used.min(0), used.max(0)
        center, span = (lo + hi) / 2, max(hi - lo) * .61
        base = fig.add_subplot(gs[i // 3, i % 3])
        base.set_facecolor('white')
        base.set_xticks([]); base.set_yticks([])
        for spine in base.spines.values():
            spine.set_edgecolor('#dae1eb')
        name = result['group'].removeprefix('GP_').split('_closed')[0].replace('_', ' ')
        base.text(.04, .95, name + '  |  ' + result['configuration'], transform=base.transAxes, fontsize=13, fontweight='bold', va='top')
        base.text(.04, .86, states[result['status']], transform=base.transAxes, fontsize=10, color='#ad5a16' if sweep.any() else '#426780')
        triangles = V[F]
        normals = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
        normals /= np.maximum(np.linalg.norm(normals, axis=1)[:, None], 1e-12)
        color = np.tile(to_rgb('#5b9ec8'), (len(F), 1))
        color[sweep] = to_rgb('#efaa55')
        bbox = base.get_position()
        for j, azimuth in enumerate((-60, 120)):
            ax = fig.add_axes([bbox.x0 + bbox.width * (.005 + .49*j), bbox.y0 + bbox.height*.14, bbox.width*.49, bbox.height*.68], projection='3d')
            ax.set_proj_type('ortho')
            light = np.array([np.cos(np.deg2rad(azimuth)), np.sin(np.deg2rad(azimuth)), .8])
            light /= np.linalg.norm(light)
            shade = .58 + .42*np.abs(normals @ light)
            ax.add_collection3d(Poly3DCollection(triangles, facecolors=color*shade[:, None], edgecolors=(.15, .25, .33, .13), linewidths=.12))
            ax.set(xlim=(center[0]-span, center[0]+span), ylim=(center[1]-span, center[1]+span), zlim=(center[2]-span, center[2]+span))
            ax.set_box_aspect((1, 1, 1)); ax.view_init(elev=22, azim=azimuth); ax.set_axis_off()
            ax.text2D(.5, .04, '视角 A' if j == 0 else '视角 B', transform=ax.transAxes, ha='center', fontsize=8, color='#66758a')
        extent = hi - lo
        base.text(.5, .055, f'X / Y / Z 尺寸：{extent[0]:.2f} / {extent[1]:.2f} / {extent[2]:.2f} mm', transform=base.transAxes, ha='center', fontsize=9)
        rows.append(dict(index=i, group=result['group'], configuration=result['configuration'], status=result['status'], P2_path=str(path), P2_sha256=sha(path), rendered_vertices_N=len(np.unique(F)), material_faces_N=len(F), sweep_faces_N=int(sweep.sum()), extent_xyz_mm=extent.tolist(), mapping_path=str(mapping_path) if mapping_path else None, mapping_sha256=sha(mapping_path) if mapping_path else None))
    ax = fig.add_subplot(gs[3, 2]); ax.axis('off')
    ax.text(.06, .85, '读取说明', fontsize=15, fontweight='bold')
    ax.text(.06, .69, '蓝色：主体材料表面\n橙色：并集中的扫掠材料表面\n\n6 个主体更新 / 2 个外伸 / 3 个 P1\n\n每格按自身尺寸放大，格间不同比例。\n每格内部两视角等比例、无形变。\n显示 F 表面，不另绘推断基底封口。', fontsize=11, linespacing=1.65, va='top', color='#45546a')
    fig.legend(handles=[Patch(color='#5b9ec8', label='主体表面'), Patch(color='#efaa55', label='外伸扫掠表面')], loc='lower center', bbox_to_anchor=(.5, .052), ncol=2, frameon=False, fontsize=12)
    fig.text(.5, .035, '保留各配置冻结坐标；未加载或叠加 GT。外伸网格不等于解剖柄或 HERO 方向已确认。', ha='center', fontsize=10, color='#45546a')
    fig.text(.5, .019, '这是用户追加要求的网格展示；评价与 I/O 流程限制见 TASK-015 技术报告。', ha='center', fontsize=10, color='#45546a')
    png = OUT / '015_息肉主体总览.png'
    fig.savefig(png, dpi=170, facecolor=fig.get_facecolor()); plt.close(fig)
    assert all(sha(Path(r['P2_path'])) == r['P2_sha256'] for r in rows)
    receipt = dict(status='VERIFIED_FROZEN_P2_DISPLAY', user_authorization='输出这一轮的息肉主体可视化', configurations_N=11, physical_groups_N=8, GT_read=False, scientific_rerun=False, views=[dict(elevation_deg=22, azimuth_deg=a) for a in (-60,120)], projection='orthographic; equal xyz scale within each configuration; per-configuration display scale', input_surface='P2.npz F material faces; no extra F_solid cap', image=png.name, image_sha256=sha(png), rows=rows)
    (OUT / 'RECEIPT.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps(dict(status=receipt['status'], image=str(png), configurations_N=len(rows)), ensure_ascii=False))

if __name__ == '__main__':
    main()
