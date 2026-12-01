"""Task completion assertions; no hidden data changes or scientific acceptance promotion."""
from common017 import *
import argparse
import subprocess

def main(run,reference=None):
    freeze=read(run/'PREDICTION_FREEZE.json');inputs=read(run/'INPUT_FREEZE.json')
    assert all(sha(run/p)==v for p,v in freeze['files'].items())
    assert all(sha(p)==v for p,v in inputs['source_hashes'].items())
    assert all(sha(run/'input'/p)==v for p,v in inputs['public_files'].items())
    meta=read(run/'input/MANIFEST.json');assert len(meta['frames'])==2 and all(f['role']=='FIT' for f in meta['frames'])
    audit=read(run/'prediction/IO_AUDIT.json')
    assert not any('/evaluation_only/' in p or str(SOURCE) in p for p in audit['accesses'])
    geo=read(run/'evaluation/GEOMETRY.json');held=read(run/'evaluation/HOLDOUT_SUMMARY.json');protocol=read(run/'evaluation/EVALUATION_PROTOCOL.json')
    assert protocol['stable_fit_material_overlap_N']==[0,0]
    assert len({r['overlap_common_N'] for r in geo})==1
    assert len({r['common_N'] for r in held})==1 and len({r['local_common_N'] for r in held})==1
    for r in held:
        assert r['covered_N']+r['missing_N']==r['domain_N']
        assert r['local_covered_N']+r['local_missing_N']==r['local_domain_N']
    domain=np.load(run/'prediction/DOMAINS.npz')
    for key in ['A','B']:
        assert not (domain[key+'_fit']&domain[key+'_validation']).any()
    meshes=[dict(np.load(run/'prediction'/(r['route']+'_SURFACE.npz'))) for r in geo]
    assert all(np.array_equal(m['F'],meshes[0]['F']) for m in meshes)
    for m in meshes:
        assert np.isfinite(m['V']).all() and m['F'].min()>=0 and m['F'].max()<len(m['V'])
        assert set(m['face_source'])=={0,1}
    # Exercise the real Python open audit hook in isolated processes, before I/O.
    scripts=[]
    for path in [str(SOURCE/'private/TARGET.npz'),str(run.resolve()/'evaluation_only/B_clean.npz')]:
        script='from predict017 import *\nguarded_prediction_io(Path('+repr(str(run.resolve()))+'))\ntry:\n open('+repr(path)+',"rb")\nexcept ValueError as e:\n assert "PREDICTOR_FORBIDDEN" in str(e)\nelse:\n raise AssertionError("GUARD_BYPASSED")\n'
        subprocess.run([sys.executable,'-c',script],cwd=TASK/'code',check=True);scripts.append(path)
    comparisons={}
    if reference:
        for p in sorted((run/'prediction').glob('*.npz')):
            a=np.load(p);b=np.load(reference/'prediction'/p.name)
            assert set(a.files)==set(b.files)
            for k in a.files:np.testing.assert_array_equal(a[k],b[k])
            comparisons[p.name]='EXACT_ARRAY_EQUAL'
        for p in ['GEOMETRY.csv','HOLDOUT_FRAMES.csv','HOLDOUT_SUMMARY.csv']:
            assert (run/'evaluation'/p).read_bytes()==(reference/'evaluation'/p).read_bytes()
            comparisons[p]='BYTE_EQUAL'
    save(run/'VERIFICATION.json',dict(status='PASS',prediction_files=len(freeze['files']),original_source_hashes=len(inputs['source_hashes']),public_input_hashes=len(inputs['public_files']),actual_open_guard_tests=scripts,shared_topology=True,no_stalk_fit_pixels=True,common_domains=True,reproduction=comparisons,reused_code=REUSE))
    print('TASK017 verification PASS',len(comparisons),'reproduction checks')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--reference',type=Path);a=p.parse_args();main(a.run,a.reference)
