"""IO boundary correction outside frozen prediction code. No scientific rule changes."""
from pathlib import Path
import sys,json,hashlib,runpy,copy
CODE_T=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CODE_T/'code'))
import context015 as c
import numpy as np

def install():
    import consume_revision as consumer
    import context003
    import cv2
    old_views=context003.old_views;old_read=consumer.read;old_np_load=np.load;old_imread=cv2.imread
    blocked_arrays=set();blocked_images=set();blocked_dxy=set();indices={};records=[]
    for entry in c.records():
        record=c.read(entry['item']['result']['path'])
        for path in record['source_indices']:
            if path in indices:continue
            idx=c.read(path);filtered=copy.deepcopy(idx);filtered['frames']=[f for f in idx['frames'] if f['role']=='FIT']
            for f in idx['frames']:
                if f['role']=='FIT':continue
                blocked_arrays.update(str(Path(f[k]['path']).resolve()) for k in ('observations_2D','curves'))
                blocked_images.update(str(Path(f[k]['path']).resolve()) for k in ('RGB','Mask'))
                blocked_dxy.add(str(Path(f['DXY']['path']).resolve()))
            dest=c.T/'qa_cache/FIT_ONLY_INDEX'/(hashlib.sha256(path.encode()).hexdigest()[:16]+'.json');dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(json.dumps(filtered,ensure_ascii=False)+'\n');indices[path]=(idx,dest)
    def read_guard(path):
        if str(Path(path).resolve()) in blocked_dxy:return {}
        return old_read(path)
    def arrays_guard(path,*a,**kw):
        if isinstance(path,(str,Path)) and str(Path(path).resolve()) in blocked_arrays:raise AssertionError('HOLDOUT_ARRAY_READ_BEFORE_FREEZE:'+str(path))
        return old_np_load(path,*a,**kw)
    def image_guard(path,*a,**kw):
        if str(Path(path).resolve()) in blocked_images:raise AssertionError('HOLDOUT_IMAGE_READ_BEFORE_FREEZE:'+str(path))
        return old_imread(path,*a,**kw)
    def fit_views(record):
        paths=[indices[p][1] for p in record['source_indices']];adapted=dict(record,source_indices=[str(p) for p in paths],source_index_sha256=[c.sha(p) for p in paths]);frames,sources=old_views(adapted);by={(f['case'],f['id']):f for f in frames};ordered=[]
        for path in record['source_indices']:
            idx=indices[path][0];case=idx['case'];M=np.asarray(record['video_transforms'][case]);cam=old_np_load(idx['camera']['path'])
            for fr in idx['frames']:
                if fr['role']=='FIT':ordered.append(by[case,fr['id']]);continue
                # Identity, calibrated camera and path metadata preserve existing 008 index checks.
                # No HOLDOUT observation array, DXY measurement or image is loaded.
                ordered.append(dict(case=case,id=fr['id'],index=fr['index'],role=fr['role'],C=M@cam['c2w'][fr['index']],K=cam['K'],RGB=fr['RGB']['path'],Mask=fr['Mask']['path'],DXY_record=dict(selected=None),HOLDOUT_observations_deferred=True))
        return ordered,sources
    consumer.read=read_guard;np.load=arrays_guard;cv2.imread=image_guard;context003.old_views=fit_views
    return dict(blocked_observation_arrays_N=len(blocked_arrays),blocked_images_N=len(blocked_images),deferred_DXY_records_N=len(blocked_dxy),source_index_N=len(indices))

def digest(value):
    h=hashlib.sha256()
    def add(x):
        if isinstance(x,np.ndarray):h.update(str(x.dtype).encode());h.update(str(x.shape).encode());h.update(np.ascontiguousarray(x).tobytes())
        elif isinstance(x,dict):
            for k in sorted(x):h.update(str(k).encode());add(x[k])
        elif isinstance(x,(list,tuple)):
            for v in x:add(v)
        else:h.update(repr(x).encode())
    add(value);return h.hexdigest()

def check_inputs():
    from post015 import require_freeze
    require_freeze();expected=[]
    for i in range(11):
        result,_=c.source(i);expected.append(digest(dict(fit=result[2],P0=result[3],P1=result[4])))
    boundary=install();rows=[]
    for i in range(11):
        result,receipt=c.source(i);actual=digest(dict(fit=result[2],P0=result[3],P1=result[4]));assert actual==expected[i],('FIT_INPUT_CHANGED',i,actual,expected[i]);rows.append(dict(index=i,FIT_N=receipt['FIT_N'],HOLDOUT_N=receipt['HOLDOUT_N'],FIT_sources_geometry_sha256=actual,status='EXACT_NUMERICAL_INPUT_MATCH'))
    c.save(c.T/'evidence/HOLDOUT_IO_AUDIT.json',dict(status='PROTOCOL_DEVIATION_DISCLOSED_STRICT_REPLAY_BOUNDARY_VERIFIED',original_run='Frozen legacy consume_revision.load_views eagerly loaded all frame observation arrays before the FIT subset was passed to every prediction stage. No HOLDOUT metrics/images were inspected or used to propose, rank or accept candidates, but literal read-after-freeze requirement was not met.',frozen_POSE_read_flags='HOLDOUT_observations_read=false in POSE.json must be read as no evaluation/selection; literal IO assertion was incorrect. Frozen records retained, this audit supersedes that assertion.',correction='reproduce.sh uses this strict wrapper: FIT-only source indices plus metadata-only HOLDOUT placeholders before freeze; np.load/cv2.imread guards reject held observations. Scientific methods and frozen geometry unchanged.',input_equivalence=rows,boundary=boundary,limitation='Numerical FIT-only input equivalence does not retroactively erase the initial IO protocol deviation. No postfreeze prediction changes or GT tuning.'))
    print('015_STRICT_INPUT_EQUIVALENCE_PASS',flush=True)

if __name__=='__main__':
    if sys.argv[1:] == ['check-inputs']:check_inputs()
    elif sys.argv[1:]==['figures']:
        from post015 import require_freeze
        from visual015 import figures
        require_freeze();figures()
    else:
        stage=sys.argv[1]
        if not (c.T/'PREDICTION_FREEZE.json').exists():install()
        sys.argv[0]=str(CODE_T/'code/run015.py');runpy.run_path(sys.argv[0],run_name='__main__')
        audit=c.T/'evidence/HOLDOUT_IO_AUDIT.json'
        if audit.exists() and stage=='report':
            p=c.T/'TECHNICAL_REPORT.md';text=p.read_text();text=text.replace('全部11配置冻结后才读取HOLDOUT观测与GT。','全部11配置冻结后才执行HOLDOUT与GT评价；旧加载器在冻结前预加载过HOLDOUT数组，未送入预测，但不满足严格的读取时序要求。')
            text+='\n## 必须保留的I/O流程偏差\n\n原始015运行的旧consume_revision.load_views在筛选FIT前预加载了HOLDOUT观测数组。所有实际预测输入、排序与验收仅使用FIT，未查看HOLDOUT指标，也未用GT调参；但不能声称严格满足“冻结后才读取HOLDOUT”。冻结POSE.json中的对应read=false标志并非字面I/O事实，本节及evidence/HOLDOUT_IO_AUDIT.json予以纠正，原记录不改。\n\n已提供qa/strict_entry015.py并接入reproduce.sh：冻结前使用FIT-only索引和仅含身份/相机元数据的HOLDOUT占位，np.load/cv2.imread遇HOLDOUT观测即拒绝。冻结后，对11配置分别比较旧入口与严格入口，全部FIT、HERO来源、P0/P1数值输入哈希完全一致。这支持预测输入隔离，不能追溯抹去原运行的I/O偏差；本报告须连同该限制解释。\n'
            p.write_text(text)
            from final_report015 import enhance
            enhance()
        if audit.exists() and stage=='verify':
            p=c.T/'evidence/FINAL_VERIFICATION.json';d=json.loads(p.read_text());d['status']='PASS_CHECKS_WITH_IO_PROTOCOL_DEVIATION';d['HOLDOUT_IO_audit']=str(audit);d['strict_replay_FIT_input_equivalence']='PASS_ALL_11';c.save(p,d)
