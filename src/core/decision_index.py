from dataclasses import dataclass, field


@dataclass
class DecisionIndex:

    # decision_id → subject_id
    to_subject: dict[str, str] = field(default_factory=dict)

    # decision_id → variant_name
    to_variant: dict[str, str] = field(default_factory=dict)

    # variant_name → {decision_ids}
    ids_by_variant: dict[str, set[str]] = field(default_factory=dict)

    # все decision_ids
    all_ids: list[str] = field(default_factory=list)

    @classmethod
    def build(cls, decisions: list, variant_names: list[str]) -> "DecisionIndex":
        idx = cls()
        ids_by_variant: dict[str, set[str]] = {name: set() for name in variant_names}

        for d in decisions:
            idx.to_subject[d.decision_id] = d.subject_id
            if d.variant_name is not None:
                idx.to_variant[d.decision_id] = d.variant_name
                if d.variant_name in ids_by_variant:
                    ids_by_variant[d.variant_name].add(d.decision_id)

        idx.ids_by_variant = ids_by_variant
        idx.all_ids = list(idx.to_subject.keys())
        return idx
