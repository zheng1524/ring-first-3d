"""Actual author meshes vs full ellipsoids implied by the frozen volume formulas.

Full ellipsoid axis lengths are D,D,H. All GT display alignment is translation only.
The all-group HTML/PDF/PNGs contain local geometry and are deliberately not published.
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re

import numpy as np

ROOT=Path(__file__).resolve().parent
CASES=['GP_Ip_2.9mm_closed_R10_single_refY','GP_Ip_12.0mm_closed_R10_single_refY',
       'GP_Is_4.8mm_closed_R5_single_refY','GP_Is_18.0mm_closed_R5_single_refY',
       'GP_Is_6.5mm_closed_R10_single_refY','GP_IIa_14.0mm_closed_R5_single_refY']

def ellipsoid_mesh(diameter,height,n_theta=80,n_phi=40):
    if not (math.isfinite(diameter) and math.isfinite(height) and diameter>0 and height>0):
        raise ValueError('Ellipsoid axes must be finite positive lengths')
    theta=np.arange(n_theta)*2*np.pi/n_theta
    phi=np.arange(1,n_phi)*np.pi/n_phi
    vertices=[[0,0,height]]
    for p in phi:
        vertices.extend(np.column_stack([diameter/2*np.sin(p)*np.cos(theta),diameter/2*np.sin(p)*np.sin(theta),np.full(n_theta,height/2*(1+np.cos(p)))]).tolist())
    vertices.append([0,0,0]);south=len(vertices)-1;faces=[]
    for j in range(n_theta):faces.append([0,1+j,1+(j+1)%n_theta])
    for k in range(n_phi-2):
        a=1+k*n_theta;b=a+n_theta
        for j in range(n_theta):
            q=(j+1)%n_theta;faces.extend([[a+j,b+j,b+q],[a+j,b+q,a+q]])
    last=1+(n_phi-2)*n_theta
    for j in range(n_theta):faces.append([south,last+(j+1)%n_theta,last+j])
    return np.asarray(vertices,float),np.asarray(faces,np.int32)

def display_translation(vertices):
    v=np.asarray(vertices,float)
    offset=np.array([(v[:,0].min()+v[:,0].max())/2,(v[:,1].min()+v[:,1].max())/2,v[:,2].min()])
    return v-offset,offset

def select_height(row,method):
    return float(row['D_mm'])/2 if method=='D_only' else float(row['H_HERO_mm'] if method=='HERO' else row['H_GT_mm'])

def load_data():
    rows=list(csv.DictReader((ROOT/'results/GROUP_RESULTS.csv').open()))
    roots=json.loads((ROOT/'inputs/local_roots.json').read_text())['blend_roots']
    candidates={(x['root_id'],x['relative_path']):x for x in json.loads((ROOT/'inputs/blender_measurements.json').read_text())}
    geometries={};checks=[]
    for row in rows:
        design=row['design_id']
        if design not in geometries:
            blend=Path(roots[row['root_id']])/row['blend_relative_path']
            assert hashlib.sha256(blend.read_bytes()).hexdigest()==row['blend_sha256']
            meta=candidates[row['root_id'],row['blend_relative_path']]['mesh_objects'][0]
            data=np.load(meta['local_cache_path']);v=data['vertices_mm'];f=data['faces']
            digest=hashlib.sha256(v.astype('<f8').tobytes()+f.astype('<i4').tobytes()).hexdigest()
            assert digest==row['mesh_sha256']
            shown,offset=display_translation(v)
            np.testing.assert_allclose(np.ptp(shown,axis=0),np.ptp(v,axis=0),atol=1e-12)
            geometries[design]=dict(vertices=shown,faces=f,offset=offset,mesh_sha256=digest)
        for method in ['D_only','HERO','GT_height']:
            h=select_height(row,method);d=float(row['D_mm']);target=float(row['V_'+method])
            analytical=np.pi*d*d*h/6
            assert np.isclose(analytical,target,rtol=1e-12,equal_nan=True)
            checks.append(dict(group=row['group'],design_id=design,method=method,D_axis_mm=d,H_axis_mm=h,
                analytic_ellipsoid_volume_mm3=analytical,frozen_volume_mm3=target,
                GT_volume_status=row['volume_status'],display_translation_mm=geometries[design]['offset'].tolist(),
                GT_mesh_sha256=row['mesh_sha256'],available=math.isfinite(h)))
    return rows,geometries,checks

def short_name(row):
    match=re.fullmatch(r'GP_(.+)_([\d.]+)mm_closed_(R\d+)_single_refY',row['display_group'])
    return f'{match[1]} {match[2]} / {match[3]}'

def _limits(row,vertices):
    d=float(row['D_mm']);h=float(row['H_HERO_mm']);hg=float(row['H_GT_mm'])
    length=max(float(np.ptp(vertices,axis=0).max()),d,h if math.isfinite(h) else 0,hg)*1.15
    zc=max(h if math.isfinite(h) else 0,hg)/2
    return length,zc

def _shade(v,f,base):
    from matplotlib.colors import to_rgb
    t=v[f];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);n/=np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-16)
    light=np.array([-.5,-.7,1.]);light/=np.linalg.norm(light)
    strength=.55+.45*np.maximum(0,n@light)
    return strength[:,None]*np.array(to_rgb(base))

def _draw3d(ax,row,geometry,mode):
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    v=geometry['vertices'];f=geometry['faces'];d=float(row['D_mm']);h=float(row['H_HERO_mm'])
    length,zc=_limits(row,v)
    if mode in ['GT','overlay']:
        ax.add_collection3d(Poly3DCollection(v[f],facecolors=_shade(v,f,'#aab5be'),edgecolors='none',alpha=1 if mode=='GT' else .25,rasterized=True))
    if mode in ['prediction','overlay'] and math.isfinite(h):
        ev,ef=ellipsoid_mesh(d,h)
        if mode=='prediction':ax.add_collection3d(Poly3DCollection(ev[ef],facecolors=_shade(ev,ef,'#20a5ae'),edgecolors='none',rasterized=True))
        else:
            u=np.linspace(0,2*np.pi,33);p=np.linspace(0,np.pi,21)
            x=d/2*np.outer(np.cos(u),np.sin(p));y=d/2*np.outer(np.sin(u),np.sin(p));z=np.ones((len(u),1))*h/2*(1+np.cos(p))
            ax.plot_wireframe(x,y,z,color='#00858f',linewidth=.6,alpha=.85)
    if mode!='GT' and not math.isfinite(h):ax.text2D(.5,.5,'NO FROZEN HERO HEIGHT',transform=ax.transAxes,ha='center',color='#b54f32')
    ax.set_xlim(-length/2,length/2);ax.set_ylim(-length/2,length/2);ax.set_zlim(zc-length/2,zc+length/2)
    ax.set_box_aspect([1,1,1]);ax.set_proj_type('ortho');ax.view_init(elev=20,azim=-65)
    ax.set_xlabel('X (mm)',labelpad=-1);ax.set_ylabel('Y (mm)',labelpad=-1);ax.set_zlabel('Z (mm)',labelpad=-1)
    ax.tick_params(labelsize=7,pad=0)
    from matplotlib.ticker import MaxNLocator
    for axis in [ax.xaxis,ax.yaxis,ax.zaxis]:axis.set_major_locator(MaxNLocator(3))

def _profile(ax,row,geometry,mode='overlay'):
    from matplotlib.collections import PolyCollection
    v=geometry['vertices'];f=geometry['faces'];d=float(row['D_mm']);h=float(row['H_HERO_mm'])
    length,zc=_limits(row,v)
    if mode in ['GT','overlay']:
        ax.add_collection(PolyCollection(v[f][:,:,[0,2]],facecolors='#aab5be',edgecolors='none',alpha=.85,rasterized=True))
    if mode in ['prediction','overlay'] and math.isfinite(h):
        t=np.linspace(0,2*np.pi,401);x=d/2*np.cos(t);z=h/2+h/2*np.sin(t)
        ax.fill(x,z,color='#20a5ae',alpha=.16 if mode=='overlay' else .65)
        ax.plot(x,z,color='#00858f',lw=1.6)
    if mode!='GT' and not math.isfinite(h):ax.text(.5,.5,'HERO: NOT EVALUABLE',transform=ax.transAxes,ha='center',fontsize=9)
    ax.set_xlim(-length/2,length/2);ax.set_ylim(zc-length/2,zc+length/2);ax.set_aspect('equal');ax.axhline(0,color='#a36c31',ls='--',lw=.7)
    ax.set_xlabel('X (mm)');ax.set_ylabel('Z (mm)');ax.grid(alpha=.15);ax.spines[['top','right']].set_visible(False)

def static_figures(rows,geometries,local):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    local.mkdir(parents=True,exist_ok=True);(local/'groups').mkdir(exist_ok=True)
    selected=ROOT/'figures/ellipsoids';selected.mkdir(parents=True,exist_ok=True)
    with PdfPages(local/'ALL_39_GROUPS.pdf') as pdf:
        for row in rows:
            fig=plt.figure(figsize=(12,7.7));geometry=geometries[row['design_id']]
            axes=[]
            for col,mode in enumerate(['GT','prediction','overlay']):
                ax=fig.add_subplot(2,3,col+1,projection='3d');_draw3d(ax,row,geometry,mode)
                ax.set_title(['Original Blender GT','Predicted ellipsoid: D + HERO','Display overlay'][col],fontsize=11)
                ax=fig.add_subplot(2,3,col+4);_profile(ax,row,geometry,mode);axes.append(ax)
            vg=float(row['V_GT_mm3']);vp=float(row['V_HERO']);err=float(row['V_HERO_error_pct'])
            gt_label=f'{vg:.2f} mm³' if math.isfinite(vg) else 'NOT_EVALUABLE (nonmanifold)'
            pred_label=f'{vp:.2f} mm³' if math.isfinite(vp) else 'NOT_EVALUABLE (no HERO)'
            error_label=f'{err:+.1f}%' if math.isfinite(err) else 'NOT_EVALUABLE'
            status=f'GT V={gt_label} | predicted V={pred_label} | relative error={error_label}'
            fig.suptitle(short_name(row)+'\n'+status,fontsize=14)
            fig.text(.5,.04,f'D={float(row["D_mm"]):.3f} mm | H_HERO={float(row["H_HERO_mm"]):.3f} mm | H_GT={float(row["H_GT_mm"]):.3f} mm | {row["hero_status"]}',ha='center',fontsize=9)
            fig.text(.5,.015,'Grey: unmodified author mesh. Teal: full ellipsoid D × D × H. Translation only; GT deployment pose unknown.',ha='center',fontsize=9)
            fig.subplots_adjust(top=.84,bottom=.11,hspace=.16,wspace=.23)
            name=row['group']+'.png';fig.savefig(local/'groups'/name,dpi=135)
            pdf.savefig(fig,dpi=135)
            if row['group']==CASES[1]:fig.savefig(selected/'IP12_R10_DETAIL.png',dpi=165)
            plt.close(fig)
            print('FIGURE',row['group'],flush=True)
    lookup={r['group']:r for r in rows}
    fig=plt.figure(figsize=(11,19))
    for k,group in enumerate(CASES):
        row=lookup[group];geo=geometries[row['design_id']]
        for col,mode in enumerate(['GT','prediction']):
            ax=fig.add_subplot(6,3,k*3+col+1,projection='3d');_draw3d(ax,row,geo,mode)
            vol=float(row['V_GT_mm3' if mode=='GT' else 'V_HERO'])
            ax.set_title(('Blender' if mode=='GT' else 'D + HERO')+f' | V={vol:.2f} mm³',fontsize=10)
        ax=fig.add_subplot(6,3,k*3+3);_profile(ax,row,geo)
        ax.set_title(short_name(row)+f'\nVolume error {float(row["V_HERO_error_pct"]):+.1f}%',fontsize=10)
    fig.suptitle('Predicted volume ellipsoid vs original Blender geometry\nGrey = author mesh; teal = D + HERO ellipsoid; right = XZ projection',fontsize=15,y=.99)
    fig.text(.5,.008,'Full axes D,D,H. Same mm scale within each case; ranges vary between cases. Translation only; GT pose unknown.\nAll six HERO heights retain the frozen WEAK_BASE_DIAGNOSTIC status.',ha='center',fontsize=9)
    fig.subplots_adjust(top=.95,bottom=.04,hspace=.4,wspace=.25)
    fig.savefig(selected/'SIX_CASE_COMPARISON.png',dpi=160);plt.close(fig)

def interactive(rows,geometries,local,plotly_js):
    compact=[]
    for r in rows:
        entry={k:r[k] for k in ['group','display_group','design_id','hero_status','volume_status','primary_common_pair']}
        for key in ['D_mm','H_HERO_mm','H_GT_mm','V_GT_mm3','V_D_only','V_HERO','V_GT_height']:
            value=float(r[key]);entry[key]=value if math.isfinite(value) else None
        compact.append(entry)
    geometry_data={k:dict(vertices=v['vertices'].tolist(),faces=v['faces'].tolist()) for k,v in geometries.items()}
    payload=json.dumps(dict(rows=compact,geometries=geometry_data),ensure_ascii=False,separators=(',',':'))
    template=(ROOT/'ellipsoid_viewer.template.html').read_text()
    html=template.replace('/*PLOTLY_LIBRARY*/',plotly_js.read_text()).replace('/*AUDIT_PAYLOAD*/',payload)
    (local/'ELLIPSOID_VIEWER.html').write_text(html,encoding='utf-8')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--local-output',type=Path,default=ROOT/'local_visualizations')
    ap.add_argument('--plotly-js',type=Path,default=Path('/home/liu/tmp/blender39_visual_deps/plotly/package_data/plotly.min.js'))
    ap.add_argument('--html-only',action='store_true');args=ap.parse_args()
    rows,geometries,checks=load_data();args.local_output.mkdir(parents=True,exist_ok=True)
    if not args.html_only:static_figures(rows,geometries,args.local_output)
    interactive(rows,geometries,args.local_output,args.plotly_js)
    from collect_inputs import write_csv
    write_csv(ROOT/'results/ELLIPSOID_VOLUME_CHECKS.csv',checks)
    manifest=dict(n_groups=len(rows),n_designs=len(geometries),source_blend_hashes_verified=len(geometries),n_available_HERO=sum(math.isfinite(select_height(r,'HERO')) for r in rows),
        full_axis_lengths='D,D,H',analytic_volume='pi*D*D*H/6',D_only_height='D/2',GT_height_role='diagnostic substitution only',
        display_alignment='subtract GT bounding-box XY midpoint and Z minimum; no rotation, scaling, fitting or topology change',
        selected_cases=CASES,selection='two fixed small/large examples from each morphology; all 39 supplied locally',
        local_output=str(args.local_output),source_table_sha256=hashlib.sha256((ROOT/'results/GROUP_RESULTS.csv').read_bytes()).hexdigest(),
        geometry_publication='all-group interactive mesh data retained locally; selected PNG only committed',
        surface_area_warning='ellipsoid surface is a volume-model visualization, not the calibrated area-regression prediction')
    (ROOT/'results/ELLIPSOID_VISUALIZATION.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(manifest,ensure_ascii=False))

if __name__=='__main__':main()
