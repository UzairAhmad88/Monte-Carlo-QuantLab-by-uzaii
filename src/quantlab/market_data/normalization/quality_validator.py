"""Provider-independent OHLCV & dataset quality validation (Step 2.5.4).

Zero silent repair, swapping, sorting, or dropping. Uses existing immutable
``DataQualityIssue``, ``QualitySeverity``, and ``ValidationOutcome`` models.
"""

from datetime import datetime, timedelta
from decimal import Decimal
from uuid import UUID, uuid4

from quantlab.schemas import (
    DataQualityIssue,
    QualitySeverity,
    ValidationOutcome,
)

VALIDATOR_VERSION = "1.0.0"
MAX_ISSUES_RECORDED = 10_000
MAX_RAW_VALUE_LENGTH = 128


def _truncate_raw_value(raw: object) -> str | None:
    if raw is None:
        return None
    text = str(raw)
    if len(text) <= MAX_RAW_VALUE_LENGTH:
        return text
    return text[:MAX_RAW_VALUE_LENGTH]


class IssueCollector:
    """Bounded ``DataQualityIssue`` collector with explicit truncation tracking.

    Total counts per severity remain accurate even after ``max_issues_recorded``
    detail rows are stored, and ``issues_truncated=True`` prevents a dataset
    from ever falsely resolving to ``ValidationOutcome.VALID``.
    """

    def __init__(
        self,
        *,
        validation_result_id: UUID,
        max_issues_recorded: int = MAX_ISSUES_RECORDED,
    ) -> None:
        if max_issues_recorded < 1 or max_issues_recorded > MAX_ISSUES_RECORDED:
            raise ValueError(
                f"max_issues_recorded must be within [1, {MAX_ISSUES_RECORDED}]."
            )
        self.validation_result_id = validation_result_id
        self.max_issues_recorded = max_issues_recorded
        self._issues: list[DataQualityIssue] = []
        self.issues_truncated = False
        self.critical_count = 0
        self.high_count = 0
        self.medium_count = 0
        self.low_count = 0
        self.informational_count = 0

    def add(
        self,
        *,
        severity: QualitySeverity,
        rule_code: str,
        message: str,
        row_number: int | None = None,
        field_name: str | None = None,
        raw_value: object = None,
    ) -> None:
        if severity == QualitySeverity.CRITICAL:
            self.critical_count += 1
        elif severity == QualitySeverity.HIGH:
            self.high_count += 1
        elif severity == QualitySeverity.MEDIUM:
            self.medium_count += 1
        elif severity == QualitySeverity.LOW:
            self.low_count += 1
        else:
            self.informational_count += 1

        if len(self._issues) >= self.max_issues_recorded:
            self.issues_truncated = True
            return

        self._issues.append(
            DataQualityIssue(
                id=uuid4(),
                validation_result_id=self.validation_result_id,
                severity=severity,
                rule_code=rule_code,
                row_number=row_number,
                field_name=field_name,
                message=message,
                raw_value=_truncate_raw_value(raw_value),
            )
        )

    @property
    def issues(self) -> tuple[DataQualityIssue, ...]:
        return tuple(self._issues)

    @property
    def total_issue_count(self) -> int:
        return (
            self.critical_count
            + self.high_count
            + self.medium_count
            + self.low_count
            + self.informational_count
        )

    def determine_outcome(self) -> ValidationOutcome:
        """Roll up dataset outcome (never ``VALID`` if truncated with unseen risk)."""
        if self.critical_count > 0:
            return ValidationOutcome.REJECTED
        if self.high_count > 0:
            return ValidationOutcome.QUARANTINED
        if self.issues_truncated:
            return ValidationOutcome.QUARANTINED
        return ValidationOutcome.VALID


def validate_ohlcv_geometry(
    *,
    open_price: Decimal,
    high_price: Decimal,
    low_price: Decimal,
    close_price: Decimal,
    row_number: int,
    collector: IssueCollector,
) -> list[QualitySeverity]:
    """Validate OHLC bar geometry without swapping or repairing values."""
    severities: list[QualitySeverity] = []
    if low_price > high_price:
        collector.add(
            severity=QualitySeverity.CRITICAL,
            rule_code="OHLC_LOW_ABOVE_HIGH",
            message=f"low ({low_price}) exceeds high ({high_price}).",
            row_number=row_number,
            field_name="low",
        )
        severities.append(QualitySeverity.CRITICAL)
    body_max = max(open_price, close_price)
    body_min = min(open_price, close_price)
    if high_price < body_max:
        collector.add(
            severity=QualitySeverity.HIGH,
            rule_code="OHLC_HIGH_BELOW_BODY",
            message=f"high ({high_price}) is below max(open, close) ({body_max}).",
            row_number=row_number,
            field_name="high",
        )
        severities.append(QualitySeverity.HIGH)
    if low_price > body_min:
        collector.add(
            severity=QualitySeverity.HIGH,
            rule_code="OHLC_LOW_ABOVE_BODY",
            message=f"low ({low_price}) is above min(open, close) ({body_min}).",
            row_number=row_number,
            field_name="low",
        )
        severities.append(QualitySeverity.HIGH)
    return severities


def check_uniform_interval_gaps(
    *,
    ordered_timestamps: list[tuple[int, datetime]],
    expected_step: timedelta,
    collector: IssueCollector,
) -> None:
    """Flag interval gaps ONLY on declared uniform-UTC interval series."""
    for idx in range(1, len(ordered_timestamps)):
        prev_row, prev_ts = ordered_timestamps[idx - 1]
        cur_row, cur_ts = ordered_timestamps[idx]
        if cur_ts > prev_ts and (cur_ts - prev_ts) != expected_step:
            collector.add(
                severity=QualitySeverity.LOW,
                rule_code="INTERVAL_GAP",
                message=(
                    f"Gap between row {prev_row} ({prev_ts.isoformat()}) and row {cur_row} "
                    f"({cur_ts.isoformat()}); expected fixed step {expected_step}."
                ),
                row_number=cur_row,
                field_name="ts_utc",
            )
