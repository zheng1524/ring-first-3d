"""Actual generated local columns and source wall overlays, same frozen coordinates."""
from common022 import *
from figures022 import draw_frame,diagram,GREEN,BLUE,BACK,ROOTCOLOR,RED
from retry_figures022 import residual_frame
from fit019 import load_fit
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from PIL import Image
import argparse

def main(run):
 run=run.resolve();verify_prediction(run);out=run.parent/'figures';out.mkdir(exist_ok=True);cfg=read(run/'CONFIG.json');manifest=[]
 for case in CASES:
  f=run/case['id'];res=read(f/'prediction/RESULT.json');r=res['candidates'][0];cd=f/'prediction/APPROVED_PART';body=dict(np.load(f/'HEAD.npz'));tube=dict(np.load(cd/'TUBE.npz'));S=dict(np.load(f/'AB_SURFACE.npz'));mask=np.load(cd/'WALL_MAPPING.npz')['mask'];wall=dict(V=S['V'],F=S['F'][mask]);kind=np.load(cd/'TUBE_CLASSES.npz')['kind'];views=load_fit(f,cfg)['views'];metrics=read(cd/'FIT_VISIBILITY.json');first=max(metrics,key=lambda m:m['visible_foreground_N']);head=np.array(r['proposal']['head_center_mm']);a=np.array(first['camera_center_mm'])-head;a/=np.linalg.norm(a)
  def angle(m):
   d=np.array(m['camera_center_mm'])-head;return float(np.degrees(np.arccos(np.clip(a@d/np.linalg.norm(d),-1,1))))
  rest=[m for m in metrics if m['frame']!=first['frame'] and not m['is_HERO_parent']];second=max(rest,key=angle);fig,axes=plt.subplots(2,3,figsize=(20,12));p=r['proposal'];seg='局部细柱与头部相交' if p['connection_constructed'] else '分离柱段；保留未观测空隙';fig.suptitle(case['id']+('｜连通先验：主体＋柱体闭合并集' if res.get('connection_prior') else '｜基于已确认独立部件生成柱体'),fontsize=22,fontweight='bold',y=.977);fig.text(.5,.94,seg+('；按用户连通先验交付。金色连接为推断，不能当作实测柄壁。' if res.get('connection_prior') else '。只使用原蓝色区域估计，头部未变；当前为粗候选，尚未采纳为正式头部＋柄。'),ha='center',fontsize=12);receipts=[]
  for i,row in enumerate([first,second]):
   v=next(v for v in views if v['frame']['case']+'/'+v['frame']['id']==row['frame']);rec=draw_frame(axes[i,0],axes[i,1],v,tube,body,kind,row);rec['wall_projection']=residual_frame(axes[i,0],v,S,mask,mask);short=v['frame']['case'].rsplit('_',1)[-1]+'/'+v['frame']['id'];axes[i,0].set_title('真实 FIT '+short+'\n深蓝=用户确认的原HERO独立部件',fontsize=11);axes[i,1].set_title(f"固定头部＋新柱体首交\n新增前景 {row['new_foreground_N']} px；背景反证 {row['background_N']} px",fontsize=11);receipts.append(rec)
  info=diagram(axes[0,2],body,tube,wall,S,kind,p,r['join'],None);diagram(axes[1,2],body,tube,wall,S,kind,p,r['join'],None,True);axes[0,2].set_title('同坐标公制侧视｜实际导出的头部和柱体\n蓝线=原实测壁透视线；紫=推断背侧',fontsize=11);axes[1,2].set_title('真实网格剖面｜未移动头部或原HERO\n'+('黑线=实际头管交线投影' if p['connection_constructed'] else f"未构建沿轴约 {p['unobserved_root_gap_mm']:.2f} mm 的连接"),fontsize=11)
  axfull=2*np.array(p['semiaxes_mm']);widthtext=f"截面全轴约 {axfull[:,0].min():.2f}–{axfull[:,0].max():.2f} × {axfull[:,1].min():.2f}–{axfull[:,1].max():.2f} mm";lengthtext=f"交线起算外露约 {r['join']['exposed_length_from_actual_join_mm']:.2f} mm" if r['join'] else f"独立柱段中心线 {p['sampled_segment_centerline_length_mm']:.2f} mm（不是头部起算长度）";fig.legend(handles=[Patch(color=GREEN,label='冻结头部'),Patch(color=BLUE,label='实测壁/近壁面'),Patch(color=BACK,label='推断背侧'),Patch(color=ROOTCOLOR,label='推断连接（若有）'),Patch(color=RED,label='背景反证')],loc='lower center',bbox_to_anchor=(.5,.053),ncol=5,fontsize=11,frameon=False);fig.text(.5,.033,widthtext+'；'+lengthtext+'。',ha='center',fontsize=11);fig.text(.5,.013,f"原生新增解释 {r['increment']['new_explained_area_mm2']:.2f} mm²；深度 |残差| 中位/P95 {r['native']['depth_abs_median_mm']:.2f}/{r['native']['depth_abs_P95_mm']:.2f} mm。背侧与新增连接为先验推断；不表示已被观测完全证实，不强制触底。",ha='center',fontsize=10);fig.subplots_adjust(left=.025,right=.99,top=.89,bottom=.12,wspace=.16,hspace=.27);path=out/(case['id']+'_COLUMN.png');fig.savefig(path,dpi=150);plt.close(fig);save(out/(case['id']+'_VIEWS.json'),dict(frames=receipts,selection='max visible column foreground plus most angularly separated non-parent FIT; display only',complementary_angle_deg=angle(second),diagram=info,GT_projected=False));manifest.append(dict(path=str(path.relative_to(TASK22)),sha256=sha(path)))
 for m in manifest:
  with Image.open(TASK22/m['path']) as im:im.load();assert min(im.size)>500
 save(out/'MANIFEST.json',manifest);verify_prediction(run)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,default=TASK22/'approved_parts/run');main(p.parse_args().run)
