"""Controlled DataImportJob lifecycle state machine & transition guards (ADR-018)."""

from quantlab.schemas.enums import ImportJobStatus

ALLOWED_JOB_TRANSITIONS: dict[ImportJobStatus, frozenset[ImportJobStatus]] = {
    ImportJobStatus.PENDING: frozenset(
        {ImportJobStatus.RUNNING, ImportJobStatus.FAILED}
    ),
    ImportJobStatus.RUNNING: frozenset(
        {
            ImportJobStatus.RUNNING,  # stale-lease reclaim or in-flight counter update
            ImportJobStatus.COMPLETED,
            ImportJobStatus.QUARANTINED,
            ImportJobStatus.FAILED,
        }
    ),
    ImportJobStatus.COMPLETED: frozenset(),
    ImportJobStatus.QUARANTINED: frozenset(),
    ImportJobStatus.FAILED: frozenset(),
}

TERMINAL_JOB_STATUSES: frozenset[ImportJobStatus] = frozenset(
    {
        ImportJobStatus.COMPLETED,
        ImportJobStatus.QUARANTINED,
        ImportJobStatus.FAILED,
    }
)


class InvalidJobTransitionError(ValueError):
    """Raised when an attempted ``DataImportJob`` lifecycle transition is prohibited."""


def validate_job_transition(
    current: ImportJobStatus,
    target: ImportJobStatus,
) -> None:
    """Validate that transitioning from ``current`` to ``target`` is permitted."""
    allowed = ALLOWED_JOB_TRANSITIONS.get(current, frozenset())
    if target not in allowed:
        raise InvalidJobTransitionError(
            f"Invalid DataImportJob transition: {current.value!r} -> {target.value!r}."
        )
