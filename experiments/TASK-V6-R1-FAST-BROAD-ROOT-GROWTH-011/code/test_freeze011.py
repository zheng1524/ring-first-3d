import pytest
import json
from pathlib import Path

from freeze011 import validate_cohort
from gt011 import require_freeze


def test_freeze_rejects_missing_config_or_duplicate_physical_group():
    rows = [dict(index=3, group='A'),dict(index=4, group='A'),
            dict(index=2, group='B'),dict(index=1, group='C')]
    validate_cohort(rows)
    with pytest.raises(ValueError, match='COHORT'):
        validate_cohort(rows[:-1])
    with pytest.raises(ValueError, match='GROUP'):
        validate_cohort([dict(index=i, group='A') for i in (3,4,2,1)])


def test_gt_evaluation_requires_prediction_freeze(tmp_path):
    with pytest.raises(ValueError, match='PREDICTION_FREEZE_REQUIRED'):
        require_freeze(tmp_path)


def test_frozen_manifest_exposes_008_parent_key_for_reused_gt_evaluator():
    path = Path(__file__).resolve().parents[1] / 'PREDICTION_FREEZE.json'
    record = json.loads(path.read_text())
    assert record['parent_freeze_sha256'] == record['source_008_freeze_sha256']
