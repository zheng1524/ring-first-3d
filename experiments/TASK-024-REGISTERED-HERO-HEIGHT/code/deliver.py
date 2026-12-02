"""English-only scientific plots of actual HERO geometry and scalar GT heights."""
from run import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
import html,re

def label(g):
 m=re.search(r'GP_(IIa|Ip|Is)_([0-9.]+)mm_closed_R(\d+)',g)
 return f'{m[1]} {float(m[2]):g} mm / R{m[3]}'
def numeric(x,digits=2):return 'N/A' if x is None else f'{x:.{digits}f}'
def loadcsv(p):
 rr=list(csv.DictReader(Path(p).open()))
 for r in rr:
  for k in ['height_mm','GT_height_mm','error_mm','absolute_error_mm','relative_error_percent','raw_max_height_mm','p99_height_mm','distribution_gap_mm','removed_fraction','retained_min_height_mm','retained_max_height_mm','raw_span_mm']:r[k]=float(r[k]) if r[k] else None
 return rr

def geometry_plot(r,gt,out):
 selected=read(TASK/'SELECTED_HEIGHTS.json')[r['id']]
 z=np.load(r['registered_mesh']['path']);V=z['V'];F=z['F'];n=np.asarray(r['plane'][:3]);p=np.asarray(selected['final_point_mm']);foot=np.asarray(selected['final_foot_mm']);u=np.cross(n,[1.,0,0] if abs(n[0])<.9 else [0.,1,0]);u/=np.linalg.norm(u);v=np.cross(n,u);B=np.array([u,v,n]);Q=(V-foot)@B.T;P=(p-foot)@B.T
 ids=np.unique(np.r_[np.linspace(0,len(F)-1,min(14000,len(F)),dtype=int),np.flatnonzero((F==r['vertex_id']).any(1))]);tri=Q[F[ids]];fig,axs=plt.subplots(1,3,figsize=(14,5),gridspec_kw={'width_ratios':[1.2,1.2,.8]});lo=Q.min(0);hi=Q.max(0);height=selected['height_mm'];span=max(np.ptp(Q[:,0]),np.ptp(Q[:,1]),hi[2]-min(0,lo[2]))*1.15
 for ax,k,title in zip(axs[:1],[0],['HERO elevation along base U']):
  ax.add_collection(PolyCollection(tri[:,:,[k,2]],facecolor='#3384b9',edgecolor='none',alpha=.32,rasterized=True));ax.axhline(0,color='#555555',lw=2,label='Original base (reference only)');ax.plot([P[k],P[k]],[selected['retained_min_height_mm'],P[2]],color='#e47719',lw=2,label='Full retained height span');ax.scatter([P[k],P[k]],[selected['retained_min_height_mm'],P[2]],color='#cc3b19',s=35,zorder=5);ax.axhline(selected['retained_min_height_mm'],color='#e47719',ls=':',lw=1);ax.set_aspect('equal');mid=(lo[k]+hi[k])/2;zmid=(min(0,lo[2])+hi[2])/2;ax.set_xlim(mid-span/2,mid+span/2);ax.set_ylim(zmid-span/2,zmid+span/2);ax.set_xlabel(('U' if k==0 else 'V')+' (mm)');ax.set_ylabel('Signed distance to base (mm)');ax.set_title(title);ax.grid(alpha=.2)

 if selected['retained_max_height_mm']<selected['raw_max_height_mm']:
  raw=(np.asarray(r['point_mm'])-foot)@B.T
  for ax,k in zip(axs[:1],[0]):
   ax.scatter(raw[k],raw[2],s=40,color='#777777',marker='x',label='Rejected maximum');ax.axhline(selected['retained_max_height_mm'],color='#e47719',ls=':',lw=1);ax.annotate('Raw maximum',xy=(raw[k],raw[2]),xytext=(8,8),textcoords='offset points',fontsize=8)
 axs[0].legend(fontsize=8,loc='lower left')
 excluded=np.load(selected['excluded_point_receipt']['path'])['registered_vertex_id'];h=V@n+r['plane'][3];keep=np.ones(len(V),bool);keep[excluded]=False
 bins=np.linspace(h.min(),h.max(),161);kc,_=np.histogram(h[keep],bins);dc,_=np.histogram(h[~keep],bins);centers=(bins[1:]+bins[:-1])/2;width=np.diff(bins);ax=axs[1]
 for counts,color,text in [(kc,'#3384b9','Retained points'),(dc,'#cf4d3b','Excluded isolated points')]:
  mask=counts>0
  if mask.any():ax.barh(centers[mask],counts[mask],height=width[mask],color=color,alpha=.75,label=text)
 ax.set_xscale('log');ax.set_xlim(.8,max(kc.max(),dc.max())*2);ax.axhline(0,color='#555555',lw=1.5);ax.axhline(selected['retained_max_height_mm'],color='#e47719',lw=2,label='Retained maximum');ax.axhline(selected['retained_min_height_mm'],color='#e47719',lw=2,ls='--',label='Retained minimum');ax.set_xlabel('Point count per height bin (log scale)');ax.set_ylabel('Signed distance to base (mm)');ax.set_title('Full point-height distribution');ax.grid(alpha=.2);ax.legend(fontsize=7,loc='lower right');ax.set_ylim(h.min()-.06*(h.max()-h.min()),h.max()+.06*(h.max()-h.min()))
 ax=axs[2];vals=[height,gt['height_mm'] or 0];bars=ax.bar(['HERO final','GT height'],vals,color=['#3384b9','#999999']);ax.set_ylabel('Height (mm)');ax.set_ylim(0,max(vals)*1.25);ax.set_title('Scalar height comparison');ax.grid(axis='y',alpha=.2)
 for bar,value in zip(bars,vals):ax.text(bar.get_x()+bar.get_width()/2,value+.02*max(vals),f'{value:.3f}',ha='center')
 name=label(gt['identity']['DXY_row']['display_group']);fig.suptitle(f'{name} | {r["configuration"]} | Full cloud height along base normal',fontsize=15)
 status='Historically weak base; normal uncertainty remains' if r['status']=='WEAK_BASE_DIAGNOSTIC' else 'Historically supported base direction'
 source=r['highest_source_id'].split('_single_refY_')[-1];error=height-gt['height_mm'] if gt['height_mm'] is not None else None
 fig.text(.5,.07,f'{status} | H = {height:.3f} mm ({selected['height_method']}) | GT = {numeric(gt["height_mm"],3)} mm | Error = {numeric(error,3)} mm\nRaw-max source: {source} | Excluded {selected['removed_point_N']} / {selected['point_N']} points ({100*selected['removed_fraction']:.4f}%) | Min {selected['retained_min_height_mm']:.3f}, max {selected['retained_max_height_mm']:.3f} mm',ha='center',fontsize=9)
 fig.text(.5,.015,'All points above and below the base are included. Height = retained maximum - retained minimum. Base level is reference only; sparse outlier rule unchanged.',ha='center',fontsize=8)
 fig.tight_layout(rect=[0,.13,1,.92]);fig.savefig(out,dpi=135);plt.close(fig)

def main():
 groups=loadcsv(TASK/'GROUP_HEIGHT_COMPARISON.csv');configs=loadcsv(TASK/'CONFIGURATION_HEIGHT_COMPARISON.csv');gts=read(TASK/'GT_HEIGHTS.json');s=read(TASK/'SUMMARY.json');figdir=TASK/'figures';figdir.mkdir(exist_ok=True)
 for r in read(TASK/'PREDICTION_FREEZE.json')['files']:
  m=read(r['path'])
  if m['height_mm'] is not None:geometry_plot(m,gts[m['group']],figdir/(m['id']+'.png'))
 labels=[label(r['display_group']) for r in groups];y=np.arange(len(groups));fig,ax=plt.subplots(figsize=(13,16));ax.barh(y+.16,[r['GT_height_mm'] or 0 for r in groups],height=.3,color='#aaaaaa',label='Original GT height')
 for status,col,legend in [('SUPPORTED_BASE','#267ab5','HERO final: supported base'),('WEAK_BASE_DIAGNOSTIC','#dc8c30','HERO final: weak base (diagnostic)')]:
  ii=[i for i,r in enumerate(groups) if r['status']==status];ax.barh(y[ii]-.16,[groups[i]['height_mm'] for i in ii],height=.3,color=col,label=legend)
 ax.set_yticks(y,labels);ax.invert_yaxis();ax.set_xlabel('Height (mm)');ax.grid(axis='x',alpha=.25);ax.legend(loc='upper center',bbox_to_anchor=(.5,-.045),ncol=3,fontsize=9);limit=max(max(r['GT_height_mm'] or 0,r['height_mm'] or 0) for r in groups);ax.set_xlim(0,limit*1.42)
 for i,r in enumerate(groups):ax.text(limit*1.02,i,f'{numeric(r["height_mm"])} / {numeric(r["GT_height_mm"])}',va='center',fontsize=9)
 ax.text(limit*1.02,-.85,'HERO / GT (mm)',fontsize=9,fontweight='bold');ax.set_title('Registered HERO final height versus original GT\n39 acquisition groups | Full retained cloud span: maximum - minimum',fontsize=15,pad=20)
 fig.text(.5,.015,'15 configurations without HERO are retained as unavailable. Base offset does not affect height; normal uncertainty remains. No body update or stalk growth.',ha='center',fontsize=9);fig.tight_layout(rect=[0,.075,1,1]);fig.savefig(TASK/'GROUP_HEIGHT_COMPARISON.png',dpi=145);plt.close(fig)
 fig,ax=plt.subplots(figsize=(7,7));valid=[r for r in groups if r['error_mm'] is not None];limit=max(max(r['height_mm'],r['GT_height_mm']) for r in valid)*1.06;ax.plot([0,limit],[0,limit],'--',color='#777777',label='Equal height')
 for status,col,name in [('SUPPORTED_BASE','#267ab5','Supported base'),('WEAK_BASE_DIAGNOSTIC','#dc8c30','Weak base (diagnostic)')]:
  rr=[r for r in valid if r['status']==status];ax.scatter([r['GT_height_mm'] for r in rr],[r['height_mm'] for r in rr],color=col,label=f'{name} (n={len(rr)})',s=40)
 ax.set(xlim=(0,limit),ylim=(0,limit),xlabel='Original GT height (mm)',ylabel='Full retained cloud height span (mm)',title=f'Height agreement | {len(valid)} / 39 groups');ax.set_aspect('equal');ax.legend();ax.grid(alpha=.2);fig.tight_layout();fig.savefig(TASK/'HEIGHT_AGREEMENT.png',dpi=150);plt.close(fig)
 content=['<!doctype html><meta charset="utf-8"><title>Registered HERO height comparison</title><style>body{font:16px system-ui;max-width:1250px;margin:30px auto;color:#223}table{border-collapse:collapse;width:100%}td,th{padding:9px;border-bottom:1px solid #ddd;text-align:left}img{max-width:100%}.weak{color:#a65d00}</style><h1>Registered HERO height versus GT</h1><p>39 acquisition groups; 65 nonredundant configurations; 1,153 frozen trusted HERO sources. No body update or stalk growth.</p><p>All points above and below the original base are included. Final height is the retained maximum minus retained minimum along the base normal; the base supplies direction only, so its offset does not affect the result. The full point-height distribution is split at gaps greater than 0.3 mm. Small isolated components are excluded only when their combined population is at most 1%. P99 is diagnostic only. Each group uses its largest final configuration height, selected without GT. Unqualified videos are not merged. Orange values inherit a historically weak base estimate; directional uncertainty remains, but base offset no longer affects height.</p><p><a href="GROUP_HEIGHT_COMPARISON.csv">Group CSV</a> · <a href="CONFIGURATION_HEIGHT_COMPARISON.csv">All configuration CSV</a> · <a href="TECHNICAL_REPORT.md">Technical report</a></p><img src="GROUP_HEIGHT_COMPARISON.png"><h2>Group results</h2><table><tr><th>Group / configuration</th><th>Span (mm)</th><th>Retained min (mm)</th><th>Retained max (mm)</th><th>GT (mm)</th><th>Error (mm)</th><th>Error (%)</th><th>Excluded points</th><th>Base / availability</th></tr>']
 for r in groups:
  name=label(r['display_group'])+' / '+r['configuration'];path='figures/'+r['group']+'__'+r['configuration']+'.png';name=f'<a href="{path}">{name}</a>' if r['height_mm'] is not None else name
  content.append('<tr class="'+('weak' if r['status']=='WEAK_BASE_DIAGNOSTIC' else '')+'"><td>'+name+'</td>'+''.join('<td>'+numeric(r[k])+'</td>' for k in ['height_mm','retained_min_height_mm','retained_max_height_mm','GT_height_mm','error_mm','relative_error_percent'])+'<td>'+r['removed_point_N']+' ('+numeric(100*r['removed_fraction'],4)+'%)</td><td>'+r['status']+' / '+r['height_method']+'</td></tr>')
 content.append('</table><h2>All measurable configurations</h2>')
 for r in configs:
  if r['height_mm'] is not None:content.append(f'<h3>{label(r["display_group"])} / {r["configuration"]}</h3><img loading="lazy" src="figures/{r["group"]}__{r["configuration"]}.png">')
 (TASK/'index.html').write_text('\n'.join(content));print(json.dumps(s,indent=2))

if __name__=='__main__':main()
