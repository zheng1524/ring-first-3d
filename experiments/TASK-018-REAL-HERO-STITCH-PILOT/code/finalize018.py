"""Reproducible post-freeze review labels; never alter predicted mesh geometry."""
from geometry018 import *
import argparse

def annotate(folder,row,destination=None):
    dest=folder/'delivery' if destination is None else destination;dest.mkdir(parents=True,exist_ok=True)
    m=np.load(folder/'prediction/STITCH_FIRST_surface.npz');v=np.load(folder/'evaluation/STITCH_FIRST_UNIQUE_VOTES.npz');ids=np.flatnonzero(m['face_region']==1)
    np.savez_compressed(dest/'UNIQUE_SUPPORT_AUDIT.npz',original_face_id=np.repeat(m['original_face_id'][ids],3),source=np.repeat(m['face_source'][ids],3),**dict(v))
    save(dest/'REVIEW_STATUS.json',dict(status='PARTIAL_ALIGNMENT_SEPARATE_CONFLICT_PATCHES_RETAINED',supersedes_interpretation='SURFACE.json status describes optimizer budget only; it is not scientific acceptance',case=row['case'],seam_validation_MAE_mm=row['STITCH_FIRST_seam_MAE_mm'],supported_unique_area_mm2=row['STITCH_FIRST_holdout_supported_no_negative_area_mm2'],contradicted_unique_area_mm2=row['STITCH_FIRST_holdout_contradicted_area_mm2'],known_background_pixels=row['STITCH_FIRST_known_background_excess_N'],postfreeze_annotations_only=True,no_HOLDOUT_based_geometry_filtering=True,unobserved_backside_completed=False,real_GT_accuracy='NOT_EVALUABLE'))

def main(run):
    frozen=read(run/'PREDICTION_FREEZE.json')
    assert all(sha(run/p)==h for p,h in frozen['files'].items())
    for row in read(run/'SUMMARY.json'):
        if row['status']=='EVALUATED':annotate(run/row['case'],row)
    assert all(sha(run/p)==h for p,h in frozen['files'].items())
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);main(p.parse_args().run)
