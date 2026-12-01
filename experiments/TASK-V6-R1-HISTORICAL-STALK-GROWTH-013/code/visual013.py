"""Limited actual-image / physical-mm previews, never a frame-source montage."""
from context013 import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from gallery011 import show_mesh,equal_axes
import cv2


def preview(index,p1,candidate,root,sweep_path,evidence,destination,final=False):
    uid=max(root['support_views'],key=lambda u:evidence.base[u]['R_plus'].sum())
    v=next(v for g in evidence.gates for v in g.views if v['id']==uid)
    case,fid=uid.split('/');frame=next(r for r in read(folder(index)/'FRAMES.json')['rows'] if r['video']==case and r['frame_id']==fid)
    rgb=cv2.cvtColor(cv2.imread(frame['RGB']),cv2.COLOR_BGR2RGB);rgb=cv2.resize(rgb,(v['labels'].shape[1],v['labels'].shape[0]))
    tube=dict(np.load(sweep_path));pred=evidence._rebuild(candidate)[uid]['predicted'];base=evidence.base[uid]
    fig=plt.figure(figsize=(14,8));X=np.asarray(root['root_mm']);d=np.asarray(root['direction'])
    titles=['P1: evidence root + direction','Before union: embedded ellipse tube','Formal P2' if final else 'Connected coarse candidate (NOT accepted)']
    for j,title in enumerate(titles):
        ax=fig.add_subplot(2,3,j+1);ax.imshow(rgb);ax.contour(base['target'],levels=[.5],colors=['#ffcc33'],linewidths=1)
        if j==2:ax.contour(pred,levels=[.5],colors=['#32dfe0'],linewidths=1)
        else:ax.contour(base['predicted'],levels=[.5],colors=['#32dfe0'],linewidths=1)
        points=np.stack([X,X+2*d]);local=(points-v['C'][:3,3])@v['C'][:3,:3];uv=local@v['K'].T;uv=uv[:,:2]/uv[:,2:]
        ax.plot(*uv[0],'ro',ms=5);ax.annotate('',xy=uv[1],xytext=uv[0],arrowprops=dict(arrowstyle='->',color='red',lw=2))
        if j==1:
            q=(tube['V']-v['C'][:3,3])@v['C'][:3,:3];q=q@v['K'].T;q=q[:,:2]/q[:,2:];ax.scatter(q[:,0],q[:,1],s=1,c='#ef55d2')
        lo=uv.min(0)-20;hi=uv.max(0)+20;ax.set_xlim(max(0,lo[0]),min(rgb.shape[1],hi[0]));ax.set_ylim(min(rgb.shape[0],hi[1]),max(0,lo[1]));ax.set_title(title,fontsize=10)
        ax=fig.add_subplot(2,3,j+4,projection='3d');mesh=candidate if j==2 else p1
        show_mesh(ax,mesh['V'],mesh['F'],'#5ab5d5',.6)
        if j==1:show_mesh(ax,tube['V'],tube['F'],'#dc4bb4',.85)
        ax.scatter(*X,color='red',s=25);ax.quiver(*X,*d,length=2,color='red');equal_axes(ax,[p1['V']]);ax.set(xlabel='X (mm)',ylabel='Y (mm)',zlabel='Z (mm)');ax.view_init(elev=25,azim=-65)
    fig.suptitle(f'{index}: {case} / {fid} | FIT only | yellow: observed; cyan: projection | GT not used',fontsize=11)
    fig.tight_layout();destination.parent.mkdir(parents=True,exist_ok=True);fig.savefig(destination,dpi=145);plt.close(fig)
