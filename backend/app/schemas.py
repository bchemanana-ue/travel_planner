from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime
from pydantic import model_validator

class TripCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    destination: str = Field(min_length=1, max_length=200)
    days: int = Field(ge=1, le=3)


class TripResponse(BaseModel):
    id: int
    title: str
    destination: str
    days: int
    user_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PlaceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    region_id: int = Field(gt=0)
    place_type: str = Field(min_length=1, max_length=100)

    tags: str | None = None

    price_from: float | None = Field(default=None, ge=0)
    price_to: float | None = Field(default=None, ge=0)

    price_unit: str | None = None
    price_note: str | None = None

    verified: bool = False
    free_entry: bool = False
    permit_needed: bool = False

    booking_note: str | None = None
    url_note: str | None = None

    @model_validator(mode="after")
    def check_price_range(self):
        if (
                self.price_from is not None
                and self.price_to is not None
                and self.price_to < self.price_from
        ):
            raise ValueError("price_to не может быть меньше price_from")
        return self


class TripPlaceCreate(BaseModel):
    trip_id: int = Field(gt=0)
    place_id: int = Field(gt=0)


class BudgetCreate(BaseModel):
    transport: float = Field(default=0, ge=0)
    accommodation: float = Field(default=0, ge=0)
    food: float = Field(default=0, ge=0)
    activities: float = Field(default=0, ge=0)


class ChatMessageCreate(BaseModel):
    trip_id: int | None = None
    content: str = Field(min_length=1, max_length=5000)


# Бюджет, полученный от AI
class AIPlanBudget(BaseModel):
    transport: float = Field(default=0, ge=0)
    accommodation: float = Field(default=0, ge=0)
    food: float = Field(default=0, ge=0)
    activities: float = Field(default=0, ge=0)


# Готовый план путешествия от AI
class AITripPlanCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    destination: str = Field(min_length=1, max_length=200)
    days: int = Field(ge=1, le=3)

    place_ids: list[int] = Field(
        default_factory=list
    )

    budget: AIPlanBudget | None = None