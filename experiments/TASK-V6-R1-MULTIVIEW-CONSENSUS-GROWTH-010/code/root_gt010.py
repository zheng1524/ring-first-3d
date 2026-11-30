"""Post-freeze local stalk-root view; rendering has no selection role."""
from pathlib import Path
import json
import sys

import numpy as np

T10 = Path(__file__).resolve().parents[1]


def render(source_root):
    root = Path(source_root).resolve()
    t8 = root / 'experiments/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008'
    t7 = root / 'experiments/TASK-V6-R1-CONTOUR-SPARSE-HERO-GROWTH-007'
    for directory in (t8 / 'code', t7 / 'code'):
        sys.path.insert(0, str(directory))
    import gallery007
    import gallery008

    folder = T10 / 'runs/results/GP_Ip_12.0mm_closed_R10_single_refY/005'
    freeze = json.loads((T10 / 'PREDICTION_FREEZE.json').read_text())
    protected = {str(Path(record['path']).resolve()): record['sha256']
                 for record in freeze['files']}
    for name in ('P1.npz', 'P2.npz', 'candidate_2/MAPPING.json'):
        path = (folder / name).resolve()
        if gallery008.sha(path) != protected[str(path)]:
            raise ValueError('FROZEN_STALK_ROOT_INPUT_CHANGED:' + name)
    score = json.loads((folder / 'GT_SHAPE.json').read_text())
    if score['prediction_freeze_sha256'] != gallery008.sha(T10 / 'PREDICTION_FREEZE.json'):
        raise ValueError('GT_SCORE_FREEZE_IDENTITY_MISMATCH')
    export = folder / 'GT_ALIGNED.npz'
    if gallery008.sha(export) != score['gt_export']['sha256']:
        raise ValueError('GT_EXPORT_CHANGED')
    p2 = dict(np.load(folder / 'P2.npz'))
    mapping = json.loads((folder / 'candidate_2/MAPPING.json').read_text())
    gt = dict(np.load(export))
    new = p2['F'][np.asarray(mapping['new_material_face_ids'], dtype=int)]
    if not len(new):
        raise ValueError('NO_NEW_MATERIAL_STALK_FACES')
    vis = gallery007.vis
    transform = gallery007.rigid_vertices
    gt_v = np.asarray(gt['GT_V_mm'])
    gt_f = np.asarray(gt['GT_F_material'], dtype=int)
    fig = vis.plt.figure(figsize=(10, 8))
    for column, (label, matrix) in enumerate((
            ('Independent SE(3)', score['states']['P2']['T']),
            ('Fixed P0 SE(3)', score['states']['P0']['T']))):
        body_v = transform(p2['V'], np.asarray(matrix))
        center = body_v[np.unique(new)].mean(0)
        for row, (direction, elevation, azimuth) in enumerate((('X+', 0, 0), ('Y+', 0, 90))):
            ax = fig.add_subplot(2, 2, row * 2 + column + 1, projection='3d')
            vis.show_mesh(ax, gt_v, gt_f, '#777777', .25, len(gt_f))
            vis.show_mesh(ax, body_v, p2['F'], '#2f8c6d', .33, len(p2['F']))
            vis.show_mesh(ax, body_v, new, '#ef9d35', .92, len(new))
            gallery008.axes3(ax, center, 2.4, elevation, azimuth)
            ax.set_title(label + ' / ' + direction + ' / GT grey, P2 green, new sweep orange', fontsize=8)
    fig.suptitle('Ip12/005 frozen stalk-root vicinity · actual mm mesh · scale=1; deployment pose unknown', fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, .94))
    output = T10 / 'gallery/03_ROOT_GT_LOCAL.png'
    fig.savefig(output, dpi=140, bbox_inches='tight')
    vis.plt.close(fig)
    page = T10 / 'gallery/03.html'
    html = page.read_text()
    marker = '</html>'
    if marker not in html or '03_ROOT_GT_LOCAL.png' in html:
        raise ValueError('GALLERY_PAGE_UNEXPECTED_STATE')
    note = '<h2>冻结后柄根局部</h2><p>灰色为真实 GT；绿色为冻结 P2；橙色为本轮新增 sweep。独立与固定 P0 刚体配准分别展示，尺度均为 1，部署位姿未知。</p><img loading="lazy" src="03_ROOT_GT_LOCAL.png">'
    page.write_text(html.replace(marker, note + marker), encoding='utf-8')
    return output


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--source-root', required=True)
    print(render(parser.parse_args().source_root))
