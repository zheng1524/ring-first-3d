"""Postfreeze same-P0 comparisons only; no prediction fitting or selection."""
from bootstrap007 import *
from freeze007 import verify
from freeze005 import table

def main():
 verify();rows=[];controls=[]
 for final in read(T7/'FINAL_INPUTS.json'):
  if final['control']:continue
  folder=Path(final['final']['path']).parent;r=read(folder/'RESULT.json');old=FROZEN006/'runs/results'/r['group']/r['configuration']
  if not old.exists():continue
  p=np.load(folder/'P0.npz');q=np.load(old/'P0.npz');assert all(np.array_equal(p[k],q[k])for k in ['V','F','F_solid','b'])
  g=read(folder/'GT_SHAPE.json');og=read(old/'GT_SHAPE.json');state='REFINED'if 'REFINED'in og['states']else'P2';row=dict(group=r['group'],configuration=r['configuration'],same_P0_bit_exact=True,old_final_state=state,GT_status=g['status'],status007=r['status'],status006=read(old/'RESULT.json')['status'])
  if g['states']:
   for label,score in [('P0',g['states']['P0']),('006',og['states'][state]),('007',g['states']['P2'])]:
    a=score['independent'];row.update({label+'_mean_mm':a['symmetric_mean_mm'],label+'_P95_mm':a['symmetric_p95_mm'],label+'_GTcoverage05':a['thresholds']['0.5']['GT_coverage'],label+'_Fscore05':a['thresholds']['0.5']['F_score']})
  rows.append(row)
  cf=folder.with_name(folder.name+'_CONTOUR_ONLY')
  if cf.exists():
   pp=np.load(folder/'P2.npz');qq=np.load(cf/'P2.npz');same=all(np.array_equal(pp[k],qq[k])for k in ['V','F','F_solid','b']);controls.append(dict(group=r['group'],configuration=r['configuration'],final_mesh_bit_identical=same,main_anchor_N=r['anchor_N'],main_steps=r['optimizer_steps'],control_steps=read(cf/'RESULT.json')['optimizer_steps'],note='No demonstrated accepted-final geometry advantage from sparse anchors in these three cases'))
 table(T7/'evidence/COMPARE006.csv',rows);table(T7/'evidence/CONTOUR_ONLY_COMPARISON.csv',controls);verify()
if __name__=='__main__':main()
