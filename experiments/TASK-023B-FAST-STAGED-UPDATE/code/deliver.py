"""Collect exact completed results; never turn failed/missing evaluations into zero."""
from catalog import *
import html

def main():
 rows=[];panels=[]
 for c in read(TASK/'CASES.json'):
  name=c['id'];q=TASK/'evaluation/run'/name/'RESULT.json'
  if not q.exists():continue
  r=read(q);decision=read(TASK/'work'/name/'run'/name/'prediction/RESULT.json');row=dict(case=name,phase=c['phase'],configuration=c['configuration'],status=decision['status'],GT_status=r['status'],IoU=r.get('IoU'),**{f'{state}_{key}':r.get(state,{}).get(key) for state in ['GT','prediction'] for key in ['Dxy_mm','height_mm','volume_mm3']});selection=read(TASK/'work'/name/'run'/name/'HEAD_SELECTION.json');row['head_selection']=selection['selected'];row['head_update_rejected']=selection['update_rejected'];p=TASK/'paired'/name/'RESULT.json'
  if p.exists():
   paired=read(p)['paired']
   for role in ['FIT','HOLDOUT']:
    row[role+'_N']=paired[role].get('frames_N')
    for obj in ['head','final']:
     total=paired[role].get(obj,{}).get('total',{})
     for key in ['foreground_coverage','background_per_foreground']:row[role+'_'+obj+'_'+key]=total.get(key)
  rows.append(row);pic=TASK/'evaluation'/f'{name}_THREE_VIEWS.png'
  if pic.exists():panels.append((c,pic))
 if rows:
  keys=list(dict.fromkeys(k for r in rows for k in r));f=(TASK/'METRICS.csv').open('w');w=csv.DictWriter(f,fieldnames=keys,lineterminator="\n");w.writeheader();w.writerows(rows);f.close()
 body=['<!doctype html><meta charset="utf-8"><title>Staged reconstruction review</title><style>body{font:16px sans-serif;max-width:1400px;margin:30px auto;background:#f4f6f8;color:#18232f}img{width:100%;background:white}section{margin:35px 0}a{color:#1263aa}</style><h1>Staged reconstruction review</h1><p>Gray: GT. Blue: frozen reconstruction. Scale 1. GT fixed; the complete reconstruction moves rigidly. Evaluation-only best found solid IoU; deployment pose unknown.</p><p><a href="METRICS.csv">Metrics CSV</a> · <a href="runtime/PROGRESS.json">Live batch progress</a> · <a href="TECHNICAL_REPORT.md">Technical report</a></p>']
 for c,p in panels:body.append(f'<section><h2>{html.escape(c["id"])}</h2><p>{html.escape(next(r["status"] for r in rows if r["case"]==c["id"]))}</p><a href="{p.relative_to(TASK)}"><img src="{p.relative_to(TASK)}"></a></section>')
 (TASK/'index.html').write_text('\n'.join(body))
 print('DELIVERY',len(rows),'rows',len(panels),'figures')
if __name__=='__main__':main()
