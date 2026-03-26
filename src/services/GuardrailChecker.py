import asyncio
import logging
from datetime import datetime, timedelta, timezone

from core.metric_aggregation import aggregate_metric
from models.db.Guardrail import Guardrail
from models.db.Experiment import Experiment
from repositories.GuardrailRepository import GuardrailRepository
from repositories.GuardrailHistoryRepository import GuardrailHistoryRepository
from repositories.ExperimentRepository import ExperimentRepository
from repositories.MetricRepository import MetricRepository
from repositories.DecisionRepository import DecisionRepository
from repositories.EventRepository import EventRepository
from repositories.EventTypeRepository import EventTypeRepository
from repositories.VariantRepository import VariantRepository
from core.config import CHECK_INTERVAL_SECONDS

logger = logging.getLogger("guardrail_checker")


class GuardrailChecker:
    def __init__(
        self,
        guardrail_repo: GuardrailRepository,
        guardrail_history_repo: GuardrailHistoryRepository,
        experiment_repo: ExperimentRepository,
        metric_repo: MetricRepository,
        decision_repo: DecisionRepository,
        event_repo: EventRepository,
        event_type_repo: EventTypeRepository,
        variant_repo: VariantRepository,
    ):
        self.guardrail_repo = guardrail_repo
        self.guardrail_history_repo = guardrail_history_repo
        self.experiment_repo = experiment_repo
        self.metric_repo = metric_repo
        self.decision_repo = decision_repo
        self.event_repo = event_repo
        self.event_type_repo = event_type_repo
        self.variant_repo = variant_repo
        self._task: asyncio.Task | None = None

    def start(self) -> None:
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._loop())
            logger.info("GuardrailChecker started (interval=%ss)", CHECK_INTERVAL_SECONDS)

    def stop(self) -> None:
        if self._task and not self._task.done():
            self._task.cancel()
            logger.info("GuardrailChecker stopped")

    async def _loop(self) -> None:
        while True:
            try:
                await self._check_all()
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("GuardrailChecker iteration failed")
            await asyncio.sleep(CHECK_INTERVAL_SECONDS)

    async def _check_all(self) -> None:
        guardrails = await self.guardrail_repo.list_by_running_experiments()

        if not guardrails:
            return

        guardrail_by_experiment = {}
        for g in guardrails:
            exp_id = str(g.experiment_id)
            guardrail_by_experiment.setdefault(exp_id, []).append(g)

        for experiment_id, exp_guardrails in guardrail_by_experiment.items():
            try:
                await self._check_experiment_guardrails(experiment_id, exp_guardrails)
            except Exception:
                logger.exception("Failed to check guardrails for experiment %s", experiment_id)

    async def _check_experiment_guardrails(
        self,
        experiment_id: str,
        guardrails: list[Guardrail],
    ) -> None:
        experiment = await self.experiment_repo.get_by_id(experiment_id)
        if experiment is None or experiment.status != "running":
            return

        metric_keys = list({g.metric_key for g in guardrails})
        metrics = await self.metric_repo.get_by_keys(metric_keys)

        all_decisions = await self.decision_repo.list_by_experiment(experiment_id)
        if not all_decisions:
            return

        decision_to_subject = {}
        all_decision_ids: list[str] = []
        for d in all_decisions:
            decision_to_subject[d.decision_id] = d.subject_id
            all_decision_ids.append(d.decision_id)

        total_subjects = set(decision_to_subject.values())
        now = datetime.now(timezone.utc)

        for guardrail in guardrails:
            metric = metrics.get(guardrail.metric_key)
            if metric is None:
                logger.warning(
                    "Metric %s not found for guardrail %s",
                    guardrail.metric_key,
                    str(guardrail.uuid),
                )
                continue

            window_start = now - timedelta(minutes=int(guardrail.window_minutes))

            events = await self.event_repo.list_by_decision_ids_type_and_range(
                decision_ids=all_decision_ids,
                type_key=metric.event_type_id,
                from_dt=window_start,
                to_dt=now,
            )

            exposure_subjects: set[str] = set()
            if metric.aggregation == "conversion_rate":
                exposure_events = await self.event_repo.list_exposure_by_decision_ids_and_range(
                    decision_ids=all_decision_ids,
                    from_dt=window_start,
                    to_dt=now,
                )
                for ev in exposure_events:
                    subj = decision_to_subject.get(ev.decision_id)
                    if subj:
                        exposure_subjects.add(subj)

            value = aggregate_metric(
                agg=metric.aggregation,
                events=events,
                decision_to_subject=decision_to_subject,
                exposure_subjects=exposure_subjects,
                total_subjects=total_subjects,
                value_field=metric.value_field,
            )

            if value is None:
                continue

            logger.debug(
                "Guardrail %s: metric=%s value=%.6f threshold=%.6f",
                str(guardrail.uuid),
                guardrail.metric_key,
                value,
                guardrail.threshold,
            )

            if value > float(guardrail.threshold):
                logger.warning(
                    "Guardrail TRIGGERED: experiment=%s metric=%s value=%.6f > threshold=%.6f → action=%s",
                    experiment_id,
                    guardrail.metric_key,
                    value,
                    guardrail.threshold,
                    guardrail.action,
                )
                await self._execute_action(experiment, guardrail, value, now)
                break

    async def _execute_action(
        self,
        experiment: Experiment,
        guardrail: Guardrail,
        metric_value: float,
        triggered_at: datetime,
    ) -> None:
        experiment_id = str(experiment.uuid)

        if guardrail.action == "pause":
            await self.experiment_repo.update_status(experiment, "paused")
            logger.info("Experiment %s paused by guardrail %s", experiment_id, str(guardrail.uuid))

        elif guardrail.action == "rollback":
            await self.experiment_repo.update_status(experiment, "paused")
            await self.experiment_repo.finish_experiment(experiment, "rollback")
            logger.info(
                "Experiment %s rolled back to control by guardrail %s",
                experiment_id,
                str(guardrail.uuid),
            )

        await self.guardrail_history_repo.create(
            guardrail_id=str(guardrail.uuid),
            experiment_id=experiment_id,
            metric_key=guardrail.metric_key,
            threshold=guardrail.threshold,
            window_minutes=guardrail.window_minutes,
            action=guardrail.action,
            metric_value=metric_value,
            triggered_at=triggered_at,
        )
