"""One Chinese scientific figure from actual archived RGB and frozen first hits."""
from common017 import *
import argparse
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.colors import Normalize
from matplotlib.patches import Rectangle
FONT='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
plt.rcParams['font.family']=FontProperties(fname=FONT).get_name()
plt.rcParams['axes.unicode_minus']=False

def main(run):
    out=run/'evaluation';views=read(out/'VIEWS.json');key=max(views,key=lambda k:views[k]['local_N'])
    view=views[key];maps=dict(np.load(out/(key+'_MAPS.npz')));meta=read(run/'input/MANIFEST.json');dom=np.load(run/'prediction/DOMAINS.npz');loc=np.load(out/'LOCAL_DOMAINS.npz')
    gt=maps['labels']==1;ly,lx=np.nonzero(maps['local']);cy,cx=np.nonzero(maps['labels']>0)
    full=(max(0,cx.min()-18),min(640,cx.max()+19),max(0,cy.min()-18),min(360,cy.max()+19))
    zoom=(max(0,lx.min()-14),min(640,lx.max()+15),max(0,ly.min()-14),min(360,ly.max()+15))
    fig=plt.figure(figsize=(17,15),facecolor='white');gs=fig.add_gridspec(4,4,height_ratios=[1.05,1.1,.85,1.],hspace=.39,wspace=.17)
    fig.suptitle('TASK-017  |  同一摆位的两份可见曲面：两条路线均修复错层，未见先拼接优势',fontsize=19,y=.985,fontweight='bold')
    for i,k in enumerate(['A','B']):
        ax=fig.add_subplot(gs[0,i]);rgb=cv2.imread(str(run/'input'/(k+'.png')))[:,:,::-1];ax.imshow(rgb)
        m=np.load(run/'prediction'/('DISTURBED_'+k+'.npz'));uv=m['uv'];sel=dom[k+'_common'];xy=uv[sel][::6]
        ax.scatter(xy[:,0],xy[:,1],s=2,c='#00e5ff',alpha=.65)
        if k=='B':
            xy=uv[loc['B_unique_local']];ax.scatter(xy[:,0],xy[:,1],s=3,c='#ffed00',alpha=.75)
        fg=np.load(run/'input'/(k+'.npz'))['labels']>0;y,x=np.nonzero(fg)
        ax.set_xlim(x.min()-20,x.max()+20);ax.set_ylim(y.max()+20,y.min()-20)
        f=meta['frames'][i];ax.set_title(f"{k}：{f['case'][-3:]}/{f['id']} · FIT\n"+('主参考保持固定' if k=='A' else '仅深度副本加偏移；RGB 未改'),fontsize=11);ax.axis('off')
    ax=fig.add_subplot(gs[0,2]);ax.imshow(cv2.imread(str(run/'evaluation_only'/(key+'.png')))[:,:,::-1]);ax.set_xlim(full[:2]);ax.set_ylim(full[3],full[2]);ax.axis('off');ax.set_title('独立留出相机 · 合成原观测\n'+view['frame'].split('_single_refY_')[-1],fontsize=11)
    ax=fig.add_subplot(gs[0,3]);ax.axis('off');ax.text(0,.97,'青色：观测选取的共同稳定头部\n黄色：B 独有短柄（冻结后材料核查）\n\n只用 1 个形状、1 个物理摆位\nA/B 不是 016 的两个摆位\n深度：合成理想轴向深度\n\n目标形状 / 材料 / 留出深度\n仅在预测冻结后评分\n不代表真实 HERO 或解剖 GT\n\nRing 中心半径 5.6 mm\n所有曲面均来自可见像素三角片',va='top',fontsize=11,linespacing=1.55)
    names=['DISTURBED','BODY_FIRST','STITCH_FIRST','TARGET'];titles=['受扰输入（相同去重域）','路线一：分别对准 P1','路线二：先拼接再对准','已知条件目标（仅评分）']
    zlim=np.quantile(maps['target_depth'][gt],[.01,.99]);norm=Normalize(*zlim);cmap=plt.get_cmap('viridis')
    def color(z):
        rgb=np.ones((*z.shape,3))*.96;ring=np.isfinite(maps['ring_z']);rgb[ring]=.25
        hit=np.isfinite(z)&(z<maps['ring_z']);rgb[hit]=cmap(norm(z[hit]))[:,:3]
        return rgb
    target=np.where(gt,maps['target_depth'],np.inf)
    scan=int(np.median(ly))
    for i,(n,title) in enumerate(zip(names,titles)):
        z=target if n=='TARGET' else maps[n]
        for row,bounds in [(1,full),(2,zoom)]:
            ax=fig.add_subplot(gs[row,i]);ax.imshow(color(z));ax.set_xlim(bounds[:2]);ax.set_ylim(bounds[3],bounds[2]);ax.axis('off')
            ax.contour(maps['local'],levels=[.5],colors=['#ff6b38'],linewidths=.65)
            if row==1:
                ax.set_title(title,fontsize=12,fontweight='bold');ax.add_patch(Rectangle((zoom[0],zoom[2]),zoom[1]-zoom[0],zoom[3]-zoom[2],fill=False,edgecolor='#e34720',lw=1))
            else:
                ax.axhline(scan,color='white',ls='--',lw=.7);ax.set_title('同一局部放大；红线 = 目标短柄投影',fontsize=9)
    ax=fig.add_subplot(gs[3,:2]);K=np.array(view['K']);u=np.arange(zoom[0],zoom[1]);colors=['#d94b44','#1d75b8','#14a079','#212121']
    for n,title,c in zip(names,titles,colors):
        z=target[scan,u] if n=='TARGET' else maps[n][scan,u];valid=np.isfinite(z);xx=(u-K[0,2])*z/K[0,0]
        zz=np.where(valid,z,np.nan);xx=np.where(valid,xx,np.nan)
        breaks=np.r_[False,np.abs(np.diff(zz))>.75];zz[breaks]=np.nan
        ax.plot(xx,zz,color=c,label=title.split('（')[0],lw=2 if n=='TARGET' else 1.3,ls='--' if n=='TARGET' else '-')
    ax.set_xlabel('截面相机 X / mm');ax.set_ylabel('首交轴向深度 Z / mm');ax.set_title(f'原相机第 {scan} 行射线截面：局部位置是否保住',fontsize=12);ax.invert_yaxis();ax.grid(alpha=.2);ax.legend(fontsize=9,ncol=2)
    ax=fig.add_subplot(gs[3,2:]);ax.axis('off');geo=read(out/'GEOMETRY.json');held=read(out/'HOLDOUT_SUMMARY.json')
    values=[]
    for g,h in zip(geo,held):values.append([f"{g['overlap_MAE_mm']:.5f}",("<0.00001" if g['local_point_MAE_mm']<1e-5 else f"{g['local_point_MAE_mm']:.5f}"),f"{h['local_MAE_mm']:.5f}",f"{g['B_unique_stalk_retained_area_mm2']:.3f}"])
    rows=['未拟合重叠距离 / mm','独有短柄点位置误差 / mm','留出共同局部深度误差 / mm','独有短柄有效面积 / mm²']
    tab=ax.table(cellText=np.array(values).T.tolist(),rowLabels=rows,colLabels=['受扰','路线一','路线二'],bbox=[.4,.26,.6,.65],cellLoc='center');tab.auto_set_font_size(False);tab.set_fontsize(10)
    ax.text(0,.08,'面积分母 2.012 mm²；留出局部共同 819 像素 / 可见 1073 像素\n两路均覆盖 996 / 1073，均缺失 77；背景越界均为 0',fontsize=10)
    cbax=fig.add_axes([.91,.30,.012,.15]);fig.colorbar(plt.cm.ScalarMappable(norm=norm,cmap=cmap),cax=cbax,label='轴向深度 / mm')
    fig.text(.07,.025,'判断：本例不支持“先拼接更好”。P1 稳定头部已与目标一致，两路都恢复了单一常量偏移。\n可见面积按同一目标表面并集计一次；未观测空隙不补面，剩余边缘重复面不计收益。',fontsize=11)
    dest=run/'MAIN_FIGURE.png';dest.parent.mkdir(exist_ok=True);fig.savefig(dest,dpi=170,bbox_inches='tight');plt.close(fig)
    save(out/'FIGURE_PROVENANCE.json',dict(path=str(dest),view=key,selection='post-freeze visualization only: heldout with greatest visible local material pixels; metrics include all four',source_RGB=[str(run/'input/A.png'),str(run/'input/B.png'),str(run/'evaluation_only'/(key+'.png'))],render='existing ray_map; first visible source surface against frozen Ring, same camera/range/crop',scanline=scan,GT_use='only display/evaluation',physical_scale='camera X/Z in mm; Ring center radius5.6mm',single_figure=True))
    print(dest)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);main(p.parse_args().run)
