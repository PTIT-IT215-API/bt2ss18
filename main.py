from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import Base, engine, get_db
from model import Student, Workshop, Registration
from schema import StudentCreate, WorkshopCreate, RegistrationCreate

Base.metadata.create_all(bind=engine)

app = FastAPI()


@app.post("/students", status_code=status.HTTP_201_CREATED)
def create_student(student: StudentCreate, db: Session = Depends(get_db)):

    if db.query(Student).filter(Student.student_code == student.student_code).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Student code already exists")

    if db.query(Student).filter(Student.email == student.email).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already exists")

    new_student = Student(**student.model_dump())
    db.add(new_student)
    db.commit()
    db.refresh(new_student)

    return new_student


@app.get("/students")
def get_students(db: Session = Depends(get_db)):
    return db.query(Student).all()


@app.post("/workshops", status_code=status.HTTP_201_CREATED)
def create_workshop(workshop: WorkshopCreate, db: Session = Depends(get_db)):

    new_workshop = Workshop(**workshop.model_dump())
    db.add(new_workshop)
    db.commit()
    db.refresh(new_workshop)

    return new_workshop


@app.get("/workshops")
def get_workshops(db: Session = Depends(get_db)):
    return db.query(Workshop).all()


@app.get("/workshops/{id}")
def get_workshop(id: int, db: Session = Depends(get_db)):

    workshop = db.query(Workshop).filter(Workshop.id == id).first()
    if workshop is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workshop not found")

    return workshop


@app.post("/registrations", status_code=status.HTTP_201_CREATED)
def register(data: RegistrationCreate, db: Session = Depends(get_db)):

    student = db.query(Student).filter(Student.id == data.student_id).first()
    if student is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    if student.status != "ACTIVE":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Student is inactive")

    workshop = db.query(Workshop).filter(Workshop.id == data.workshop_id).first()
    if workshop is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workshop not found")

    if workshop.status != "OPEN":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Workshop is closed")

    exists = db.query(Registration).filter(
        Registration.student_id == data.student_id,
        Registration.workshop_id == data.workshop_id
    ).first()
    if exists:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Student already registered")

    total = db.query(Registration).filter(
        Registration.workshop_id == data.workshop_id,
        Registration.status == "REGISTERED"
    ).count()
    if total >= workshop.maximum_participants:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Workshop is full")

    registration = Registration(student_id=data.student_id, workshop_id=data.workshop_id)
    db.add(registration)
    db.commit()
    db.refresh(registration)

    return registration


@app.get("/students/{id}/workshops")
def get_student_workshops(id: int, db: Session = Depends(get_db)):

    student = db.query(Student).filter(Student.id == id).first()
    if student is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    workshops = (
        db.query(Workshop.id, Workshop.title)
        .join(Registration, Registration.workshop_id == Workshop.id)
        .filter(Registration.student_id == id, Registration.status == "REGISTERED")
        .all()
    )

    return {
        "student_id": student.id,
        "full_name": student.full_name,
        "workshops": [dict(w) for w in workshops]
    }


@app.get("/workshops/{id}/students")
def get_workshop_students(id: int, db: Session = Depends(get_db)):

    workshop = db.query(Workshop).filter(Workshop.id == id).first()
    if workshop is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workshop not found")

    students = (
        db.query(Student.id, Student.student_code, Student.full_name)
        .join(Registration, Registration.student_id == Student.id)
        .filter(Registration.workshop_id == id, Registration.status == "REGISTERED")
        .all()
    )

    return {
        "workshop_id": workshop.id,
        "title": workshop.title,
        "students": [dict(s) for s in students]
    }


@app.delete("/registrations/{id}")
def cancel_registration(id: int, db: Session = Depends(get_db)):

    registration = db.query(Registration).filter(Registration.id == id).first()
    if registration is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Registration not found")

    registration.status = "CANCELLED"
    db.commit()

    return {"message": "Registration cancelled successfully"}
