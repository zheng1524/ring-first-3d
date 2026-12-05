"""Explicit design bindings from independent directory inventory plus recorded corrections.

Old GT heights are crosschecks only; never used as extraction input or model target.
"""
import csv
import hashlib
import json
from pathlib import Path
import re
from collect_inputs import write_csv, sha

ROOT=Path(__file__).resolve().parent
CHOICES={
 ('IIa','4.5'):('original','02a-4.5-1'), ('IIa','5.2'):('original','02a-5.2-1.1'),
 ('IIa','9.5'):('original','02a-9.5-1.5'), ('IIa','14'):('original','02a-14-1.6'),
 ('IIa','22'):('original','02a-22-4.4'), ('Is','6.5'):('new','02a-6.5'),
 ('Ip','2.9'):('original','01p-2.8-'), ('Ip','4'):('original','01p-4-'),
 ('Ip','6.2'):('original','01p-6.2-'), ('Ip','12'):('original','01p-12-'),
 ('Ip','20'):('original','01p-20-'),
 ('Ip','4.7'):('new','01p-4.7-（50.4、47.9、70.7）'),
 ('Ip','5.6'):('new','01p-5.6-（5.72、5.63、7.41）'),
 ('Ip','6.4'):('new','01p-6.4-（6.4、6.45、7.84）'),
 ('Ip','7.1'):('new','01p-7.1-（7.1、7.1、9.13）'),
 ('Ip','8.8'):('new','01p-8.8-（8.8、8.78、10.2）'),
 ('Ip','9.7'):('new','01p-9.7-（9.7、9.65、11.8）'),
 ('Ip','10.3'):('new','01p-10.3-（10.3、10.3、12.7）'),
 ('Is','4.8'):('original','01s-4.8-1.8'), ('Is','7'):('original','01s-7-2.34'),
 ('Is','8.8'):('original','01s-8.8-8.8-3.52'), ('Is','9.79'):('original','01s-9.79mm-3.92mm'),
 ('Is','10.5'):('original','01s-10.5-3.7'), ('Is','14'):('new','01s-14'),
 ('Is','18'):('original','01s-18-6.99'),
}

def main():
    dest=ROOT/'inputs'
    groups=list(csv.DictReader((dest/'raw_groups.csv').open()))
    dxy={r['group_id']:r for r in csv.DictReader((dest/'dxy.csv').open())}
    assert set(dxy)=={r['group'] for r in groups} and len(groups)==39
    blends={(r['root_id'],r['relative_path']):r for r in json.loads((dest/'blender_measurements.json').read_text())}
    rows=[]
    for g in groups:
        group=g['group'];m=re.fullmatch(r'GP_(Ip|Is|IIa)_([\d.]+)mm_closed_(R\d+)_single_refY',group)
        paris,size,ring=m.groups(); key=(paris,format(float(size),'g'))
        root,folder=CHOICES[key]; rel=folder+'/息肉.blend'; blend=blends[root,rel]
        assert len(blend['mesh_objects'])==1
        obj=blend['mesh_objects'][0]
        reason='Raw-name morphology/size matches unique named author design; evaluated dimensions checked; original mesh scale retained.'
        if key==('Is','6.5'):
            reason='Recorded Is->IIa correction; newdata acquisition uses IIa6.5; newdata voxel metadata (5.2,6.5,1.43 mm) matches new/02a-6.5. Reject original/02a-6.5-1.3 (6.5,6.5,1.3 mm) as different design.'
        if key==('Ip','2.9'):
            reason='Recorded user-linked Ip2.9->Ip2.8 correction; only named Ip2.8 author candidate; 2.8 x 2.8 x 3.05 mm; independent source-copy SHA256 agrees.'
        if key==('Is','9.79'):
            reason+=' Author folder uses 9.79, measured XY extent is 9.799997 mm; no nominal rescale.'
        if key in [('Ip','4.7'),('Ip','5.6')]:
            reason+=' Directory nominal size differs from evaluated dimensions; retain measured dimensions and record discrepancy.'
        rows.append(dict(group=group,display_group=dxy[group]['display_group'],ring=ring,design_id=root+':'+folder,
                         root_id=root,blend_relative_path=rel,blend_sha256=blend['sha256'],object_name=obj['object_name'],
                         identity_status='DESIGN_MATCH_CORROBORATED',physical_specimen_identity='NOT_VERIFIED',identity_reason=reason))
    write_csv(dest/'design_bindings.csv',rows)
    # Publish small excerpts of the modeling/acquisition trail, with source-level hashes.
    sources=[
      Path('/home/liu/polyp_research/result/dependencies/newdata/voxel_meta/02a-6.5.json'),
      Path('/home/liu/polyp_research/result/dependencies/newdata/single_view_measurements.csv'),
      Path('/home/liu/polyp_research/experiments/v9_mid_clinical_repeatability_20261014/inputs/GT39_corrected_mapping.csv'),
    ]
    records=[]
    for path in sources:
        lines=path.read_text().splitlines()
        selected=[dict(line_number=i+1,text=line) for i,line in enumerate(lines) if path.suffix=='.json' or i==0 or '6.5' in line or '2.9mm' in line]
        records.append(dict(path=str(path),sha256=sha(path),role='crosscheck_of_recorded_correction' if 'GT39' in path.name else 'acquisition_or_modeling_record',selected_lines=selected))
    copy=Path('/home/liu/polyp_research/01p型/01p-2.8-/息肉.blend')
    records.append(dict(path=str(copy),sha256=sha(copy),role='independent_location_author_file_crosscheck'))
    (dest/'identity_evidence.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
    print('bound',len(rows),'groups;',len(set(x['design_id'] for x in rows)),'designs')

if __name__=='__main__':main()
