from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base


class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    student_code = Column(String(50), unique=True)
    full_name = Column(String(255))
    email = Column(String(255), unique=True)
    status = Column(String(20))

    registrations = relationship(
        "Registration",
        back_populates="student"
    )


class Workshop(Base):
    __tablename__ = "workshops"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255))
    description = Column(String(500))
    maximum_participants = Column(Integer)
    status = Column(String(20))
    start_time = Column(DateTime)

    registrations = relationship(
        "Registration",
        back_populates="workshop"
    )


class Registration(Base):
    __tablename__ = "registrations"

    id = Column(Integer, primary_key=True, index=True)

    student_id = Column(
        Integer,
        ForeignKey("students.id")
    )

    workshop_id = Column(
        Integer,
        ForeignKey("workshops.id")
    )

    registered_at = Column(
        DateTime,
        default=datetime.utcnow
    )

    status = Column(String(20), default="REGISTERED")

    student = relationship(
        "Student",
        back_populates="registrations"
    )

    workshop = relationship(
        "Workshop",
        back_populates="registrations"
    )