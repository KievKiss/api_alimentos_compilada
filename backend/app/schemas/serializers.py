from backend.app.schemas.foods import FoodRead
from backend.app.schemas.imports import ImportJobRead


def serialize_food(food):
    return FoodRead.model_validate(food).model_dump(mode='json') if food else None


def serialize_foods(foods):
    return [FoodRead.model_validate(food).model_dump(mode='json') for food in foods]


def serialize_job(job):
    return ImportJobRead.model_validate(job).model_dump(mode='json') if job else None


def serialize_jobs(jobs):
    return [ImportJobRead.model_validate(job).model_dump(mode='json') for job in jobs]
