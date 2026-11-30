"""Compact 009 gallery from real RGB, final body and post-freeze original GT."""
from pathlib import Path
import json
import sys

import numpy as np

T9 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(T9 / 'code'))
from run009 import T8, INDEXES, RUNS, b8, save
import gallery007
import gallery008


def rejected_candidate_image(folder, states):
    """Show one fixed-order failed proposal with an explicit nonfinal label."""
    growth = json.loads((folder / 'GROWTH.json').read_text())
    attempts = growth.get('attempts', [])
    failed = next((a for a in attempts if a.get('post_topology_attempted_steps', 0) >= 8
                   and not a.get('accepted')), None)
    if failed is None:
        return None
    index = failed['candidate']
    shared = next((a for a in attempts if a.get('candidate') == index and a.get('seed')), None)
    if shared is None:
        return None
    base = folder / 'growth' / ('CANDIDATE_' + str(index))
    if failed.get('method') == 'EMBEDDED_EXACT_BOOLEAN':
        base = base / 'EMBEDDED_BOOLEAN'
    path = base / 'AFTER_REOPT.npz'
    if not path.exists():
        return None
    candidate = dict(np.load(path))
    final = states['P2']
    seed = shared['seed']
    root = np.asarray(seed['root_mm'], float)
    direction = np.asarray(seed['delta_mm'], float)
    direction /= max(np.linalg.norm(direction), 1e-15)
    axis = np.eye(3)[np.argmin(abs(direction))]
    axis = axis - direction * (axis @ direction)
    axis /= max(np.linalg.norm(axis), 1e-15)
    normal = np.cross(axis, direction)
    basis = np.c_[axis, direction]
    added = (candidate['F'] >= len(states['P1']['V'])).any(1)
    if 'face_operand' in candidate:
        added |= np.asarray(candidate['face_operand']) == 1
    vis = gallery007.vis
    fig = vis.plt.figure(figsize=(10, 4.2))
    ax = fig.add_subplot(121, projection='3d')
    section = fig.add_subplot(122)
    vis.show_mesh(ax, final['V'], final['F'], gallery007.COL['P2'], .33, len(final['F']))
    if added.any():
        vis.show_mesh(ax, candidate['V'], candidate['F'][added], gallery007.COL['added'],
                      .72, int(added.sum()))
    gallery007._equal3(ax, [final['V'], candidate['V']])
    ax.set_title('Final Body green; REJECTED proposal magenta', fontsize=8)
    curves = [gallery007._section(section, final['V'], final['F'], normal, root,
                                  basis, gallery007.COL['P2'], 'final Body'),
              gallery007._section(section, candidate['V'], candidate['F'], normal, root,
                                  basis, gallery007.COL['added'], 'rejected candidate', 'dashed')]
    gallery007._limits2(section, curves)
    section.set(xlabel='root section / mm', ylabel='growth direction / mm',
                title='Actual triangle section at observed seed')
    section.legend(fontsize=7)
    reason = '; '.join(failed.get('reasons', [])[:2])
    fig.suptitle('NOT FINAL · ' + reason, fontsize=8)
    fig.tight_layout(rect=(0, 0, 1, .88))
    output = folder / 'REJECTED_CANDIDATE.png'
    fig.savefig(output, dpi=115, bbox_inches='tight')
    vis.plt.close(fig)
    return output


def build():
    if not (T9 / 'PREDICTION_FREEZE.json').exists():
        raise ValueError('GALLERY_REQUIRES_FROZEN_PREDICTIONS')
    gallery008.T8 = T9
    gallery008.save = save
    root = T9 / 'gallery'
    root.mkdir(parents=True, exist_ok=True)
    links = []
    for index in INDEXES:
        item = b8.items()[index]
        folder = RUNS / item['group'] / item['configuration']
        if not (folder / 'GT_SHAPE.json').exists():
            raise ValueError('GT_SCORE_REQUIRED:' + str(folder))
        states = {name: dict(np.load(folder / (name + '.npz'))) for name in ('P0', 'P1', 'P2')}
        data = b8.load(item)
        rgb, selected = gallery007.render_rgb(folder, data, states)
        gt = gallery008.render_gt(folder)
        candidate = rejected_candidate_image(folder, states)
        result = json.loads((folder / 'RESULT.json').read_text())
        save(folder / 'REVIEW009.json', dict(RGB=[b8.asset(p) for p in rgb],
                                             GT=[b8.asset(p) for p in gt],
                                             selected_frames=selected, GT_read=True,
                                             rejected_candidate=b8.asset(candidate) if candidate else None,
                                             original_Blender_read=False,
                                             prediction_freeze_sha256=b8.sha(T9 / 'PREDICTION_FREEZE.json')))
        parts = ['<p><a href="index.html">全部配置</a></p>',
                 '<h1>' + gallery007.vis.esc(item['group'] + ' / ' + item['configuration']) + '</h1>',
                 '<p>' + gallery007.vis.esc(result['status']) +
                 '; 新增材料面 ' + str(result['added_material_face_N']) +
                 '; 全部长度单位 mm。GT 对齐仅评价形状，部署位姿未知。</p>']
        for path, label in [('RESULT.json', '结果'), ('GROWTH.json', '候选与拒绝'),
                            ('SEED_AUDIT.json', '局部种子'), ('EVALUATION.json', 'FIT/HOLDOUT'),
                            ('GT_SHAPE.json', 'GT 双向尺度固定指标')]:
            if (folder / path).exists():
                parts.append('<a href="' + gallery007.vis.relative(folder / path, root) + '">' + label + '</a> · ')
        for image in gt + rgb + ([candidate] if candidate else []):
            parts.append('<img loading="lazy" src="' + gallery007.vis.relative(image, root) + '">')
        name = f'{index:02d}.html'
        (root / name).write_text(gallery007.vis.page('009 ' + item['group'], ''.join(parts)), encoding='utf-8')
        links.append('<li><a href="' + name + '">' + gallery007.vis.esc(
            item['group'] + ' / ' + item['configuration']) + '</a></li>')
        print('GALLERY009', index, len(gt), len(rgb), flush=True)
    intro = '<p>六个物理息肉、七个配置。同名不同 Ring 条件不重复计入实体。GT 只在预测冻结后读取。每视频为三个真实 RGB 帧的 P0/最终投影，另有最终主体与 GT 六视角、真实截面。</p>'
    page = root / 'index.html'
    page.write_text(gallery007.vis.page('009 连通生长证据', intro + '<ul>' + ''.join(links) + '</ul>'), encoding='utf-8')
    return page


if __name__ == '__main__':
    print(build())
