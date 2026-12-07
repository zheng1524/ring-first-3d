"""Original six-panel layout; method-owned native background and fixed CAD."""
import numpy as np
from PIL import Image
from matplotlib.figure import Figure
from parity_common import TASK,read,save,sha,array_sha
from parity_assets import Assets,common

def main():
    pairs={r['pair_id']:r for r in read(TASK/'provenance/PAIRS.json')};maxima=read(TASK/'metrics/MAXIMA.json')
    chosen={maxima[k]['maximum']['pair_id'] for k in ['overall','independent_B'] if maxima[k]['maximum']}
    rows={(r['pair_id'],r['method']):r for r in read(TASK/'metrics/PAIR_METRICS.json')}
    assets=Assets();assets.bind_pairs(list(pairs.values()));index=[]
    for pid in sorted(chosen):
        pair=pairs[pid];pictures=[]
        for method,name in [('Ring_first','Ring-first.png'),('SIFT','SIFT.png')]:
            row=rows[pid,method];a=assets.source(row['source_key']);C=assets.ring_relative(pair) if method=='Ring_first' else np.asarray(pair['pose']['B_c2w_in_A_mm'])
            cad,receipt=assets.fixed_cad(pid);b=dict(assets.target(pair),pose=C,ring=cad)
            pred=common.prior.project(a,b,cad=True);stored=np.load(TASK/row['prediction_path']);assert np.array_equal(pred['RGBA'],stored['RGBA'])
            native=a['record']['meta']['source'];hashes={};error=None
            try:background=common.f.dense_background(a,b,pred,assets.background_folder(row['source_key']),hashes)
            except Exception as ex:background=common.prior.empty_background();error=repr(ex)
            title=f"{method} | {pair['group']} | {pair['A_video'].rsplit('_',1)[1]}/{pair['A_raw']} to {pair['B_video'].rsplit('_',1)[1]}/{pair['B_raw']} | baseline {row['baseline_mm']:.2f} mm, axis {row['optical_axis_deg']:.2f} deg"
            own='Frozen mainline Ring HERO' if method=='Ring_first' else 'NEW SIFT-camera HERO'
            note=own+' foreground AND native background; original CAD visibility; shared fixed world CAD, no B-pose attachment. GT unused; gray = no support.'
            common.f.NOTES[pid]=note;original=Figure.savefig
            def savefig(fig,*args,**kwargs):
                fig._suptitle.set_text(title);fig._suptitle.set_fontsize(13)
                fig.axes[2].set_title('Own HERO triangles + own native background + fixed CAD',fontsize=10)
                fig.texts[-1].set_text(note+' B Mask clips display background only.');fig.texts[-1].set_fontsize(8)
                return original(fig,*args,**kwargs)
            Figure.savefig=savefig
            out=TASK/'figures/maxima'/pid/name
            try:
                _,mae,intersection=common.score(pred,b);scale=common.f.figure(pid,a,b,pred,row,mae,intersection,background,out)
            finally:Figure.savefig=original
            pictures.append(Image.open(out).convert('RGB'))
            index.append(dict(pair_id=pid,method=method,figure=str(out.relative_to(TASK)),figure_sha256=sha(out),
                foreground_RGBA_sha256=array_sha(pred['RGBA']),foreground_support_sha256=array_sha(pred['valid']),
                native_depth=native['native_depth'],native_depth_sha256=native['native_sha256'],background=background['stats'],
                background_error=error,CAD=receipt,scale_5mm_pixels=scale,source_key=row['source_key']))
        w,h=pictures[0].size;both=Image.new('RGB',(2*w,h),'white')
        for i,picture in enumerate(pictures):both.paste(picture,(i*w,0))
        both.thumbnail((3000,1600));both.save(TASK/'figures/maxima'/pid/'side_by_side.png')
    save(TASK/'metrics/FIGURE_INDEX.json',index);print('OWN_DEPTH_SIX_PANEL',len(index),flush=True)

if __name__=='__main__':main()
