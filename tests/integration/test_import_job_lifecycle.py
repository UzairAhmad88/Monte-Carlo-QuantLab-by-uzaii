"""Tier 2 tests for DataImportJob state machine & migration-file sanity checks."""

from pathlib import Path

import pytest

from quantlab.api.db.lifecycle import InvalidJobTransitionError, validate_job_transition
from quantlab.schemas.enums import ImportJobStatus


@pytest.mark.parametrize(
    ("current", "target"),
    [
        (ImportJobStatus.PENDING, ImportJobStatus.RUNNING),
        (ImportJobStatus.PENDING, ImportJobStatus.FAILED),
        (ImportJobStatus.RUNNING, ImportJobStatus.RUNNING),
        (ImportJobStatus.RUNNING, ImportJobStatus.COMPLETED),
        (ImportJobStatus.RUNNING, ImportJobStatus.QUARANTINED),
        (ImportJobStatus.RUNNING, ImportJobStatus.FAILED),
    ],
)
def test_allowed_import_job_transitions(
    current: ImportJobStatus, target: ImportJobStatus
) -> None:
    validate_job_transition(current, target)


@pytest.mark.parametrize(
    ("current", "target"),
    [
        (ImportJobStatus.PENDING, ImportJobStatus.COMPLETED),
        (ImportJobStatus.PENDING, ImportJobStatus.QUARANTINED),
        (ImportJobStatus.COMPLETED, ImportJobStatus.RUNNING),
        (ImportJobStatus.COMPLETED, ImportJobStatus.FAILED),
        (ImportJobStatus.QUARANTINED, ImportJobStatus.RUNNING),
        (ImportJobStatus.FAILED, ImportJobStatus.RUNNING),
        (ImportJobStatus.FAILED, ImportJobStatus.PENDING),
    ],
)
def test_prohibited_import_job_transitions_rejected(
    current: ImportJobStatus, target: ImportJobStatus
) -> None:
    with pytest.raises(InvalidJobTransitionError):
        validate_job_transition(current, target)


def test_alembic_revision_chain_and_schema_qualification() -> None:
    root = Path(__file__).resolve().parents[2]
    versions_dir = root / "alembic" / "versions"
    files = sorted(versions_dir.glob("000*.py"))
    assert [f.name for f in files] == [
        "0001_initial_market_data_schema.py",
        "0002_immutability_triggers_and_guards.py",
        "0003_role_privileges.py",
    ]
    for f in files:
        text = f.read_text(encoding="utf-8")
        assert 'SCHEMA = "quantlab"' in text
