
from pydantic import BaseModel, Field, field_validator


ALLOWED_DIETS = {
    "veg",
    "nonveg",
    "jain",
    "eggetarian"
}


def normalize_allergen_list(values: list[str]) -> list[str]:
    return list(dict.fromkeys(
        allergen.strip().lower()
        for allergen in values
        if allergen.strip()
    ))


class ProfileCreate(BaseModel):
    city: str = Field(min_length=2, max_length=100)
    address: str | None = Field(default=None, max_length=500)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    diet: str = "nonveg"
    allergens: list[str] = Field(default_factory=list)
    default_budget: float = Field(default=500.0, gt=0)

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


class ProfileUpdate(BaseModel):
    city: str | None = Field(default=None, min_length=2, max_length=100)
    address: str | None = Field(default=None, max_length=500)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    diet: str | None = None
    allergens: list[str] | None = None
    default_budget: float | None = Field(default=None, gt=0)

    @field_validator("diet")
    @classmethod
    def validate_diet(cls, value: str | None) -> str | None:
        if value is None:
            return value

        value = value.lower().strip()

        if value not in ALLOWED_DIETS:
            raise ValueError("Unsupported dietary preference")

        return value

    @field_validator("allergens")
    @classmethod
    def normalize_allergens(
        cls,
        values: list[str] | None
    ) -> list[str] | None:
        if values is None:
            return values

        return normalize_allergen_list(values)


class ProfileResponse(BaseModel):
    city: str
    address: str | None
    latitude: float | None
    longitude: float | None
    diet: str
    allergens: list[str]
    default_budget: float

    model_config = {"from_attributes": True}
