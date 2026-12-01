"""Recheck basal orientation on the archived TASK-019 outputs; prediction remains fixed."""
import argparse, csv, json, hashlib
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from scipy import ndimage
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D
from PIL import Image, ImageDraw
import vtk
from vtk.util.numpy_support import vtk_to_numpy, numpy_to_vtk

def getmesh(path):
    r=vtk.vtkPLYReader();r.SetFileName(str(path));r.Update();m=r.GetOutput()
    if m.GetNumberOfPoints()==0: raise IOError(path)
    return vtk_to_numpy(m.GetPoints().GetData()).astype(float), vtk_to_numpy(m.GetPolys().GetData()).reshape(-1,4)[:,1:].copy(), m

def geom(v,f):
    tri=v[f]; norm=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]); length=np.linalg.norm(norm,axis=1)
    return norm/np.maximum(length[:,None],1e-12),length*.5,tri.mean(1)

def angle(a,b):
    return float(np.rad2deg(np.arccos(np.clip(a@b,-1,1))))

def transform(v,T):
    return v@T[:3,:3].T + T[:3,3]

def plane_patch(v,f):
    n,area,c=geom(v,f)
    # Discover the largest group by normal and offset, then verify planarity and one-sided support.
    groups,inv=np.unique(np.round(np.c_[n,(n*c).sum(1)],3),axis=0,return_inverse=True)
    pos=int(np.argmax(np.bincount(inv,weights=area))); idx=inv==pos
    if area[idx].sum()/area.sum()<.01 or idx.sum()<3: return None
    outward=np.average(n[idx],axis=0,weights=area[idx]);outward/=np.linalg.norm(outward)
    center=np.average(c[idx],weights=area[idx],axis=0)
    offset=(v-center)@(-outward)
    if offset.min() < -1e-4 or np.max(abs(offset[f[idx]]))>1e-4: return None
    return -outward,center,idx,area[idx].sum()

def draw_silhouette(ax,v,f,color,ls,lw,box):
    xlo,xhi,ylo,yhi=box;scale=850/max(xhi-xlo,yhi-ylo)
    W,H=int(np.ceil((xhi-xlo)*scale))+6,int(np.ceil((yhi-ylo)*scale))+6
    points=np.rint((v-[xlo,ylo])*scale+2).astype(int)
    img=Image.new('L',(W,H));draw=ImageDraw.Draw(img)
    for t in points[f]: draw.polygon([tuple(x) for x in t],fill=1)
    mask=ndimage.binary_fill_holes(np.asarray(img))
    ax.contour((np.arange(W)-2)/scale+xlo,(np.arange(H)-2)/scale+ylo,mask.astype(float),levels=[.5],colors=[color],linewidths=[lw],linestyles=[ls])

def main(root,out):
    out.mkdir(parents=True,exist_ok=True)
    cjk=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    if cjk.exists():
        font_manager.fontManager.addfont(str(cjk));plt.rcParams['font.family']=font_manager.FontProperties(fname=str(cjk)).get_name()
    plt.rcParams['axes.unicode_minus']=False
    cases=['IIa45_R10','Is48_R5','Ip20_R10_005','Ip103_R5']; names=['IIa 4.5 mm','Is 4.8 mm','Ip 20.0 mm / 005']
    pred='#176b81';gt='#a45a27';fig,axes=plt.subplots(3,2,figsize=(8.8,11.5))
    transforms={};rows=[]
    for i,case in enumerate(cases):
        d=root/'run'/case; raw=json.loads((d/'evaluation/GT.json').read_text());plane=np.array(json.loads((d/'prediction/BASE.json').read_text())['plane'])
        b,bf,_=getmesh(d/'delivery/body_only.ply'); old,f,poly=getmesh(d/'delivery/gt_aligned.ply')
        T=np.array(raw['common_pred_to_GT']);v=transform(old,T);patch=plane_patch(v,f)
        if patch is None:
            rows.append({'case':case,'status':'no_clear_planar_GT_support'}); continue
        n,ctr,gcap,garea=patch;pn=plane[:3];pn=pn/np.linalg.norm(pn)
        _,ba,bc=geom(b,bf);bcap=np.max(np.abs(b[bf]@plane[:3]+plane[3]),axis=1)<1e-5
        pc=np.average(bc[bcap],axis=0,weights=ba[bcap])
        other=np.array(raw['states']['FINAL']['independent_best']['T'])
        oldang=angle(n,T[:3,:3]@pn);indang=angle(n,other[:3,:3]@pn)
        options=list(raw['head_alignment']['candidates'])
        # Reuse the published independent pose if it already puts the basal normals on the same side.
        if indang<90: seed=other; strategy='independent-pose yaw'
        else:
            good=[q for q in options if angle(n,np.asarray(q['T'])[:3,:3]@pn)<90]
            if not good: raise RuntimeError('No compatible rotation seed for '+case)
            seed=np.array(min(good,key=lambda q:q['symmetric_MSE_mm2'])['T']);strategy='same-side common-head candidate yaw'
        r0=seed[:3,:3].T;before=r0@n;cross=np.cross(before,pn);length=np.linalg.norm(cross)
        rfix=np.eye(3) if length<1e-12 else Rotation.from_rotvec(cross/length*np.arctan2(length,before@pn)).as_matrix()
        R=rfix@r0;gt_to_pred=np.eye(4);gt_to_pred[:3,:3]=R;gt_to_pred[:3,3]=pc-R@ctr
        new=transform(v,gt_to_pred);assert np.allclose(R.T@R,np.eye(3)) and np.isclose(np.linalg.det(R),1)
        assert np.max(abs(new[f[gcap]]@pn+plane[3]))<1e-4 and angle(R@n,pn)<1e-4
        baked=poly.NewInstance();baked.DeepCopy(poly);pts=vtk.vtkPoints();pts.SetData(numpy_to_vtk(new,deep=True));baked.SetPoints(pts)
        writer=vtk.vtkPLYWriter(); writer.SetFileName(str(out/(case+'_gt_same_side.ply')));writer.SetInputData(baked);writer.SetFileTypeToBinary();assert writer.Write()==1
        testv,testf,_=getmesh(out/(case+'_gt_same_side.ply'));assert np.array_equal(testf,f) and np.allclose(testv,new,atol=1e-5)
        transforms[case]={'original_GT_mm_to_prediction':gt_to_pred.tolist(),'old_aligned_PLY_to_new':(gt_to_pred@T).tolist(),'yaw_seed':strategy,
          'body_sha256':hashlib.sha256((d/'delivery/body_only.ply').read_bytes()).hexdigest(),'input_aligned_gt_sha256':hashlib.sha256((d/'delivery/gt_aligned.ply').read_bytes()).hexdigest()}
        hpred=max((b-pc)@pn);hgt=max((v-ctr)@n)
        rows.append(dict(case=case,status='geometric_support_plane_checked',common_angle_deg=oldang,independent_angle_deg=indang,corrected_angle_deg=angle(R@n,pn),prediction_height_mm=hpred,GT_height_mm=hgt,prediction_cap_area_mm2=ba[bcap].sum(),GT_planar_patch_area_mm2=garea))
        ex=np.array([1.,0,0]);ex=ex-(ex@pn)*pn;ex/=np.linalg.norm(ex)
        def project(V):return np.c_[(V-pc)@ex,(V-pc)@pn]
        bp=project(b);states=[project(old),project(new)];base_x=bp[np.unique(bf[bcap]),0];allpts=np.vstack([bp]+states);lo=allpts.min(0);hi=allpts.max(0)
        dx,dy=hi-lo;pad=.10*max(dx,dy);box=(lo[0]-pad,hi[0]+pad,lo[1]-pad,hi[1]+pad)
        for col,gv in enumerate(states):
            ax=axes[i,col]
            draw_silhouette(ax,bp,bf,pred,'-',2.0,box);draw_silhouette(ax,gv,f,gt,'--',1.8,box)
            capxy=gv[np.unique(f[gcap])];u,_,_=np.linalg.svd((capxy-capxy.mean(0)).T,full_matrices=False)
            vec=u[:,0];w=(capxy-capxy.mean(0))@vec;ends=capxy.mean(0)+np.outer([w.min(),w.max()],vec);ax.plot(*ends.T,color=gt,ls=':',lw=3,alpha=.85)
            ax.plot([base_x.min(),base_x.max()],[0,0],color=pred,lw=2.3,alpha=.8);ax.set_aspect('equal');ax.set_xlim(box[:2]);ax.set_ylim(box[2:]);ax.spines[['right','top']].set_visible(False)
            ax.tick_params(labelsize=8);ax.set_title((names[i]+'  ·  ' if col==0 else '') + ('原夹角 %.1f°'%oldang if col==0 else '底面同侧、共面'),fontsize=12)
            ax.set_xlabel('沿基底 (mm)',fontsize=9)
            if col==0:ax.set_ylabel('距预测底面 (mm)',fontsize=9)
    fig.suptitle('冻结主体与 GT 的同尺度侧视轮廓',fontsize=19,y=.985)
    fig.legend([Line2D([0],[0],color=pred,lw=2.2),Line2D([0],[0],color=gt,lw=2,ls='--')],['019 拟合主体','原始 Blender GT'],loc='upper center',bbox_to_anchor=(.5,.961),ncol=2,frameon=False)
    fig.text(.5,.027,'同一行共用毫米尺度。右列仅刚体移动 GT，将几何底面中心重合、朝向一致。\n底盖线用于识别朝向；此摆位用于形状复核，实际拍摄位姿未知。',ha='center',fontsize=10)
    fig.subplots_adjust(left=.10,right=.96,top=.89,bottom=.11,wspace=.26,hspace=.49)
    fig.savefig(out/'TASK019_GT_base_check.png',dpi=175);plt.close(fig)
    (out/'transforms.json').write_text(json.dumps(transforms,indent=2)+'\n')
    with (out/'orientation.csv').open('w',newline='') as s:
        w=csv.DictWriter(s,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
if __name__=='__main__':
    cli=argparse.ArgumentParser();cli.add_argument('archive_root',type=Path);cli.add_argument('output',type=Path)
    a=cli.parse_args();main(a.archive_root,a.output)
