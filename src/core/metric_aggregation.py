import statistics


def aggregate_metric(
    agg: str,
    events: list,
    decision_to_subject: dict[str, str],
    exposure_subjects: set[str],
    total_subjects: set[str],
    value_field: str | None,
) -> float | None:
    if agg == "count":
        return float(len(events))

    if agg == "unique_subjects":
        unique = {decision_to_subject.get(e.decision_id) for e in events}
        unique.discard(None)
        return float(len(unique))

    if agg == "conversion_rate":
        denom = len(exposure_subjects)
        if denom == 0:
            return 0.0
        numerator = {decision_to_subject.get(e.decision_id) for e in events}
        numerator.discard(None)
        return round(len(numerator) / denom, 6)

    if agg == "error_rate":
        denom = len(total_subjects)
        if denom == 0:
            return 0.0
        error_subjects = {decision_to_subject.get(e.decision_id) for e in events}
        error_subjects.discard(None)
        return round(len(error_subjects) / denom, 6)

    if not value_field:
        return None

    values: list[float] = []
    for e in events:
        raw = (e.properties or {}).get(value_field)
        if raw is not None:
            try:
                values.append(float(raw))
            except (TypeError, ValueError):
                pass

    if not values:
        return 0.0

    if agg == "sum_value":
        return round(sum(values), 6)
    if agg == "avg_value":
        return round(statistics.mean(values), 6)
    if agg == "p50_value":
        return round(statistics.median(values), 6)
    if agg == "p95_value":
        values.sort()
        idx = max(0, int(len(values) * 0.95) - 1)
        return round(values[idx], 6)
    if agg == "min_value":
        return round(min(values), 6)
    if agg == "max_value":
        return round(max(values), 6)

    return None
