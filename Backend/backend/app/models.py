import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import EmailStr
from sqlmodel import Field, Relationship, SQLModel, UniqueConstraint
from sqlalchemy import Text, Column


# shared properties
class UserBase(SQLModel):
    email: EmailStr = Field(unique=True, index=True, max_length=255)
    is_active: bool = True
    is_superuser: bool = False
    full_name: str | None = Field(default=None, max_length=255)


# properties to receive via API on creation
class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=40)


class UserRegister(SQLModel):
    email: EmailStr = Field(max_length=255)
    password: str = Field(min_length=8, max_length=40)
    full_name: str | None = Field(default=None, max_length=255)
    is_superuser: bool = False


# properties to receive via API on update, all are optional
class UserUpdate(UserBase):
    email: EmailStr | None = Field(
        default=None, max_length=255)  # type: ignore
    password: str | None = Field(default=None, min_length=8, max_length=40)


class UserUpdateMe(SQLModel):
    full_name: str | None = Field(default=None, max_length=255)
    email: EmailStr | None = Field(default=None, max_length=255)


class UpdatePassword(SQLModel):
    current_password: str = Field(min_length=8, max_length=40)
    new_password: str = Field(min_length=8, max_length=40)


# database model, database table inferred from class name
class User(UserBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    hashed_password: str
    items: list["Item"] = Relationship(
        back_populates="owner", cascade_delete=True)


# properties to return via API, id is always required
class UserPublic(UserBase):
    id: uuid.UUID


class UsersPublic(SQLModel):
    data: list[UserPublic]
    count: int


# shared properties
class ItemBase(SQLModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=255)


# properties to receive on item creation
class ItemCreate(ItemBase):
    pass


# properties to receive on item update
class ItemUpdate(ItemBase):
    title: str | None = Field(
        default=None, min_length=1, max_length=255)  # type: ignore


# database model, database table inferred from class name
class Item(ItemBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    owner_id: uuid.UUID = Field(
        foreign_key="user.id", nullable=False, ondelete="CASCADE"
    )
    owner: User | None = Relationship(back_populates="items")


# properties to return via API, id is always required
class ItemPublic(ItemBase):
    id: uuid.UUID
    owner_id: uuid.UUID


class ItemsPublic(SQLModel):
    data: list[ItemPublic]
    count: int


# generic message
class Message(SQLModel):
    message: str


# JSON payload containing access token
class Token(SQLModel):
    access_token: str
    token_type: str = "bearer"


# contents of JWT token
class TokenPayload(SQLModel):
    sub: str | None = None


class NewPassword(SQLModel):
    token: str
    new_password: str = Field(min_length=8, max_length=40)


# IAQ fact table for ODS long format storage
class IAQFactBase(SQLModel):
    ts: datetime = Field(description="Timestamp of the measurement")
    building: str | None = Field(
        default=None, description="Building identifier")
    space: str | None = Field(default=None, description="Space identifier")
    level: str | None = Field(default=None, description="Level identifier")
    metric: str | None = Field(
        default=None, description="Metric type (CO2, Humidity, etc.)")
    value: Decimal | None = Field(
        default=None, description="Measurement value")
    kafka_offset: int | None = Field(
        default=None, description="Kafka message offset")
    created_at: datetime = Field(
        default_factory=datetime.utcnow, nullable=False, description="Data storage time")


class IAQFactCreate(IAQFactBase):
    created_at: datetime = Field(
        default_factory=datetime.utcnow, description="Data storage time")


class IAQFact(IAQFactBase, table=True):
    __tablename__ = "iaq_fact"
    __table_args__ = (UniqueConstraint(
        "ts", "space", "metric", name="uq_iaq_fact_ts_space_metric"),)

    id: int | None = Field(default=None, primary_key=True)
    ts: datetime = Field(
        description="Timestamp of the measurement", index=True)
    building: str | None = Field(
        default=None, description="Building identifier")
    space: str | None = Field(
        default=None, description="Space identifier", index=True)
    level: str | None = Field(default=None, description="Level identifier")
    metric: str | None = Field(
        default=None, description="Metric type (CO2, Humidity, etc.)", index=True)
    value: Decimal | None = Field(
        default=None, description="Measurement value")
    kafka_offset: int | None = Field(
        default=None, description="Kafka message offset")
    created_at: datetime = Field(
        default_factory=datetime.utcnow, nullable=False, description="Data storage time")

    class Config:
        from_attributes = True


class IAQFactPublic(IAQFactBase):
    pass


# V2 version model - for API upload data, supports richer field structure
class IAQFactV2Base(SQLModel):
    """IAQ fact table V2 base model - for API upload historical data"""
    timeslot: datetime = Field(description="Timestamp", index=True)
    space_identifier: str = Field(description="Space identifier", index=True)
    level: str | None = Field(default=None, description="Floor")
    building_identifier: str | None = Field(
        default=None, description="Building identifier")
    metric: str = Field(
        description="Metric type (CO2, Humidity, Temperature, Occupancy)", index=True)
    value: Decimal = Field(description="Measurement value")
    kafka_offset: int | None = Field(
        default=None, description="Kafka message offset")
    source: str = Field(default="api_upload", description="Data source")
    created_at: datetime = Field(
        default_factory=datetime.utcnow, description="Data storage time")
    updated_at: datetime = Field(
        default_factory=datetime.utcnow, description="Data update time")


class IAQFactV2Create(IAQFactV2Base):
    pass


class IAQFactV2(IAQFactV2Base, table=True):
    __tablename__ = "iaq_fact_v2"
    __table_args__ = (UniqueConstraint(
        "timeslot", "space_identifier", "metric", name="uq_iaq_fact_v2_unique"),)

    id: int | None = Field(default=None, primary_key=True)

    class Config:
        from_attributes = True


class IAQFactV2Public(IAQFactV2Base):
    id: int


# IAQ wide table, for storing converted wide format data
class IAQWideBase(SQLModel):
    ts: datetime = Field(description="Timestamp of the measurement")
    space: str = Field(description="Space identifier")
    co2: Decimal | None = Field(default=None, description="CO2 measurement")
    humidity: Decimal | None = Field(
        default=None, description="Humidity measurement")
    temp1: Decimal | None = Field(
        default=None, description="Temperature1 measurement")
    temp2: Decimal | None = Field(
        default=None, description="Temperature2 measurement")
    occupancy: Decimal | None = Field(
        default=None, description="Occupancy measurement")


class IAQWideCreate(IAQWideBase):
    pass


class IAQWide(IAQWideBase, table=True):
    __tablename__ = "iaq_wide"
    __table_args__ = (UniqueConstraint(
        "ts", "space", name="uq_iaq_wide_ts_space"),)

    id: int | None = Field(default=None, primary_key=True)
    ts: datetime = Field(
        description="Timestamp of the measurement", index=True)
    space: str = Field(description="Space identifier", index=True)
    co2: Decimal | None = Field(default=None, description="CO2 measurement")
    humidity: Decimal | None = Field(
        default=None, description="Humidity measurement")
    temp1: Decimal | None = Field(
        default=None, description="Temperature1 measurement")
    temp2: Decimal | None = Field(
        default=None, description="Temperature2 measurement")
    occupancy: Decimal | None = Field(
        default=None, description="Occupancy measurement")

    class Config:
        from_attributes = True


class IAQWidePublic(IAQWideBase):
    pass


# user history table
class ChatHistory(SQLModel, table=True):
    __tablename__ = "chat_history"
    id: int = Field(default=None, primary_key=True)
    user_id: uuid.UUID = Field(foreign_key="user.id", nullable=False)
    question: str = Field(sa_column=Column(Text))
    answer: str = Field(sa_column=Column(Text))
    short_answer: str = Field(
        default=None, sa_column=Column(Text))  # new field
    created_at: datetime = Field(
        default_factory=datetime.utcnow, nullable=False)


class UploadedFile(SQLModel, table=True):
    __tablename__ = "uploaded_file"
    id: int | None = Field(default=None, primary_key=True)
    filename: str = Field(nullable=False)
    file_hash: str = Field(unique=True, index=True, nullable=False)
    uploaded_at: datetime = Field(
        default_factory=datetime.utcnow, nullable=False)
