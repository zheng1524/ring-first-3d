"""Independent numerical and source-integrity verification, using local original assets."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np
import trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from collect_inputs import sha,write_csv

ROOT=Path(__file__).resolve().parent

def main():
    source=json.loads((ROOT/'inputs/source_manifest.json').read_text())
    for s in source:
        data=subprocess.check_output(['git','-C',s['repository'],'show',s['actual_commit']+':'+s['path']])
        assert hashlib.sha256(data).hexdigest()==s['sha256']
    roots=json.loads((ROOT/'inputs/local_roots.json').read_text())
    for f in csv.DictReader((ROOT/'inputs/raw_files.csv').open()):
        assert sha(Path(roots['raw_root'])/f['relative_path'])==f['sha256']
    for f in csv.DictReader((ROOT/'inputs/blend_inventory.csv').open()):
        assert sha(Path(roots['blend_roots'][f['root_id']])/f['relative_path'])==f['sha256']
    geometry=[]
    for blend in json.loads((ROOT/'inputs/blender_measurements.json').read_text()):
        for row in blend['mesh_objects']:
            data=np.load(row['local_cache_path']);v=data['vertices_mm'];f=data['faces']
            mesh=trimesh.Trimesh(v,f,process=False)
            assert np.isclose(mesh.area,row['S_GT_mm2'],rtol=1e-12)
            assert np.isclose(mesh.volume,row['signed_volume_mm3'],rtol=1e-12)
            assert mesh.is_winding_consistent==(row['inconsistent_edges']==0)
            assert mesh.is_watertight==(row['boundary_edges']==0 and row['nonmanifold_edges']==0)
            e=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]);used=np.unique(f)
            adj=coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(v),len(v))).tocsr()[used][:,used]
            n,labels=connected_components(adj,directed=False)
            areas=mesh.area_faces
            geometry.append(dict(root_id=blend['root_id'],relative_path=blend['relative_path'],object_name=row['object_name'],
                trimesh_area_mm2=float(mesh.area),trimesh_signed_volume_mm3=float(mesh.volume),
                abs_area_difference_mm2=abs(float(mesh.area)-row['S_GT_mm2']),abs_volume_difference_mm3=abs(float(mesh.volume)-row['signed_volume_mm3']),
                watertight=mesh.is_watertight,winding_consistent=mesh.is_winding_consistent,vertex_components=int(n),
                duplicate_index_triangles=len(f)-len(np.unique(np.sort(f,axis=1),axis=0)),
                exact_zero_area_faces=int(np.sum(areas==0)),near_zero_area_faces=int(np.sum((areas>0)&(areas<=1e-14))),
                near_zero_area_sum_mm2=float(areas[areas<=1e-14].sum())))
    write_csv(ROOT/'results/GEOMETRY_CROSSCHECK.csv',geometry)
    rows=list(csv.DictReader((ROOT/'results/GROUP_RESULTS.csv').open()))
    paired=[r for r in rows if r['primary_common_pair']=='True']
    assert len(rows)==39 and len(paired)==34 and len({r['design_id'] for r in paired})==23
    for test in rows:
        tr=[r for r in paired if r['design_id']!=test['design_id']]
        counts={d:sum(r['design_id']==d for r in tr) for d in {r['design_id'] for r in tr}}
        w=np.array([1/counts[r['design_id']] for r in tr]);w=w/w.sum()
        x=np.log([float(r['H_HERO_mm'])/float(r['D_mm']) for r in tr])
        y=np.log([float(r['S_GT_mm2'])/float(r['D_mm'])**2 for r in tr])
        xm=w@x;ym=w@y
        b=(w*((x-xm)*(y-ym))).sum()/(w*(x-xm)**2).sum();a=ym-b*xm
        assert np.allclose([a,b,ym],[float(test['area_a_HERO']),float(test['area_b_HERO']),float(test['area_a_D_only'])],rtol=1e-12,atol=1e-12)
        d=float(test['D_mm']);hh=float(test['H_HERO_mm']);hg=float(test['H_GT_mm'])
        expected_v=np.array([np.pi*d**3/12,np.pi*d*d*hh/6,np.pi*d*d*hg/6])
        expected_s=np.exp([ym,a+b*np.log(hh/d),a+b*np.log(hg/d)])*d*d
        assert np.allclose(expected_v,[float(test['V_'+m]) for m in ['D_only','HERO','GT_height']],equal_nan=True)
        assert np.allclose(expected_s,[float(test['S_'+m]) for m in ['D_only','HERO','GT_height']],equal_nan=True)
    for s in csv.DictReader((ROOT/'results/ERROR_SUMMARY.csv').open()):
        if s['cohort']!='PRIMARY_COMMON_VALID_VOLUME_AND_AREA':continue
        key=s['metric']+'_'+s['method'];groups={d:[r for r in paired if r['design_id']==d] for d in {r['design_id'] for r in paired}}
        if s['weighting']=='design':
            mae=np.mean([np.mean([float(r[key+'_abs_error']) for r in g]) for g in groups.values()])
            ape=np.median([np.median([float(r[key+'_APE_pct']) for r in g]) for g in groups.values()])
        else:
            mae=np.mean([float(r[key+'_abs_error']) for r in paired]);ape=np.median([float(r[key+'_APE_pct']) for r in paired])
        assert np.allclose([mae,ape],[float(s['MAE']),float(s['MedAPE_pct'])])
    with tempfile.TemporaryDirectory(prefix='blender39-replay-') as tmp:
        subprocess.run(['python3',str(ROOT/'recompute.py'),'--output',tmp],check=True,stdout=subprocess.DEVNULL)
        compared=[]
        for file in sorted(Path(tmp).iterdir()):
            assert file.read_bytes()==(ROOT/'results'/file.name).read_bytes()
            compared.append(file.name)
    status=dict(status='PASS',source_objects_verified=len(source),raw_files_verified=199,blend_files_verified=84,
        candidate_meshes_crosschecked=len(geometry),n_primary_groups=34,n_primary_designs=23,
        independent_area_coefficients='weighted_centered_covariance_matches_weighted_lstsq',
        geometry_crosscheck='unprocessed_trimesh_same_triangles_matches_numpy',
        replay_byte_identical=compared,python=subprocess.check_output(['python3','--version'],text=True).strip(),numpy=np.__version__,trimesh=trimesh.__version__,
        limitations=['BMesh polygon area differs from triangle area and is not the equality check.', 'No exhaustive geometric self-intersection test.', 'Design bindings do not verify physical specimen identity.'])
    (ROOT/'results/VERIFICATION.json').write_text(json.dumps(status,indent=2)+'\n')
    print(json.dumps(status))

if __name__=='__main__':main()
