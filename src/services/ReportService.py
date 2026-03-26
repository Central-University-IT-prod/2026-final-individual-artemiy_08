from datetime import datetime, timedelta, timezone

from exceptions import NotFoundError, ValidationError, ConflictError
from core.metric_aggregation import aggregate_metric
from repositories.DecisionRepository import DecisionRepository
from repositories.EventRepository import EventRepository
from repositories.EventTypeRepository import EventTypeRepository
from repositories.ExperimentRepository import ExperimentRepository
from repositories.MetricRepository import MetricRepository
from repositories.VariantRepository import VariantRepository
from core.decision_index import DecisionIndex


class ReportService:
    def __init__(
        self,
        experiment_repo: ExperimentRepository,
        variant_repo: VariantRepository,
        decision_repo: DecisionRepository,
        event_repo: EventRepository,
        metric_repo: MetricRepository,
        event_type_repo: EventTypeRepository,
    ):
        self.experiment_repo = experiment_repo
        self.variant_repo = variant_repo
        self.decision_repo = decision_repo
        self.event_repo = event_repo
        self.metric_repo = metric_repo
        self.event_type_repo = event_type_repo

    async def get_report(
        self,
        experiment_id: str,
        from_dt: datetime,
        to_dt: datetime,
    ) -> dict:
        if from_dt >= to_dt:
            raise ValidationError("'from' must be before 'to'", {"from": from_dt, "to": to_dt})

        experiment = await self.experiment_repo.get_by_id(experiment_id)
        if experiment is None:
            raise NotFoundError("Experiment not found", {"experiment_id": experiment_id})

        variants = await self.variant_repo.list_by_experiment(experiment_id)
        variant_names = [v.name for v in variants]
        all_decisions = await self.decision_repo.list_by_experiment(experiment_id)
        decision_index = DecisionIndex.build(all_decisions, variant_names)

        metric_keys = list(experiment.metric_keys or [])
        primary_key = experiment.primary_metric_key
        metrics = await self.metric_repo.get_by_keys(metric_keys)

        # metrics: dict[metric_key, Metric]
        needed_et_keys = list({m.event_type_id for m in metrics.values()})
        event_types = await self.event_type_repo.get_event_type_by_keys(
            needed_et_keys, include_archived=True
        )

        raw_events_by_et: dict[str, list] = {}
        for et_key in needed_et_keys:
            raw_events_by_et[et_key] = await self.event_repo.list_by_decision_ids_type_and_range(
                decision_ids=decision_index.all_ids,
                type_key=et_key,
                from_dt=from_dt,
                to_dt=to_dt,
            )

        needs_exposure = any(
            m.aggregation == "conversion_rate" for m in metrics.values()
        )
        exposure_events_all: list = []
        if needs_exposure:
            exposure_events_all = (
                await self.event_repo.list_exposure_by_decision_ids_and_range(
                    decision_index.all_ids, from_dt, to_dt
                )
            )

        exposure_subjects_by_variant: dict[str, set[str]] = {n: set() for n in variant_names}
        exposure_events_by_variant: dict[str, list] = {n: [] for n in variant_names}

        for ev in exposure_events_all:
            v_name = decision_index.to_variant.get(ev.decision_id)
            if v_name and v_name in exposure_subjects_by_variant:
                exposure_events_by_variant[v_name].append(ev)
                subj = decision_index.to_subject.get(ev.decision_id)
                if subj:
                    exposure_subjects_by_variant[v_name].add(subj)

        all_exposure_subjects: set[str] = set().union(*exposure_subjects_by_variant.values())

        buckets = self._daily_buckets(from_dt, to_dt)

        variant_results = []
        for variant in variants:
            v_name = variant.name
            metrics_result = self._build_metrics_result(
                metric_keys=metric_keys,
                primary_key=primary_key,
                metrics_map=metrics,
                event_types=event_types,
                raw_events_by_et=raw_events_by_et,
                decision_ids=decision_index.ids_by_variant.get(v_name, set()),
                decision_index=decision_index,
                exposure_subjects=exposure_subjects_by_variant[v_name],
                exposure_events=exposure_events_by_variant[v_name],
                buckets=buckets,
                from_dt=from_dt,
                to_dt=to_dt,
            )
            variant_results.append({
                "variant": v_name,
                "is_control": variant.is_control,
                "metrics": metrics_result,
            })

        overall_metrics = self._build_metrics_result(
            metric_keys=metric_keys,
            primary_key=primary_key,
            metrics_map=metrics,
            event_types=event_types,
            raw_events_by_et=raw_events_by_et,
            decision_ids=set(decision_index.all_ids),
            decision_index=decision_index,
            exposure_subjects=all_exposure_subjects,
            exposure_events=exposure_events_all,
            buckets=buckets,
            from_dt=from_dt,
            to_dt=to_dt,
        )

        return {
            "experiment_id": experiment_id,
            "primary_metric_key": primary_key,
            "period": {
                "from": from_dt.isoformat(),
                "to": to_dt.isoformat(),
            },
            "overall": {
                "metrics": overall_metrics,
            },
            "variants": variant_results,
        }

    def _build_metrics_result(
        self,
        metric_keys: list[str],
        primary_key: str,
        metrics_map: dict,
        event_types: dict,
        raw_events_by_et: dict[str, list],
        decision_ids: set[str],
        decision_index: DecisionIndex,
        exposure_subjects: set[str],
        exposure_events: list,
        buckets: list[tuple[datetime, datetime]],
        from_dt: datetime,
        to_dt: datetime,
    ) -> list[dict]:

        total_subjects: set[str] = {
            decision_index.to_subject[d_id]
            for d_id in decision_ids
            if d_id in decision_index.to_subject
        }

        result = []
        for mk in metric_keys:
            metric = metrics_map.get(mk)
            if metric is None:
                result.append({
                    "key": mk,
                    "name": None,
                    "is_primary": mk == primary_key,
                    "value": None,
                    "context": None,
                    "dynamics": [],
                })
                continue

            event_type = event_types.get(metric.event_type_id)
            requires_attribution = bool(
                event_type.requires_exposure if event_type else False
            )

            all_et_events = raw_events_by_et.get(metric.event_type_id, [])
            scope_events = [e for e in all_et_events if e.decision_id in decision_ids]

            if requires_attribution:
                scope_events = [e for e in scope_events if self._is_attributed(e)]

            value = aggregate_metric(
                agg=metric.aggregation,
                events=scope_events,
                decision_to_subject=decision_index.to_subject,
                exposure_subjects=exposure_subjects,
                total_subjects=total_subjects,
                value_field=metric.value_field,
            )

            dynamics = []
            for b_from, b_to in buckets:
                bucket_events = [
                    e for e in scope_events
                    if b_from <= self._event_ts(e) < b_to
                ]

                bucket_exp_subj: set[str] = set()
                if metric.aggregation == "conversion_rate":
                    for ev in exposure_events:
                        if ev.decision_id in decision_ids:
                            ts = self._event_ts(ev)
                            if b_from <= ts < b_to:
                                subj = decision_index.to_subject.get(ev.decision_id)
                                if subj:
                                    bucket_exp_subj.add(subj)

                bucket_value = aggregate_metric(
                    agg=metric.aggregation,
                    events=bucket_events,
                    decision_to_subject=decision_index.to_subject,
                    exposure_subjects=bucket_exp_subj,
                    total_subjects=total_subjects,
                    value_field=metric.value_field,
                )
                dynamics.append({
                    "from": b_from.isoformat(),
                    "to": b_to.isoformat(),
                    "value": bucket_value,
                })

            result.append({
                "key": mk,
                "name": metric.name,
                "is_primary": mk == primary_key,
                "value": value,
                "context": {
                    "aggregation": metric.aggregation,
                    "unit": self._aggregation_unit(metric.aggregation),
                    "event_type_key": metric.event_type_id,
                    "requires_attribution": requires_attribution,
                    "value_field": metric.value_field,
                    "window": {
                        "from": from_dt.isoformat(),
                        "to": to_dt.isoformat(),
                    },
                },
                "dynamics": dynamics,
            })

        return result

    @staticmethod
    def _daily_buckets(from_dt: datetime, to_dt: datetime) -> list[tuple[datetime, datetime]]:
        buckets = []
        cursor = from_dt
        day = timedelta(days=1)
        while cursor < to_dt:
            bucket_end = min(cursor + day, to_dt)
            buckets.append((cursor, bucket_end))
            cursor = bucket_end
        return buckets

    @staticmethod
    def _event_ts(event) -> datetime:
        ts = event.timestamp
        return ts if ts.tzinfo is not None else ts.replace(tzinfo=timezone.utc)

    @staticmethod
    def _aggregation_unit(agg: str) -> str:
        return {
            "count": "events",
            "unique_subjects": "subjects",
            "conversion_rate": "rate",
            "error_rate": "rate",
            "sum_value": "value",
            "avg_value": "value",
            "p50_value": "value",
            "p95_value": "value",
            "min_value": "value",
            "max_value": "value",
        }.get(agg, agg)

    @staticmethod
    def _is_attributed(event) -> bool:
        attribution = (event.properties or {}).get("_attribution") or {}
        return attribution.get("status") in ("attributed", "source_event")
