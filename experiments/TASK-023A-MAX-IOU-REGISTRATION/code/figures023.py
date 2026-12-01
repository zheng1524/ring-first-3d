"""Actual orthographic projected solids in the unchanged GT axes, not stylized meshes."""
from register023 import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as Patch,Patch as LegendPatch
from matplotlib.ticker import MaxNLocator
from shapely import Polygon,union_all
from matplotlib.font_manager import FontProperties
plt.rcParams['font.family']=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc').get_name();plt.rcParams['axes.unicode_minus']=False
COLORS=['#666b72','#1674c4']
def projection(V,F,axes):
 q=V[:,axes];return union_all([Polygon(t) for t in q[F] if abs(np.linalg.det(np.array([t[1]-t[0],t[2]-t[0]])))>1e-10])
def draw(ax,geom,color):
 parts=[geom] if geom.geom_type=='Polygon' else list(geom.geoms)
 for p in parts:
  if p.geom_type!='Polygon':continue
  xy=np.array(p.exterior.coords);ax.add_patch(Patch(xy,facecolor=color,alpha=.26,edgecolor='none',zorder=2));ax.plot(*xy.T,color=color,lw=1.8,zorder=3)
  for ring in p.interiors:ax.plot(*np.array(ring.coords).T,color=color,lw=1.4)
def main():
 for case in CASES:
  pred,gt,audit=inputs(case);p=TASK/'run'/case/'RESULT.json';r=read(p);T=np.array(r['T_prediction_to_original_GT']);vp=apply_transform(pred.vertices,T);v=[gt.vertices,vp];f=[gt.faces,pred.faces];allv=np.concatenate(v);lo=allv.min(0);hi=allv.max(0);width=float(np.max(hi-lo)*1.24);mid=(hi+lo)/2
  fig,axs=plt.subplots(1,3,figsize=(16,9));fig.subplots_adjust(left=.065,right=.98,top=.80,bottom=.35,wspace=.18)
  title='Ip 10.3 mm | R5 | JOINT (005 + 004)' if case=='Ip103_R5' else 'Ip 20.0 mm | R10 | 005'
  title=globals().get('TITLES',{}).get(case,title)
  fig.suptitle(title+' | Reconstruction vs. GT',fontsize=20,fontweight='bold',y=.965)
  fig.text(.5,.916,globals().get('SUBTITLE','Complete head, stalk and inferred connection | Scale = 1 | GT fixed; reconstruction transformed as one rigid body'),ha='center',fontsize=12)
  fig.legend(handles=[LegendPatch(facecolor=c,edgecolor=c,alpha=.65,label=l) for c,l in zip(COLORS,['GT (gray)','Reconstruction (blue)'])],loc='upper center',bbox_to_anchor=(.5,.899),ncol=2,frameon=False,fontsize=13)
  for ax,inds,label in zip(axs,[[0,1],[0,2],[1,2]],['Top view: XY','Front view: XZ','Side view: YZ']):
   for V,F,c in zip(v,f,COLORS):draw(ax,projection(V,F,inds),c)
   ax.set_xlim(mid[inds[0]]-width/2,mid[inds[0]]+width/2);ax.set_ylim(mid[inds[1]]-width/2,mid[inds[1]]+width/2);ax.set_aspect('equal');ax.set_title(label,fontsize=16,pad=12);ax.set_xlabel('XYZ'[inds[0]]+' (mm) →',fontsize=12);ax.set_ylabel('XYZ'[inds[1]]+' (mm) ↑',fontsize=12);ax.xaxis.set_major_locator(MaxNLocator(5));ax.yaxis.set_major_locator(MaxNLocator(5));ax.grid(alpha=.13,zorder=0)
   scale=2 if width<20 else 5;x=mid[inds[0]]-.43*width;y=mid[inds[1]]-.43*width;ax.plot([x,x+scale],[y,y],color='#222222',lw=2.2);ax.text(x+scale/2,y+width*.025,f'{scale} mm',ha='center',fontsize=10)
  for state,c,style in [('GT',COLORS[0],'--'),('prediction',COLORS[1],':')]:
   ends=np.array(r[state]['Dxy_endpoints_xy_mm']);axs[0].plot(*ends.T,color=c,linestyle=style,lw=2,marker='o',markersize=4,zorder=5)
  fig.text(.5,.275,'Top view: gray dashed / blue dotted lines show GT / reconstruction Dxy endpoints',ha='center',fontsize=10)
  data=[]
  for label,key in [('Dxy (mm)','Dxy_mm'),('Z height (mm)','height_mm'),('Volume (mm³)','volume_mm3')]:data.append([label,f"{r['GT'][key]:.3f}",f"{r['prediction'][key]:.3f}",f"{r['relative_error_percent'][key]:+.2f}%"])
  tax=fig.add_axes([.19,.12,.62,.16]);tax.axis('off');tab=tax.table(cellText=data,colLabels=['Metric','GT','Reconstruction','Relative error'],cellLoc='center',loc='center');tab.auto_set_font_size(False);tab.set_fontsize(13);tab.scale(1,1.65)
  for (row,col),cell in tab.get_celld().items():cell.set_edgecolor('#d3d9df');cell.set_facecolor('#eaf0f6' if row==0 else 'white')
  fig.text(.5,.07,f"3D solid IoU = {r['IoU']:.5f} ({100*r['IoU']:.2f}%) | Best found in this search",ha='center',fontsize=16,fontweight='bold')
  fig.text(.5,.029,globals().get('FOOTER','Error = (reconstruction - GT) / GT. One matrix for plots and metrics. Shape alignment approved; full batch pending.'),ha='center',fontsize=11)
  path=TASK/f'{case}_THREE_VIEWS.png';fig.savefig(path,dpi=170);plt.close(fig)
  save(TASK/'run'/case/'FIGURE_RECEIPT.json',dict(figure=path.name,sha256=sha(path),RESULT_sha256=sha(p),T_used=T,view_axes=['XY','XZ','YZ'],common_width_mm=width,GT_color=COLORS[0],prediction_color=COLORS[1],final_model_sha256=audit['final_npz_sha256']))
if __name__=='__main__':main()
