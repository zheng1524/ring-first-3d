"""Mature six-panel display reused with method-specific native A backgrounds."""
import copy
import traceback
import numpy as np
from PIL import Image
from common import TASK,Path,read,save,sha,array_sha,foreground,score,f
from assets import Assets


def reference_cad(pair,target_pose,K):
    """Only for decorated display: B's own historical Ring, never A's Ring."""
    asset=Assets()
    frame=asset.graphs[pair['graph_id']]['frames'][pair['B_index']]
    C=np.asarray(frame['ring_local_c2w'])
    if C.shape!=(4,4):raise ValueError('B_RING_COORDINATES_NOT_VERIFIABLE')
    kind='R5' if '_R5_' in pair['B_video'] else 'R10'
    path=Path('/home/liu/ring_first_3d_workspace/runs/m2f5_unified/cad')/(kind+'.npz')
    ring=np.load(path);local=(ring['V']-C[:3,3])@C[:3,:3]
    # Geometry is attached to the B camera only as a shared display reference.
    # It never influences foreground prediction, solver or rank.
    world=local@target_pose[:3,:3].T+target_pose[:3,3]
    dest=TASK/'local_results/display_cad'/pair['pair_id']
    dest.mkdir(parents=True,exist_ok=True)
    out=dest/(array_sha(target_pose)[:12]+'.npz');np.savez_compressed(out,V=world,F=ring['F'])
    yy,xx=np.mgrid[:360,:640];uv=np.c_[xx.ravel(),yy.ravel()]
    rays=f.original.o3d.core.Tensor(f.original.vis.camera_rays(uv,K,target_pose).astype(np.float32))
    z=f.cad_scene(str(out)).cast_rays(rays)['t_hit'].numpy().reshape(360,640)
    return str(out),z,dict(source=str(path),source_sha256=sha(path),video=pair['B_video'],
                           historical_B_local_c2w=C,reference_in_B_camera_sha256=array_sha(local),
                           display_only=True,used_in_foreground_prediction=False,used_in_ranking=False)


def draw(pair,method,a,b,pred,metrics,output,assets):
    from matplotlib.figure import Figure
    evidence=dict(pair_id=pair['pair_id'],method=method,foreground_support_sha256=array_sha(pred['valid']),
                  foreground_RGBA_sha256=array_sha(pred['RGBA']),source_id=pair['source_id'])
    display_pred=dict(pred)
    hashes={};background=None
    try:
        ring,z,cad=reference_cad(pair,b['pose'],b['K']);display_target=dict(b,ring=ring)
        display_pred['known_CAD_z_mm']=z;evidence['CAD']=cad
    except Exception as e:
        display_target=dict(b,ring='NO_CAD');evidence['CAD_missing']=repr(e)
    try:
        folder=assets.background_folder(pair['source_id'])
        if 'CAD' in evidence:
            background=f.dense_background(a,display_target,display_pred,folder,hashes)
        else:
            from common import prior
            with prior.without_cad():background=f.dense_background(a,display_target,display_pred,folder,hashes)
        evidence['background']=background['stats']
        evidence['background_rgb_sha256']=array_sha(background['rgb'])
        evidence['background_support_sha256']=array_sha(background['valid'])
        evidence['background_status']='NATIVE_A_BACKGROUND_RENDERED_UNDER_THIS_METHOD_POSE'
    except Exception as e:
        from common import prior
        background=prior.empty_background();evidence['background_status']='MISSING_NATIVE_BACKGROUND'
        evidence['background_error']=repr(e);evidence['traceback']=traceback.format_exc()
    evidence['background_hashes']=hashes
    baseline=float(np.linalg.norm(b['pose'][:3,3]));angle=float(np.degrees(np.arccos(np.clip(b['pose'][2,2],-1,1))))
    text=f"{method} | {pair['group']} | {pair['A_video'].split('_')[-1]}/{pair['A_raw']} to {pair['B_video'].split('_')[-1]}/{pair['B_raw']} | baseline {baseline:.2f} mm, axis {angle:.2f} deg"
    notes='B Ring CAD = historical B reference, DISPLAY ONLY; foreground metrics/rank: NO CAD. '
    if background['stats']['displayed_background_pixels']:
        notes+='A native background independently projected by this method; B Mask clips display background only. '
    else:notes+='Native background unavailable/empty: gray unsupported areas retained. '
    notes+='GT not used; gray = no A support.'
    f.NOTES[pair['pair_id']]=notes
    original=Figure.savefig
    def save_decorated(fig,*args,**kwargs):
        fig._suptitle.set_text(text);fig._suptitle.set_fontsize(13)
        fig.axes[2].set_title('A to B: A triangles + own A background + display-only B Ring',fontsize=10)
        fig.axes[3].set_title('B / method projection 50% overlay, with own A background',fontsize=10)
        fig.texts[-1].set_text(notes);fig.texts[-1].set_fontsize(8)
        return original(fig,*args,**kwargs)
    Figure.savefig=save_decorated
    try:
        _,mae,common=score(pred,b)
        f.figure(pair['pair_id'],a,b,pred,metrics,mae,common,background,output)
    finally:Figure.savefig=original
    # Decoration did not mutate the ranked foreground.
    assert array_sha(pred['valid'])==evidence['foreground_support_sha256']
    assert array_sha(pred['RGBA'])==evidence['foreground_RGBA_sha256']
    evidence.update(figure=str(output.relative_to(TASK)),figure_sha256=sha(output),baseline_mm=baseline,optical_axis_deg=angle)
    return evidence


def main():
    maxima=read(TASK/'metrics/MAXIMA.json');assets=Assets()
    poses={r['pair_id']:r for r in read(TASK/'metrics/PAIR_POSES.json')}
    metrics={(r['pair_id'],r['method']):r for r in read(TASK/'metrics/PAIR_METRICS.json')}
    chosen={}
    for subset in ['overall','independent_B']:
        pair=maxima[subset]['maximum']
        if pair:chosen.setdefault(pair['pair_id'],dict(pair=pair,subsets=[]))['subsets'].append(subset)
    evidence=[]
    for pid,choice in chosen.items():
        pair=choice['pair'];a=assets.source(pair['source_id']);base=assets.target(pair)
        out=TASK/'figures/maxima'/pid;out.mkdir(parents=True,exist_ok=True)
        pictures=[]
        for method,filename in [('Ring_first','Ring-first.png'),('SIFT','SIFT.png')]:
            C=assets.ring_relative(pair) if method=='Ring_first' else np.asarray(poses[pid]['B_c2w_in_A_mm'])
            b=dict(base,pose=C);pred=foreground(a,b)
            stored=np.load(TASK/metrics[pid,method]['prediction_path'])
            assert np.array_equal(pred['RGBA'],stored['RGBA']) and np.array_equal(pred['valid'],stored['valid'])
            ev=draw(pair,method,a,b,pred,metrics[pid,method],out/filename,assets)
            ev['selected_subsets']=choice['subsets'];evidence.append(ev)
            pictures.append(Image.open(out/filename).convert('RGB'))
        w,h=pictures[0].size;both=Image.new('RGB',(2*w,h),'white')
        for i,p in enumerate(pictures):both.paste(p,(i*w,0))
        both.thumbnail((3000,1600));both.save(out/'side_by_side.png')
    save(TASK/'metrics/FIGURE_INDEX.json',evidence)
    print('FULL_SIX_PANEL_FIGURES',len(evidence),flush=True)

if __name__=='__main__':main()
