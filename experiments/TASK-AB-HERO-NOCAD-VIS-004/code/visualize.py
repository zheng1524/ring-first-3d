"""Display existing independent HERO geometries, including the measured ring region."""
from pathlib import Path
import importlib.util
import sys
import types
import html
import numpy as np
from PIL import Image
from matplotlib.figure import Figure

TASK = Path(__file__).resolve().parents[1]
PREVIOUS = TASK.parent / 'TASK-AB-RING-SIFT-PARITY-003'
sys.path.insert(0, str(PREVIOUS / 'code'))
from parity_common import read, save, sha, array_sha, OLD
from parity_assets import Assets, common, old_assets

spec = importlib.util.spec_from_file_location('legacy_registration004', OLD / 'code/registration.py')
legacy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(legacy)
METHODS = ['Ring_first', 'SIFT']
INPUTS = {}


def remember(path):
    INPUTS[str(path)] = sha(path)
    return path


def native_region(a, label):
    """Reuse the native grid and background depth-discontinuity rule for label 2."""
    meta = a['record']['meta']['source']
    for key in ['RGB_path', 'Mask_path']:
        remember(a['frame'][key])
    path = remember(meta['native_depth'])
    assert INPUTS[str(path)] == meta['native_sha256']
    native = np.load(path)
    rgb, labels, K = common.f.native_rgb_labels(a['rgb'], a['labels'], a['K'])
    np.testing.assert_allclose(K, native['K_index_native'], atol=1e-10, rtol=0)
    z = native['depth_mm']
    grid = types.FunctionType(common.f._clean_kernels.native_grid.__code__,
                              {'np': np, 'unproject': common.f.unproject}, 'native_grid')
    V, F, uv, _ = grid(z, (labels == label).astype(np.uint8), K, np.eye(4))
    vertex_z = z[uv[:, 1], uv[:, 0]]
    np.testing.assert_allclose(V[:, 2], vertex_z, atol=1e-10, rtol=0)
    projected = V @ K.T
    np.testing.assert_allclose(projected[:, :2] / projected[:, 2:], uv, atol=1e-9, rtol=0)
    threshold = read(remember(common.f.CLEANING_PROTOCOL))['thresholds']['native_depth_jump_mm']
    raw_faces = len(F)
    F = F[np.ptp(vertex_z[F], axis=1) <= threshold]
    C = rgb[uv[:, 1], uv[:, 0]] / 255.
    receipt = dict(label=label, native_path=str(path), native_sha256=sha(path),
                   vertices=len(V), raw_faces=raw_faces, faces=len(F),
                   removed_depth_jump_faces=raw_faces-len(F), depth_jump_mm=threshold,
                   vertices_sha256=array_sha(V), faces_sha256=array_sha(F), colors_sha256=array_sha(C),
                   vertex_depth_and_pixel_reprojection_verified=True,
                   status='DISPLAY_ONLY_NATIVE_HERO_REGION; NOT_TRUSTED_POLYP_OR_GT')
    return dict(V=V, F=F, C=C, receipt=receipt)


def combine(parts):
    offsets = np.cumsum([0] + [len(p['V']) for p in parts[:-1]])
    return dict(V=np.concatenate([p['V'] for p in parts]),
                F=np.concatenate([p['F'] + offset for p, offset in zip(parts, offsets)]),
                C=np.concatenate([p['C'] for p in parts]))


def render_mesh(mesh, b):
    with common.prior.without_cad():
        pred = common.f.original.render(mesh['V'], mesh['F'], mesh['C'], b['K'], b['pose'], np.eye(4), 'NO_CAD')
    assert not np.isfinite(pred['known_CAD_z_mm']).any()
    return pred


def ring_surface_figure(meshes, pair):
    from matplotlib import pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = plt.figure(figsize=(14, 7))
    vertices = [p['V'] for parts in meshes.values() for p in parts]
    lo, hi = legacy.cubic_bounds([np.concatenate(vertices)])
    for i, method in enumerate(METHODS):
        ax = fig.add_subplot(1, 2, i+1, projection='3d')
        for mesh in meshes[method]:
            faces = mesh['F']
            ax.add_collection3d(Poly3DCollection(mesh['V'][faces], facecolors=mesh['C'][faces].mean(1),
                                                edgecolors='none', linewidths=0, rasterized=True))
        ax.set(xlim=(lo[0], hi[0]), ylim=(lo[1], hi[1]), zlim=(lo[2], hi[2]),
               xlabel='A-local X (mm)', ylabel='A-local Y (mm)', zlabel='A-local Z (mm)',
               title=method + ' | own HERO polyp + reconstructed physical ring')
        ax.set_box_aspect([1, 1, 1]); ax.view_init(elev=22, azim=-65)
    fig.suptitle(pair['group'] + f" | A {pair['A_video'].rsplit('_',1)[1]}/{pair['A_raw']}")
    fig.text(.03, .035, 'Real A RGB on own HERO triangles; identical axes/view. Physical ring: native label 2, 0.5 mm depth-jump filter. No CAD / fitting / GT.', fontsize=9)
    path = TASK/'figures/maxima/HERO_physical_ring_3D.png'
    fig.savefig(path, dpi=150)
    # Additional close-up only: full-range geometry above is retained unmodified.
    all_vertices = np.concatenate(vertices)
    low, high = np.quantile(all_vertices, [.02, .98], axis=0)
    detail_lo, detail_hi = legacy.cubic_bounds([low[None], high[None]])
    for ax in fig.axes:
        ax.set(xlim=(detail_lo[0], detail_hi[0]), ylim=(detail_lo[1], detail_hi[1]), zlim=(detail_lo[2], detail_hi[2]))
    fig._suptitle.set_text(pair['group'] + ' | common close-up; full range in companion figure')
    fig.texts[-1].set_text('View crop only: shared 2-98% vertex bounds, expanded to cube. All meshes unchanged; full-range companion retains outliers. mm; no CAD / GT.')
    fig.savefig(TASK/'figures/maxima/HERO_physical_ring_3D_detail.png', dpi=150)
    save(TASK/'metrics/DETAIL_VIEW.json', dict(full_low_mm=lo, full_high_mm=hi,
         detail_low_mm=detail_lo, detail_high_mm=detail_hi, geometry_changed=False,
         vertices_outside_detail=int(((all_vertices<detail_lo)|(all_vertices>detail_hi)).any(1).sum()),
         total_vertices=len(all_vertices), rule='shared coordinatewise 2-98% bounds then cubic_bounds; view only'))
    plt.close(fig)
    return str(path.relative_to(TASK))


def draw_pair(assets, pairs):
    maximum = read(remember(PREVIOUS/'metrics/NO_CAD_MAXIMUM.json'))['maximum']
    pair = pairs[maximum['pair_id']]
    rows = {(r['pair_id'], r['method']): r for r in read(remember(PREVIOUS/'metrics/NO_CAD_SENSITIVITY.json'))}
    figures = []; meshes = {}; pictures = []; predictions = {}
    for method in METHODS:
        key = pair['source_id'] if method == 'Ring_first' else pair['hero_job_id']
        a = assets.source(key)
        C = assets.ring_relative(pair) if method == 'Ring_first' else np.asarray(pair['pose']['B_c2w_in_A_mm'])
        b = dict(assets.target(pair), pose=C, ring='NO_CAD')
        ring = native_region(a, 2); background = native_region(a, 0)
        assert len(ring['F']), 'NO_RECONSTRUCTED_RING_TRIANGLES'
        meshes[method] = [a, ring]
        scene = render_mesh(combine([a, ring, background]), b)
        pred = common.prior.project(a, b, cad=False)
        assert not np.isfinite(pred['known_CAD_z_mm']).any()
        predictions[method] = pred
        metrics, mae, intersection = common.score(pred, b)
        expected = rows[pair['pair_id'], method]
        for k, v in metrics.items():
            if k in expected: assert v == expected[k], (method, k, v, expected[k])
        neutral = common.f.original.neutral(scene['RGBA'])
        overlay = b['rgb'].astype(float)/255.
        valid = scene['valid']
        overlay[valid] = .5*overlay[valid] + .5*scene['RGBA'][valid, :3]/255.
        path = TASK/'figures/maxima'/(method+'.png')
        common.f.NOTES[pair['pair_id']] = 'No CAD.'
        original = Figure.savefig
        note = 'Scene: own HERO polyp + physical ring + tissue, A RGB only; no CAD. Metrics: polyp-only no-CAD projection; no GT.'
        def savefig(fig, *args, **kwargs):
            fig._suptitle.set_text(method + ' | ' + pair['group'] + f" | A {pair['A_raw']} to B {pair['B_raw']} | no CAD")
            fig._suptitle.set_fontsize(13)
            fig.axes[2].images[0].set_data(neutral)
            fig.axes[2].set_title('A to B: own HERO tissue + polyp + physical ring', fontsize=10)
            fig.axes[3].images[0].set_data(overlay)
            fig.axes[3].set_title('B / complete HERO scene 50% overlay', fontsize=10)
            fig.axes[4].set_title('Polyp-only no-CAD support (ring/tissue excluded)', fontsize=10)
            fig.axes[5].set_title('Polyp-only RGB MAE on common pixels', fontsize=10)
            fig.texts[-1].set_text(note); fig.texts[-1].set_fontsize(8)
            return original(fig, *args, **kwargs)
        Figure.savefig = savefig
        try:
            scale = common.f.figure(pair['pair_id'], a, b, pred, metrics, mae, intersection,
                                    common.prior.empty_background(), path)
        finally: Figure.savefig = original
        with Image.open(path) as im: pictures.append(im.convert('RGB'))
        np.savez_compressed(TASK/'provenance'/(method+'_physical_ring.npz'), V=ring['V'], F=ring['F'], C=ring['C'])
        # Small witnesses for the actual scene and the unaltered metric support.
        np.savez_compressed(TASK/'provenance'/(method+'_render.npz'), scene_RGBA=scene['RGBA'],
                            scene_valid=scene['valid'], polyp_RGBA=pred['RGBA'], polyp_valid=pred['valid'])
        figures.append(dict(method=method, pair_id=pair['pair_id'], source_key=key, figure=str(path.relative_to(TASK)),
                            ring=ring['receipt'], background=background['receipt'], metrics=metrics,
                            scene_pixels=int(valid.sum()), scene_RGBA_sha256=array_sha(scene['RGBA']),
                            no_CAD_hits=True, exact_003_noCAD_metrics=True, scale_5mm_pixels=scale,
                            scene_uses_B_mask=False, scene_uses_B_RGB=False, GT_used=False))
        print('PHYSICAL_RING', method, ring['receipt'], flush=True)
    from difference import compare
    diff = compare(predictions[METHODS[0]]['RGBA'], predictions[METHODS[1]]['RGBA'])
    assert diff['D_image'] == maximum['D_image']
    w, h = pictures[0].size
    both = Image.new('RGB', (2*w, h), 'white')
    for i, im in enumerate(pictures): both.paste(im, (i*w, 0))
    both.thumbnail((3000, 1600)); both.save(TASK/'figures/maxima/side_by_side.png')
    surface = ring_surface_figure(meshes, pair)
    save(TASK/'metrics/PAIR_FIGURES.json', dict(figures=figures, surface_figure=surface, polyp_difference=diff))
    return figures


def draw_registration(assets, pairs):
    contexts = read(remember(PREVIOUS/'provenance/REGISTRATION_CONTEXTS.json'))
    frozen = {r['group']: r for r in read(remember(PREVIOUS/'metrics/REGISTRATION_FIGURES.json'))}
    outputs = []
    for ctx in contexts:
        old = frozen[ctx['group']]; pair = pairs[ctx['pair_id']]
        graph = assets.graphs[pair['graph_id']]
        mapping = {(f['video'], int(f['raw_frame'])): i for i, f in enumerate(graph['frames'])}
        HA = np.linalg.inv(np.asarray(ctx['anchor_common_pose']))
        Hnative = np.linalg.inv(np.asarray(ctx['anchor_ring_local_pose']))
        clouds = {m: [] for m in METHODS}; sections = {m: [] for m in METHODS}
        rings = {m: [] for m in METHODS}; bounds = []; receipts = []
        for row in old['source_audit']:
            if row['status'] != 'PAIRED_SOURCE_INDEPENDENT_GEOMETRIES': continue
            source = assets.all_sources[row['source_id']]
            ring_source = assets.source(row['source_id'])
            result = read(remember(PREVIOUS/'local_results/hero'/row['job_id']/'RESULT.json'))
            for p, h in result['output_hashes'].items(): assert sha(remember(p)) == h
            evidence = np.load(result['evidence_path'])
            F = evidence['F'][evidence['state'] == 0]
            ids, inverse = np.unique(F, return_inverse=True)
            Ccommon = np.asarray(graph['frames'][mapping[source['case'], int(source['target'])]]['ring_common_c2w'])
            native = np.load(result['native_path'])
            Cnative = native['c2w'][int(native['reference'])]
            sift_source = dict(ring_source, record=dict(meta=dict(source=dict(native_depth=result['native_path'], native_sha256=sha(result['native_path'])))))
            vi = ctx['videos'].index(row['video'])
            for method, a, V, faces, H in [
                ('Ring_first', ring_source, legacy.place(ring_source['V'], HA@Ccommon), ring_source['F'], HA@Ccommon),
                ('SIFT', sift_source, legacy.place(evidence['V'][ids], Hnative), inverse.reshape(-1, 3), Hnative@Cnative)]:
                assert array_sha(V) == row['geometry'][method]['vertices_sha256']
                assert array_sha(faces) == row['geometry'][method]['faces_sha256']
                region = native_region(a, 2)
                RV = legacy.place(region['V'], H)
                pick = np.unique(np.linspace(0, len(V)-1, min(2000, len(V)), dtype=int))
                clouds[method].append((vi, V[pick]))
                sections[method].append((vi, legacy.section_segments(V, faces, ctx['section_y_mm'])))
                sections[method].append((vi, legacy.section_segments(RV, region['F'], ctx['section_y_mm'])))
                pick_ring = np.unique(np.linspace(0, len(RV)-1, min(2000, len(RV)), dtype=int)) if len(RV) else []
                rings[method].append((RV[pick_ring], region['C'][pick_ring]))
                bounds.extend([V.min(0)[None], V.max(0)[None]])
                if len(RV): bounds.extend([RV.min(0)[None], RV.max(0)[None]])
                receipts.append(dict(source_id=row['source_id'], method=method, native_region=region['receipt'],
                                     transformed_ring_vertices_sha256=array_sha(RV), polyp_exact_003=True))
        cameras = {'Ring_first': np.array([HA@np.asarray(graph['frames'][i]['ring_common_c2w']) for i in [pair['A_index'], pair['B_index']]]),
                   'SIFT': np.asarray(ctx['scaled_sift_A_local'])[[pair['A_index'], pair['B_index']]]}
        for cams in cameras.values(): bounds.append(cams[:, :3, 3])
        lo, hi = legacy.cubic_bounds(bounds)
        bundle = dict(clouds=clouds, sections=sections, cameras=cameras, rings={m: [] for m in METHODS},
                      bounds_low_mm=lo, bounds_high_mm=hi, section_y_mm=ctx['section_y_mm'], videos=ctx['videos'],
                      source_counts=old['source_counts'], scale_mm_per_unit=ctx['scale_mm_per_unit'], status='COMPLETE_SHARED_TWO_VIDEO_SURFACES')
        original = Figure.savefig
        def savefig(fig, *args, **kwargs):
            for ax, method in zip([fig.axes[0], fig.axes[2]], METHODS):
                for V, C in rings[method]:
                    ax.scatter(V[:, 0], V[:, 1], V[:, 2], c=C, s=1, alpha=.8, depthshade=False, rasterized=True)
                ax.set_title(method+' | own HERO polyp + physical ring', fontsize=12)
            fig.texts[-2].set_text('Same source identities; independent HERO. Dark ring points: actual native HERO label-2 depths + source RGB, NOT CAD. No ICP.')
            fig.texts[-1].set_text('3D: up to 2,000 points/source/region; sections: all trusted polyp + depth-filtered ring triangles. Units mm; no GT / independent accuracy.')
            return original(fig, *args, **kwargs)
        Figure.savefig = savefig
        path = TASK/'figures/registration'/(ctx['group']+'.png')
        try: display = legacy.figure(ctx['rank'], pair, bundle, path)
        finally: Figure.savefig = original
        outputs.append(dict(group=ctx['group'], figure=str(path.relative_to(TASK)), source_counts=old['source_counts'],
                            original_status=old['status'], original_source_audit=old['source_audit'],
                            physical_ring_sources=receipts, CAD_geometry_count=0, display=display))
        print('REGISTRATION_PHYSICAL_RING', ctx['group'], len(receipts), flush=True)
    save(TASK/'metrics/REGISTRATION_FIGURES.json', outputs)
    return outputs


def main():
    for p in ['figures/maxima', 'figures/registration', 'metrics', 'provenance']: (TASK/p).mkdir(parents=True, exist_ok=True)
    for p in (PREVIOUS/'code').glob('*.py'): remember(p)
    for p in [Path(__file__), Path(legacy.__file__), Path(common.f.__file__)]: remember(p)
    pairs = {p['pair_id']: p for p in read(remember(PREVIOUS/'provenance/PAIRS.json'))}
    assets = Assets(); assets.bind_pairs(list(pairs.values()))
    old_assets.TASK = TASK  # Any legacy interface caches must stay in this task.
    figures = draw_pair(assets, pairs)
    registrations = draw_registration(assets, pairs)
    for p, h in INPUTS.items(): assert sha(p) == h, ('INPUT_DRIFT', p)
    images = sorted(TASK.glob('figures/**/*.png'))
    for p in images:
        with Image.open(p) as im: im.verify()
    save(TASK/'provenance/INPUT_HASHES.json', INPUTS)
    save(TASK/'metrics/VERIFICATION.json', dict(status='PASS', figures=len(images), inputs_unchanged=len(INPUTS),
         physical_ring_source_method_records=sum(len(x['physical_ring_sources']) for x in registrations),
         no_CAD_geometry_or_hits=True, native_ring_depth_reprojection=True, noCAD_polyp_metrics_exact=True,
         registration_polyp_geometry_exact=True, no_new_inference=True,
         image_hashes={str(p.relative_to(TASK)): sha(p) for p in images}))
    links = ''.join(f'<h2>{html.escape(str(p.relative_to(TASK)))}</h2><a href="{p.relative_to(TASK)}"><img style="max-width:100%" src="{p.relative_to(TASK)}"></a>' for p in images)
    (TASK/'index.html').write_text('<!doctype html><meta charset="utf-8"><title>HERO 实体圆环重建 · 无 CAD</title><body style="max-width:1500px;margin:30px auto;font-family:sans-serif"><h1>两条路线各自 HERO 恢复的实体圆环</h1><p>Ring-first：冻结主线深度；SIFT：003 独立 HERO 深度。圆环使用原生 label=2 深度与真实源图颜色，不使用 CAD。三维轴单位 mm；无 GT。</p><p>六联图上排及叠加图是组织+息肉+圆环完整场景；支持图与误差仍是息肉单独的无 CAD 评价。已有相机尺度和主线清理条件未改变。</p><a href="TECHNICAL_REPORT.md">技术报告</a>'+links+'</body>')
    print('VERIFIED', len(images), 'figures', len(INPUTS), 'input hashes', flush=True)


if __name__ == '__main__': main()
