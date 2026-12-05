"""Publication-style plots of the actual audited data; no fabricated geometry."""
import csv
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT=Path(__file__).resolve().parent

def main():
    out=ROOT/'figures';out.mkdir(exist_ok=True)
    summary=list(csv.DictReader((ROOT/'results/ERROR_SUMMARY.csv').open()))
    mainrows=[r for r in summary if r['cohort']=='PRIMARY_COMMON_VALID_VOLUME_AND_AREA' and r['weighting']=='design']
    colors=['#808b96','#007e87','#d78725'];labels=['D only','D + HERO height','D + true height*']
    fig,axs=plt.subplots(2,2,figsize=(10,7))
    for i,metric in enumerate(['V','S']):
        rows=[r for r in mainrows if r['metric']==metric]
        for j,(key,ylabel) in enumerate([('MAE','MAE ('+('mm³' if metric=='V' else 'mm²')+')'),('MedAPE_pct','Median absolute percentage error (%)')]):
            ax=axs[i,j];vals=[float(r[key]) for r in rows]
            ax.bar(np.arange(3),vals,color=colors,width=.64)
            for k,v in enumerate(vals):ax.text(k,v+max(vals)*.025,f'{v:.2f}',ha='center',fontsize=10)
            ax.set_ylim(0,max(vals)*1.2);ax.set_xticks(range(3));ax.set_xticklabels(labels,fontsize=9)
            ax.set_ylabel(ylabel);ax.set_title('Volume' if metric=='V' else 'Total surface area, including base')
            ax.spines[['top','right']].set_visible(False)
    fig.suptitle('Frozen DXY/HERO vs original Blender mesh | 34 groups / 23 designs\nDesign-equal weighting; area: leave-one-design-out',fontsize=13)
    fig.text(.5,.015,'*Diagnostic only: test height substituted; same HERO-trained fold coefficients. GT pose unknown.',ha='center',fontsize=9)
    fig.tight_layout(rect=[0,.045,1,.92]);fig.savefig(out/'ERROR_COMPARISON.png',dpi=180);plt.close(fig)
    candidates=json.loads((ROOT/'inputs/blender_measurements.json').read_text())
    selected=[('original','02a-6.5-1.3/息肉.blend','Rejected Is6.5 candidate'),('new','02a-6.5/息肉.blend','Matched Is6.5 / display IIa6.5'),('original','01p-2.8-/息肉.blend','Matched Ip2.9 / display Ip2.8')]
    fig,axs=plt.subplots(2,3,figsize=(11,6.5))
    for col,(source,path,title) in enumerate(selected):
        item=next(c for c in candidates if c['root_id']==source and c['relative_path']==path)['mesh_objects'][0]
        v=np.load(item['local_cache_path'])['vertices_mm'];v=v-(v.min(axis=0)+v.max(axis=0))/2
        for row,dim in enumerate([1,2]):
            ax=axs[row,col];ax.scatter(v[:,0],v[:,dim],s=.5,color=colors[col],alpha=.5)
            ax.set_aspect('equal');ax.set_xlabel('World X (mm)');ax.set_ylabel('World '+('Y' if dim==1 else 'Z')+' (mm)')
            ax.set_xlim(-4,4);ax.set_ylim((-4,4) if dim==1 else (-2,2));ax.grid(alpha=.2)
            if row==0:ax.set_title(title,fontsize=10)
            if row==1:ax.text(.5,-.4,'XYZ: '+', '.join(f'{x:.2f}' for x in item['dimensions_mm'])+' mm',transform=ax.transAxes,ha='center',fontsize=9)
    fig.suptitle('Author evaluated meshes: identity check, original physical scale\nEvaluation-only GT; deployment pose unknown; translations centered for display',fontsize=12)
    fig.tight_layout(rect=[0,.035,1,.92]);fig.savefig(out/'IDENTITY_CANDIDATES.png',dpi=180);plt.close(fig)
    print('Wrote 2 figures')

if __name__=='__main__':main()
