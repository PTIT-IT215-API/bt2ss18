from pydantic import BaseModel, EmailStr
from datetime import datetime


class StudentCreate(BaseModel):
    student_code: str
    full_name: str
    email: EmailStr
    status: str = "ACTIVE"


class WorkshopCreate(BaseModel):
    title: str
    description: str
    maximum_participants: int
    status: str = "OPEN"
    start_time: datetime


class RegistrationCreate(BaseModel):
    student_id: int
    workshop_id: int