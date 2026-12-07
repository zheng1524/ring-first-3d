"""Preregistered output-only D_image reducer; no true target inputs."""
import numpy as np

def compare(a,b):
    va=a[:,:,3]>0;vb=b[:,:,3]>0
    union=va|vb;intersection=va&vb
    u=int(union.sum());i=int(intersection.sum());exclusive=u-i
    texture=np.abs(a[:,:,:3].astype(float)-b[:,:,:3].astype(float)).mean(2)
    term=float(texture[intersection].sum()/255)
    return dict(D_image=(exclusive+term)/u if u else None,
                shape_disagreement=exclusive/u if u else None,
                intersection_texture_MAE_0_255=float(texture[intersection].mean()) if i else None,
                union_pixels=u,intersection_pixels=i,exclusive_pixels=exclusive,
                contour_contribution=exclusive/u if u else None,
                texture_contribution=term/u if u else None,
                dominant='contour' if exclusive>=term else 'texture',
                status='EVALUABLE' if u else 'NOT_EVALUABLE_BOTH_EMPTY')
