"""Tier 2 tests for DataImportJob state machine & migration-file sanity checks."""

from pathlib import Path

import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory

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
        "0004_fx_rate_audit_cols.py",
    ]
    for f in files:
        text = f.read_text(encoding="utf-8")
        assert 'SCHEMA = "quantlab"' in text


def test_alembic_revision_ids_fit_varchar_32_and_graph_is_valid() -> None:
    root = Path(__file__).resolve().parents[2]
    cfg = Config(str(root / "alembic.ini"))
    cfg.set_main_option("script_location", str(root / "alembic"))
    script = ScriptDirectory.from_config(cfg)
    revisions = list(script.walk_revisions())
    rev_ids = [r.revision for r in revisions]

    assert len(rev_ids) == 4
    for rev in revisions:
        assert len(rev.revision) <= 32, (
            f"Revision ID {rev.revision!r} exceeds VARCHAR(32) ({len(rev.revision)} chars)."
        )
        if rev.down_revision is not None:
            assert rev.down_revision in rev_ids, (
                f"Broken down_revision {rev.down_revision!r} on {rev.revision!r}."
            )

    # Walk returns head -> base; reverse for chronological order
    assert list(reversed(rev_ids)) == [
        "0001_initial_market_data_schema",
        "0002_immutability_triggers",
        "0003_role_privileges",
        "0004_fx_rate_audit_cols",
    ]
