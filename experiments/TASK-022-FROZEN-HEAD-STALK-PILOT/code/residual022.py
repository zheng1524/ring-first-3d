"""User correction: unexplained 3D HERO regions, not all cylindrical surface."""
from common022 import *
from connections019 import wall_clusters
from evidence022 import original_wall_faces

def select_unexplained(distance,conflict):
 grow=(np.asarray(distance)>.15)&~np.asarray(conflict);return grow,grow&(distance>.30)

def incremental_depth_support(head,tube,measured,normal,wall):
 combined=np.minimum(head,tube)
 return wall&(abs(head-measured)>.30)&(abs(combined-measured)<=.30)&(tube<head-.01)&(normal>=.7)

def residual_regions(features,body,cfg):
 distance=signed_distance(body,features['P']);mask,seeds=select_unexplained(distance,features['source_conflict']);groups,_=wall_clusters(features,body,cfg,candidate_mask=mask)
 for g in groups:
  ids=g['ids'];g['seed_N']=int(seeds[ids].sum());g['explained_inside_N']=int((distance[ids]<=.15).sum());g['normal_axial_abs_mean']=float(np.mean(abs(features['normal'][ids]@g['axis'])));g['unexplained_excess_integral_mm3']=float(np.sum(features['area_weight'][ids]*np.maximum(distance[ids]-.15,0)));g['status']='PROPOSABLE' if g['status']=='PROPOSABLE' and g['seed_N']>=8 and g['normal_axial_abs_mean']<=.6 else 'PARTIAL_WALL_ONLY';g['distance_median_mm']=float(np.median(distance[ids]));g['distance_P95_mm']=float(np.percentile(distance[ids],95))
 return sorted(groups,key=lambda g:-g['unexplained_excess_integral_mm3']),distance,mask,seeds

def residual_faces(surface,features,ids,body):
 mask=original_wall_faces(surface,features,ids);centers=surface['V'][surface['F']].mean(1);return mask&(signed_distance(body,centers)>.15)

def native_increment(folder):
 rows=[];total=0.;benefit=0.
 for s in ['A','B']:
  d=dict(np.load(folder/(s+'_NATIVE.npz')));valid=d['wall']&(d['depth_HERO']<d['depth_Ring']-.01);gain=incremental_depth_support(d['depth_head'],d['depth_tube'],d['depth_HERO'],d['normal_abs'],valid);old=abs(d['depth_head']-d['depth_HERO']);new=abs(np.minimum(d['depth_head'],d['depth_tube'])-d['depth_HERO']);improve=np.minimum(old,.6)-np.minimum(new,.6);area=float(d['area_weight_mm2'][gain].sum());signed=float(np.sum(d['area_weight_mm2'][valid]*improve[valid]));total+=area;benefit+=signed;rows.append(dict(source=s,new_explained_area_mm2=area,weighted_truncated_depth_gain_mm3=signed,wall_area_mm2=float(d['area_weight_mm2'][valid].sum())));np.savez_compressed(folder/(s+'_INCREMENT.npz'),native_pixel_id=d['native_pixel_id'],original_face_id=d['original_face_id'],gain=gain,old_depth_error_mm=old,new_depth_error_mm=new,area_weight_mm2=d['area_weight_mm2'])
 r=dict(new_explained_area_mm2=total,weighted_truncated_depth_gain_mm3=benefit,sources=rows,rule='same native pixel, old head first-hit error>.30 mm, new head+tube error<=.30 mm and normal>=.7; depth gain truncated at .60 mm; containment alone never counts');save(folder/'INCREMENT.json',r);return r
