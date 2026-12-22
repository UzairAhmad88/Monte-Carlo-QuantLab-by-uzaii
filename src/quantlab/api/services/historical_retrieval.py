"""Three-mode historical retrieval service with dynamic 5-gate eligibility (Step 2.6).

Modes:
1. ``get_raw_observations`` — audit/inspection (includes quarantined/rejected rows).
2. ``get_validated_observations`` — joins latest append-only validation + summary.
3. ``get_analytically_eligible_series`` — enforces all 5 gates dynamically; excludes
   quarantined/rejected observations; returns pure Pydantic ``HistoricalTimeSeries``.
"""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy.orm import Session, sessionmaker

from quantlab.api.db.mappers import (
    observation_to_schema,
    validation_result_to_schema,
)
from quantlab.api.db.repositories import (
    DatasetRepository,
    ObservationRepository,
    ReferenceRepository,
    ValidationRepository,
)
from quantlab.market_data.normalization.service import (
    EligibilityDecision,
    evaluate_analytical_eligibility,
)
from quantlab.schemas import (
    AvailabilityStatus,
    BarConventionStatus,
    DataOrigin,
    HistoricalTimeSeries,
    LicenceStatus,
    OhlcvObservation,
    TemporalClass,
    ValidationOutcome,
    ValidationResult,
)


@dataclass(frozen=True)
class ValidatedDatasetView:
    dataset_id: UUID
    latest_validation: ValidationResult | None
    issues_truncated: bool
    eligibility: EligibilityDecision
    observations: tuple[OhlcvObservation, ...]


class HistoricalRetrievalService:
    """Enforces ADR-016 / ADR-018 retrieval boundaries without leaking ORM objects."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def get_raw_observations(
        self,
        dataset_id: UUID,
        *,
        limit: int = 1_000,
        after_source_row: int | None = None,
    ) -> tuple[OhlcvObservation, ...]:
        """Raw audit read — may include quarantined/rejected rows (not for analytics)."""
        with self._session_factory() as session:
            models = ObservationRepository(session).list_raw(
                dataset_id, limit=limit, after_source_row=after_source_row
            )
            return tuple(observation_to_schema(m) for m in models)

    def _evaluate_dataset_eligibility(
        self, session: Session, dataset_id: UUID
    ) -> tuple[ValidationResult | None, bool, EligibilityDecision, DataOrigin, TemporalClass, bool, UUID]:
        ds = DatasetRepository(session).get_by_id(dataset_id)
        if ds is None:
            raise LookupError(f"Dataset {dataset_id} not found.")
        ref_repo = ReferenceRepository(session)
        provider = ref_repo.get_provider_by_id(ds.provider_id)
        instrument = ref_repo.get_instrument_by_id(ds.instrument_id)
        if provider is None or instrument is None:
            raise LookupError(f"Missing provider or instrument metadata for dataset {dataset_id}.")

        latest_pair = ValidationRepository(session).get_latest_result_with_summary(dataset_id)
        latest_vr = validation_result_to_schema(latest_pair[0]) if latest_pair is not None else None
        summary = latest_pair[1] if latest_pair is not None else None
        issues_truncated = True if summary is None else summary.issues_truncated

        eff_conv = (
            BarConventionStatus(summary.effective_bar_convention_status)
            if summary is not None
            else BarConventionStatus(ds.effective_bar_convention_status)
        )
        # Fail closed if either dataset declaration or validation summary is unconfirmed.
        if (
            BarConventionStatus(ds.effective_bar_convention_status) != BarConventionStatus.CONFIRMED
            or eff_conv != BarConventionStatus.CONFIRMED
        ):
            eff_conv = BarConventionStatus.UNCONFIRMED

        origin = DataOrigin(ds.data_origin)
        temporal = TemporalClass(ds.temporal_class)
        decision = evaluate_analytical_eligibility(
            latest_validation=latest_vr,
            bar_convention_status=eff_conv,
            provider_code=provider.code,
            licence_status=LicenceStatus(provider.licence_status),
            availability=AvailabilityStatus(instrument.availability),
            data_origin=origin,
            temporal_class=temporal,
            is_synthetic=ds.is_synthetic,
            source_enabled=(instrument.availability == AvailabilityStatus.ENABLED.value),
            issues_truncated=issues_truncated,
        )
        return latest_vr, issues_truncated, decision, origin, temporal, ds.is_synthetic, ds.instrument_id

    def get_validated_observations(
        self,
        dataset_id: UUID,
        *,
        limit: int = 1_000,
        after_source_row: int | None = None,
    ) -> ValidatedDatasetView:
        """Validation-review read returning status, truncation flag, eligibility, and raw bars."""
        with self._session_factory() as session:
            latest_vr, issues_truncated, decision, *_ = self._evaluate_dataset_eligibility(
                session, dataset_id
            )
            models = ObservationRepository(session).list_raw(
                dataset_id, limit=limit, after_source_row=after_source_row
            )
            return ValidatedDatasetView(
                dataset_id=dataset_id,
                latest_validation=latest_vr,
                issues_truncated=issues_truncated,
                eligibility=decision,
                observations=tuple(observation_to_schema(m) for m in models),
            )

    def get_analytically_eligible_series(
        self,
        dataset_id: UUID,
        *,
        start_ts_utc: datetime | None = None,
        end_ts_utc: datetime | None = None,
        limit: int = 1_000,
        after_ts_utc: datetime | None = None,
        after_source_row: int | None = None,
    ) -> HistoricalTimeSeries:
        """Return pure Pydantic ``HistoricalTimeSeries`` with dynamic 5-gate enforcement."""
        with self._session_factory() as session:
            (
                latest_vr,
                _issues_truncated,
                decision,
                origin,
                temporal,
                is_synthetic,
                instrument_id,
            ) = self._evaluate_dataset_eligibility(session, dataset_id)

            if not decision.analytical_eligible:
                return HistoricalTimeSeries(
                    dataset_id=dataset_id,
                    instrument_id=instrument_id,
                    data_origin=origin,
                    temporal_class=temporal,
                    is_synthetic=is_synthetic,
                    current_data_status=latest_vr.outcome if latest_vr is not None else None,
                    analytical_eligible=False,
                    bars=(),
                )

            models = ObservationRepository(session).list_eligible(
                dataset_id,
                start_ts_utc=start_ts_utc,
                end_ts_utc=end_ts_utc,
                limit=limit,
                after_ts_utc=after_ts_utc,
                after_source_row=after_source_row,
            )
            return HistoricalTimeSeries(
                dataset_id=dataset_id,
                instrument_id=instrument_id,
                data_origin=origin,
                temporal_class=temporal,
                is_synthetic=is_synthetic,
                current_data_status=ValidationOutcome.VALID,
                analytical_eligible=True,
                bars=tuple(observation_to_schema(m) for m in models),
            )
