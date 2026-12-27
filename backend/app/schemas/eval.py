
from pydantic import BaseModel, Field, field_validator

from app.schemas.profile import ALLOWED_DIETS, normalize_allergen_list


class EvalTokenRequest(BaseModel):
    diet: str
    allergens: list[str] = Field(default_factory=list)
    city: str = Field(min_length=2, max_length=100)
    budget: float = Field(gt=0)

    @field_validator("diet")
    @classmethod
    def validate_diet(cls, value: str) -> str:
        value = value.lower().strip()

        if value not in ALLOWED_DIETS:
            raise ValueError("Unsupported dietary preference")

        return value

    @field_validator("allergens")
    @classmethod
    def normalize_allergens(cls, values: list[str]) -> list[str]:
        return normalize_allergen_list(values)


class EvalTokenResponse(BaseModel):
    token: str
