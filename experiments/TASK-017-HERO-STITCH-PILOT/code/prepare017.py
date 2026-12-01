"""FIT-only selection followed by one sealed perturbation; no target/heldout arrays."""
from common017 import *
import shutil
import argparse

def main(out):
    out.mkdir(parents=True,exist_ok=False)
    manifest=read(SOURCE/'public/SCENE.json')
    fits=[f for f in manifest['frames'] if f['role']=='FIT']
    p1=dict(np.load(SOURCE/'public/P1.npz'));ps=scene(p1['V'],p1['F'])
    meshes=[];scenes=[];features=[];rows=[]
    for f in fits:
        m,z,labels=load_fit(f);K,C=np.asarray(f['K']),np.asarray(f['C']);uv=m['uv']
        pd=cast(ps,uv,K,C)[0];d=z[uv[:,1],uv[:,0]]
        feature=(~np.isfinite(pd)|(np.abs(pd-d)>.15))&~stable_mask(m,z.shape)
        meshes.append(m);scenes.append(scene(m['V'],m['F']));features.append(feature)
        rows.append(dict(frame=f['original_id'],pixels=len(uv),observed_lower_feature_N=int(feature.sum()),stable_N=int(stable_mask(m,z.shape).sum())))
    pairs=[]
    for a in range(len(fits)):
        for b in range(len(fits)):
            if a==b:continue
            fa,fb=fits[a],fits[b];mb=meshes[b];Cb=np.asarray(fb['C']);Ca=np.asarray(fa['C']);K=np.asarray(fb['K'])
            angle=np.degrees(np.arccos(np.clip(Ca[:3,2]@Cb[:3,2],-1,1)))
            if angle<5:continue
            az=cast(scenes[a],mb['uv'],K,Cb)[0];bz=project(mb['V'],K,Cb)[1]
            overlap=np.isfinite(az)&(np.abs(az-bz)<.08)
            stable=stable_mask(mb,(360,640))
            unique_feature=features[b]&~overlap
            score=int(unique_feature.sum())*float((overlap&stable).sum()/max(1,stable.sum()))
            if (overlap&stable).sum()<500:continue
            pairs.append(dict(a=a,b=b,A=fa['original_id'],B=fb['original_id'],direction_deg=float(angle),overlap_stable_N=int((overlap&stable).sum()),B_unique_feature_N=int(unique_feature.sum()),B_feature_N=int(features[b].sum()),A_feature_N=int(features[a].sum()),score=score))
    pairs.sort(key=lambda x:(-x['score'],x['a'],x['b']))
    assert pairs and pairs[0]['B_unique_feature_N']>20,'NO_COMPLEMENTARY_PAIR'
    selected=pairs[0];chosen=[fits[selected[k]] for k in ['a','b']]
    save(out/'SELECTION.json',dict(selected=selected,rule='FIT only: maximize B lower observed-vs-P1 feature pixels not seen by A, weighted by stable overlap; angle>=5deg, stable overlap>=500; fixed .15/.08 mm thresholds; deterministic ties',candidates=pairs,frame_stats=rows,GT_used=False))
    table(out/'CANDIDATES.csv',pairs)
    private=out/'evaluation_only';private.mkdir()
    public=out/'input';public.mkdir()
    shutil.copy2(SOURCE/'public/P1.npz',public/'P1.npz');shutil.copy2(SOURCE/'public/RING.npz',public/'RING.npz')
    save(private/'SOURCE_SCENE.json',manifest)
    public_frames=[];hashes={str(SOURCE/'public/SCENE.json'):sha(SOURCE/'public/SCENE.json')}
    for key,f in zip(['A','B'],chosen):
        m,z,labels=load_fit(f)
        for field in ['RGB','Mask','native_depth']:hashes[f[field]]=sha(f[field])
        delta=0. if key=='A' else .8
        # Generator owns the clean observation and amplitude; predictor only sees these copies.
        np.savez_compressed(private/(key+'_clean.npz'),depth_mm=z)
        zp=z.copy();zp[labels==1]+=delta
        np.savez_compressed(public/(key+'.npz'),depth_mm=zp,labels=labels)
        shutil.copy2(f['RGB'],public/(key+'.png'))
        ff={k:f[k] for k in ['id','case','index','raw_frame','original_id','role','real_source_role','synthetic_split','K','C']}
        ff.update(name=key,observation=key+'.npz',rgb=key+'.png')
        public_frames.append(ff)
    save(private/'PERTURBATION.json',dict(source='B',added_axial_mm=.8,reason='0.8mm is 14.3% of Ring center radius and within ±1.5mm correction budget; predeclared in implementation plan; no sweep'))
    config=dict(axial_bound_mm=1.5,global_translation_bound_mm=.15,overlap_depth_gate_mm=1.5,normal_dot_min=.9,stable_boundary_px=6,stable_world_z_quantile=.5,dedup_tolerance_mm=.08,holdout_block_px=8,missing_penalty='report separately, never zero fill')
    save(public/'CONFIG.json',config)
    save(public/'MANIFEST.json',dict(scene=manifest['name'],physical_placement_ID='IP88_A',depth_kind=manifest['depth_kind'],frames=public_frames,prior_corrections_mm=[0.,0.],GT_access=False))
    for name in ['P1.npz','RING.npz']:hashes[str(SOURCE/'public'/name)]=sha(SOURCE/'public'/name)
    save(out/'INPUT_FREEZE.json',dict(source_hashes=hashes,public_files={p.name:sha(p) for p in sorted(public.iterdir())},reused_code=REUSE,base_commit=BASE))
    print(json.dumps(selected,indent=2),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);main(p.parse_args().out)
