from models.db.Variant import Variant


class VariantRepository:
    @staticmethod
    async def create_many(experiment_id: str, variants: list) -> list[Variant]:
        items = []
        for variant in variants:
            item = await Variant.create(
                experiment_id=experiment_id,
                name=variant.name,
                value=str(variant.value),
                weight=variant.weight,
                is_control=variant.is_control,
            )
            items.append(item)
        return items

    @staticmethod
    async def list_by_experiment(experiment_id: str) -> list[Variant]:
        return await Variant.filter(experiment_id=experiment_id).all().order_by("name")

    @staticmethod
    async def list_by_experiment_ids(experiment_ids: list[str]) -> list[Variant]:
        return await Variant.filter(experiment_id__in=experiment_ids).all()

    @staticmethod
    async def delete_by_experiment(experiment_id: str) -> None:
        await Variant.filter(experiment_id=experiment_id).delete()
