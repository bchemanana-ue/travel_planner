from sqlalchemy import (
    CheckConstraint,
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    Float,
    Text,
    Numeric,
    Boolean,
)
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from .database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)


    # Идентификатор пользователя в MAX Mini App
    max_user_id = Column(String, unique=True, nullable=True)

    # Идентификатор пользователя в Telegram Mini App
    telegram_user_id = Column(String, unique=True, nullable=True)


    display_name = Column(String, nullable=True)

    role = Column(
        String,
        nullable=False,
        default="user",
        server_default="user"
    )

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    trips = relationship("Trip", back_populates="user")

    __table_args__ = (
        CheckConstraint(
            "max_user_id IS NOT NULL OR telegram_user_id IS NOT NULL",
            name="ck_users_identity_present"
        ),
    )


class Trip(Base):
    __tablename__ = "trips"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    destination = Column(String, nullable=False)
    days = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    user = relationship("User", back_populates="trips")
    places = relationship("TripPlace", back_populates="trip")


class Region(Base):
    __tablename__ = "regions"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String, unique=True, nullable=False)
    name = Column(String, nullable=False)
    short_desc = Column(Text, nullable=True)
    kind = Column(String, nullable=False, default="sight")

    places = relationship("Place", back_populates="region")


class PlaceType(Base):
    __tablename__ = "place_types"

    code = Column(String, primary_key=True)
    label = Column(String, nullable=False)


class Place(Base):
    __tablename__ = "places"

    id = Column(Integer, primary_key=True, index=True)

    region_id = Column(Integer, ForeignKey("regions.id"), nullable=False)

    name = Column(String, nullable=False)
    place_type = Column(String, nullable=False)
    tags = Column(Text, nullable=True)

    price_from = Column(Numeric(12, 2), nullable=True)
    price_to = Column(Numeric(12, 2), nullable=True)
    price_unit = Column(String, nullable=True)
    price_note = Column(Text, nullable=True)

    verified = Column(Boolean, nullable=False, default=False, server_default="false")
    free_entry = Column(Boolean, nullable=False, default=False, server_default="false")
    permit_needed = Column(Boolean, nullable=False, default=False, server_default="false")

    booking_note = Column(Text, nullable=True)
    url_note = Column(Text, nullable=True)

    region = relationship("Region", back_populates="places")
    trips = relationship("TripPlace", back_populates="place")
    extras = relationship(
        "PlaceExtra",
        back_populates="place",
        cascade="all, delete-orphan"
    )


class PlaceExtra(Base):
    __tablename__ = "place_extras"

    id = Column(Integer, primary_key=True, index=True)

    place_id = Column(
        Integer,
        ForeignKey("places.id"),
        nullable=False
    )

    item = Column(String, nullable=False)
    price = Column(Numeric(12, 2), nullable=True)
    unit = Column(String, nullable=True)

    place = relationship("Place", back_populates="extras")

class TripPlace(Base):
    __tablename__ = "trip_places"

    id = Column(Integer, primary_key=True, index=True)

    trip_id = Column(Integer, ForeignKey("trips.id"), nullable=False)
    place_id = Column(Integer, ForeignKey("places.id"), nullable=False)

    trip = relationship("Trip", back_populates="places")
    place = relationship("Place", back_populates="trips")


class Budget(Base):
    __tablename__ = "budgets"

    id = Column(Integer, primary_key=True, index=True)

    trip_id = Column(Integer, ForeignKey("trips.id"), nullable=False, unique=True)

    transport = Column(Numeric(12, 2), default=0)
    accommodation = Column(Numeric(12, 2), default=0)
    food = Column(Numeric(12, 2), default=0)
    activities = Column(Numeric(12, 2), default=0)

    reserve = Column(Numeric(12, 2), default=0)
    total = Column(Numeric(12, 2), default=0)

    trip = relationship("Trip")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    trip_id = Column(Integer, ForeignKey("trips.id"), nullable=True)

    role = Column(String, nullable=False)
    content = Column(Text, nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User")
    trip = relationship("Trip")