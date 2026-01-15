from sqlalchemy import Column, Integer, String, Date, Time, ForeignKey, CheckConstraint, UniqueConstraint, Index
from sqlalchemy.orm import relationship
from database import Base

class Store(Base):
    __tablename__ = "stores"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)

    shifts = relationship("Shift", back_populates="store", cascade="all, delete-orphan")

class Shift(Base):
    __tablename__ = "shifts"

    id = Column(Integer, primary_key=True, index=True)
    store_id = Column(Integer, ForeignKey("stores.id"), nullable=False)
    work_date = Column(Date, nullable=False)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    break_minutes = Column(Integer, default=0)
    hourly_wage = Column(Integer, nullable=False)
    transport_yen = Column(Integer, default=0)
    memo = Column(String, nullable=True)

    store = relationship("Store", back_populates="shifts")

    __table_args__ = (
        CheckConstraint('break_minutes >= 0', name='chk_break'),
        CheckConstraint('hourly_wage > 0', name='chk_wage'),
        CheckConstraint('transport_yen >= 0', name='chk_transport'),
        UniqueConstraint('store_id', 'work_date', 'start_time', 'end_time', name='uq_shift'),
        Index('idx_work_date', 'work_date'),
        Index('idx_store_date', 'store_id', 'work_date'),
    )
