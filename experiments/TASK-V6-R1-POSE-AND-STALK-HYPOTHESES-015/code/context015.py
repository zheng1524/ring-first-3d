"""015 adapter boundary. All frozen upstream source files are read-only."""
from pathlib import Path
import sys,os,json,time,hashlib,csv
T=Path(os.environ.get('TASK015_OUTPUT_ROOT',Path(__file__).resolve().parents[1])).resolve()
CODE_T=Path(__file__).resolve().parents[1];W=CODE_T.parents[1]
if str(T).startswith(('/home/liu/new-polyp-dxy','/home/liu/polyp_research')):raise ValueError('UPSTREAM_OUTPUT_FORBIDDEN')
T14=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-R1-LOCAL-014/experiments/TASK-V6-R1-LOCAL-BODY-AND-STALK-014')
sys.path.insert(0,str(T14/'code'))
import context014 as previous
from context014 import ENV,records,sha,torch,np,growth,normalize_body,read
from contracts015 import *
from sweep007 import _json
BASE='d01bed13954c3ba69d65e5f0386a5b978638d761'

def save(path,value):
    path=Path(path).resolve();assert T in path.parents,'015_OUTPUT_BOUNDARY';path.parent.mkdir(parents=True,exist_ok=True);_json(path,value)
def table(path,rows):
    assert T in Path(path).resolve().parents
    previous.prior.table(path,rows)
def folder(i):
    item=records()[i]['item'];return T/'runs'/item['group']/item['configuration']
def oldfolder(i):
    item=records()[i]['item'];return T14/'runs'/item['group']/item['configuration']
def mutable():assert not (T/'PREDICTION_FREEZE.json').exists(),'PREDICTIONS_FROZEN'
def source(i):
    result,receipt=previous.source(i);old=read(oldfolder(i)/'SOURCE.json')
    for k in ('P0_sha256','P1_sha256','ANCHORS_sha256','coordinate_frame','source_008_code_key','screen_decision'):assert receipt[k]==old[k],k
    receipt.update(source014_path=str(oldfolder(i)/'SOURCE.json'),source014_sha256=sha(oldfolder(i)/'SOURCE.json'),base_commit=BASE)
    return result,receipt

def prepare(i,native=False,write=True):
    result,receipt=source(i);item,data,fit,p0,p1,upstream,pnative=result
    ledger=read(oldfolder(i)/'FRAMES.json');by={(r['video'],r.get('frame_id')):r for r in ledger['rows'] if r.get('selected014')}
    frames=[]
    for f in fit['frames']:
        r=by[(f['case'],f['id'])]
        for k,path in [('RGB',f['RGB']),('Mask',f['Mask']),('curves',r['curves_path'])]:assert sha(path)==r[k+'_sha256']
        frames.append(dict(f,P_full=np.asarray(np.load(r['curves_path'])['P']),source014=r))
    fit=dict(fit,frames=frames,body=p1);ev=growth.evidence_for(fit,p1,native)
    anchors=read(oldfolder(i)/'ANCHORS014.json')
    if write:
        mutable();save(folder(i)/'SOURCE.json',receipt);save(folder(i)/'FRAMES.json',ledger)
    return item,data,fit,p0,p1,receipt,ev,anchors

growth.save=save

# A one/two-pixel connected contour has no usable boundary samples. The legacy
# concatenation raises on this nonempty list of empty-eligible curves. Preserve its
# explicit empty-boundary semantics, including the original compatibility penalty.
import projection_gate as _pg
from ring_first_3d.contour_guided import correspondence as _corr
_original_boundary=_corr.target_boundary

def safe_target_boundary(labels,max_samples=512):
    import cv2
    curves=cv2.findContours((np.asarray(labels)==1).astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0]
    if curves and not any(len(c)>2 for c in curves):return np.empty((0,2)),np.empty((0,2)),np.empty(0,bool)
    return _original_boundary(labels,max_samples)
_corr.target_boundary=safe_target_boundary
_pg.target_boundary=safe_target_boundary
