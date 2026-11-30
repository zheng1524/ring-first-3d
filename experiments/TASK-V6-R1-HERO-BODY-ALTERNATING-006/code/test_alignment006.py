import numpy as np
import alignment006 as a

def test_body_target_changes_field_and_is_bounded():
 uv=np.stack(np.meshgrid(np.linspace(-1,1,8),np.linspace(-1,1,8)),axis=-1).reshape(-1,2)
 d=np.zeros(len(uv));valid=np.ones(len(uv),bool)
 x,_,_=a.fit_field(uv,d,valid,allow_patch=True)
 y,pars,info=a.fit_field(uv,.3+.12*uv[:,0],valid,allow_patch=True)
 assert np.max(abs(x))<1e-9
 assert np.mean(y)>.05 and np.max(abs(y))<=.2+1e-8
 assert info['steps']>0 and info['Body_target_read']
 assert np.std(y)>.005
 assert np.allclose(y,a.apply_field(uv,pars))

def test_missing_not_used_and_nan_target_not_propagated():
 uv=np.stack(np.meshgrid(np.linspace(-1,1,5),np.linspace(-1,1,5)),axis=-1).reshape(-1,2)
 target=np.full(len(uv),.2);valid=np.arange(len(uv))%2==0;target[~valid]=np.nan
 field,pars,info=a.fit_field(uv,target,valid,allow_patch=True)
 assert np.isfinite(field).all() and info['valid_N']==int(valid.sum())
 target[~valid]=1e6
 field2,_,_=a.fit_field(uv,target,valid,allow_patch=True)
 assert np.allclose(field,field2)

def test_aligned_measurements_do_not_mutate_raw_and_keep_sample_ids():
 raw=np.array([2.,3.,4.]);ids=np.array([8,10,20]);data={'sources':[{'D':raw,'native_pixel_id':ids}]}
 out=a.aligned_data(data,[np.array([.1,0.,-.1])])
 assert np.array_equal(raw,[2.,3.,4.])
 assert np.allclose(out['sources'][0]['D'],[2.1,3.,3.9])
 assert np.array_equal(out['sources'][0]['native_pixel_id'],ids)
 assert not np.shares_memory(raw,out['sources'][0]['D'])

def test_full_mesh_backtracking_scale_is_identical_to_sample_field():
 uv=np.stack(np.meshgrid(np.linspace(-1,1,5),np.linspace(-1,1,5)),axis=-1).reshape(-1,2)
 field,pars,_=a.fit_field(uv,np.full(25,.3),np.ones(25,bool))
 pars['accepted_scale']=.25
 assert np.allclose(a.apply_field(uv,pars),field*.25)
