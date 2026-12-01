"""Post-freeze bookkeeping and scientific limitations; never changes any prediction."""
from evaluate021 import *
import csv

def main(run):
 verify(run);rows=read(run/'RESULTS.json');all_sources=list(csv.DictReader((run/'SOURCE_TABLE.csv').open()));audit=[]
 for case in CASES:
  f=run/case['id'];cfg=read(run/'CONFIG021.json');views=load_fit(f,cfg)['views']+held_arcs(f,held_views(f));sel=read(f/'arcs/SELECTION.json');cells=read(f/'heads/CELLS.json');edges={}
  for key in dict.fromkeys(cells.values()):edges[key]=edge_metrics(dict(np.load(f/'heads'/key/'HEAD.npz')),views,sel)
  save(f/'evaluation/EDGES.json',edges)
  for row in rows:
   if row['case']!=case['id']:continue
   for group,e in edges[row['actual_result']]['groups'].items():
    for metric,value in e.items():row[group+'_edge_'+metric]=value
  ft=dict(np.load(f/'heads/AB_FEATURES.npz'));surface=dict(np.load(f/'AB_SURFACE.npz'));sf=trimesh.Trimesh(surface['V'],surface['F'],process=False).area_faces;selected=read(f/'registration/SELECTED.json');refs=[attach(dict(np.load(f/s['file']))) for s in selected];config18=read(run/'CONFIG018.json')
  for i,s in enumerate(selected):
   own=geo.ownership(refs[1-i],refs[i],config18);area=trimesh.Trimesh(refs[i]['V'],refs[i]['F'],process=False).area_faces;line=next(r for r in all_sources if r['case']==case['id'] and r['source_id']==s['source_id']);line.update(conflict_area_mm2=float(area[own['conflict']].sum()),marginal_area_mm2=0.,retained_merged_area_mm2=float(sf[surface['face_source']==i].sum()),area_scope='A/B frozen legacy: added in021=0; conflict measured on complete native trusted source, retained merged area separate')
  g=read(f/'evaluation/GT.json');side={}
  if not case['id'].startswith('Ip'):
   sys.path.insert(0,str(T8/'code'));import gt008
   _,_,load_gt=gt008._runtime();gt=load_gt(g['GT_identity']);patch=an['plane_patch'](gt['V'],gt['F']);normal=patch[0] if patch else None;plane=np.array(read(f/'heads/BASE.json')['plane'])
   for key,s in g['states'].items():
    T=np.array(s['independent_best']['T']);dot=float((np.linalg.inv(T)[:3,:3]@normal)@plane[:3]) if normal is not None else None;side[key]=dict(normal_dot=dot,score_pose_flipped=dot<0 if dot is not None else None)
  row=dict(case=case['id'],GT_state_orientation=side,baseline_display_same_side=g['side'],all_FIT_max_angle_deg=sel['all_max_angle_deg'],selected_max_angle_deg=sel['selected_max_angle_deg'],FIT_observed_P_N=sum(r['observed_P_N'] for r in sel['rows']),FIT_eligible_arc_frames_N=sum(r['eligible'] for r in sel['rows']),DXY_frozen_FIT_N=sum(r['DXY_frozen'] for r in sel['rows']),DXY_algorithm_FIT_N=sum(r['DXY_algorithm'] for r in sel['rows']),formal_new_CD_area_mm2=0.,semantic_head_arc_status='DXY/segmentation geometric proxy, no anatomical head-stalk labels',visual_limitation='Ip20 shown FIT281/703 includes a few apparent stalk-tip pixels in the cyan gate; preserved as a failed semantic separation, no posthoc tuning' if case['id']=='Ip20_R10_005' else None);audit.append(row)
 table(run/'RESULTS.csv',rows);save(run/'RESULTS.json',rows);table(run/'SOURCE_TABLE.csv',all_sources);save(run/'POSTFREEZE_AUDIT.json',dict(UTC=now(),cases=audit,evaluation_fix='Enforce same preregistered >=24 real arc points/frame in evaluation, not just frame selection. Sparse Is48 arcs yield NaN instead of misleading one-point score. No model, selection, camera or source changed.'));verify(run)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,default=TASK21/'run');main(p.parse_args().run)
