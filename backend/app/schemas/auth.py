from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, model_validator

Diet = Literal["veg", "jain", "eggetarian", "nonveg"]
Allergen = Literal["dairy", "gluten", "egg", "soy", "tree_nut", "peanut", "shellfish"]
City = Literal["Bengaluru", "Delhi", "Mumbai", "Chennai", "Hyderabad", "Pune"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)


class ProfileFields(Input):
    city: City
    diet: Diet
    allergens: list[Allergen] = Field(default_factory=list)
    default_budget: int | None = Field(None, gt=0, le=2147483647)
    address: str | None = Field(None, max_length=500)
    lat: float | None = Field(None, ge=-90, le=90)
    lng: float | None = Field(None, ge=-180, le=180)

    @model_validator(mode="after")
    def coordinates(self):
        if (self.lat is None) != (self.lng is None):
            raise ValueError("Provide latitude and longitude together")
        return self


class Signup(ProfileFields):
    email: EmailStr
    password: SecretStr = Field(min_length=8, max_length=256)


class Login(Input):
    email: EmailStr
    password: SecretStr = Field(min_length=1, max_length=256)


class ProfileUpdate(Input):
    city: City | None = None
    diet: Diet | None = None
    allergens: list[Allergen] | None = None
    default_budget: int | None = Field(None, gt=0, le=2147483647)
    address: str | None = Field(None, max_length=500)
    lat: float | None = Field(None, ge=-90, le=90)
    lng: float | None = Field(None, ge=-180, le=180)

    @model_validator(mode="after")
    def valid_patch(self):
        for key in self.model_fields_set & {"city", "diet", "allergens", "lat", "lng"}:
            if getattr(self, key) is None:
                raise ValueError(f"{key} cannot be null")
        if (self.lat is None) != (self.lng is None):
            raise ValueError("Provide latitude and longitude together")
        return self


class Profile(ProfileFields):
    model_config = ConfigDict(from_attributes=True)
    id: str
    email: EmailStr | None


class Token(BaseModel):
    token: str


class EvalProfile(Input):
    diet: Diet
    allergens: list[Allergen] = Field(default_factory=list, max_length=7)
    city: City
    budget: int | None = Field(None, gt=0, le=2147483647)
