from datetime import date, time
from typing import Optional, List
from pydantic import BaseModel, conint, Field, validator

class StoreBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)

class StoreCreate(StoreBase):
    pass

class Store(StoreBase):
    id: int

    class Config:
        from_attributes = True

class ShiftBase(BaseModel):
    store_id: int
    work_date: date
    start_time: time
    end_time: time
    break_minutes: int = Field(default=0, ge=0)
    hourly_wage: int = Field(..., gt=0)
    transport_yen: int = Field(default=0, ge=0)
    memo: Optional[str] = None

    @validator('end_time')
    def check_start_end(cls, v, values):
        if 'start_time' in values and v <= values['start_time']:
            raise ValueError('end_time must be after start_time')
        return v

class ShiftCreate(ShiftBase):
    pass

class Shift(ShiftBase):
    id: int
    store: Store

    class Config:
        from_attributes = True
