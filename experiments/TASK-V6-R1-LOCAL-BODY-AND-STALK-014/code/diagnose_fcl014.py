from context014 import *
import trimesh
s,_=source(4);fit=s[2];p1=s[4];first=read(folder(4)/'FIRST.json');row=next(r for r in first['candidates'] if r['arm']=='BODY' and r['region']==0 and r['variant']==3)
# Inspect the actual native-shortlisted path if present.
for p in (folder(4)/'region_00').glob('BODY_*/NATIVE.json'):
 row=read(p)
b=dict(np.load(row['candidate_path']));results=[]
for video,cad in fit['video_cads'].items():
 manager=trimesh.collision.CollisionManager();manager.add_object('CAD',trimesh.Trimesh(cad['V'],cad['F'],process=False))
 for name,body in [('P1',p1),('candidate',b)]:
  collision,raw=manager.in_collision_single(trimesh.Trimesh(body['V'],body['F_solid'],process=False),return_data=True)
  invalid=[]
  for c in raw:
   other=next(n for n in c.names if n!='CAD');fi=int(c.index(other));ci=int(c.index('CAD'))
   if fi<0 or fi>=len(body['F_solid']) or ci<0 or ci>=len(cad['F']):invalid.append(dict(body_face=fi,cad_face=ci,depth_mm=float(c.depth),point_mm=c.point))
  results.append(dict(video=video,geometry=name,collision=collision,raw_contact_N=len(raw),invalid_N=len(invalid),invalid_examples=invalid[:10],body_face_N=len(body['F_solid']),cad_face_N=len(cad['F'])))
save(T/'evidence/FCL_INVALID_FACE_DIAGNOSIS.json',dict(results=results,policy='Invalid independent contact IDs cannot authorize a candidate; preserve failure and P1 fallback'))
print([(r['geometry'],r['raw_contact_N'],r['invalid_N']) for r in results])
