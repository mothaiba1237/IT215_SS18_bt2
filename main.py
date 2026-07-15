from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime


from database import engine, get_db
import models
import schemas

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Workshop Registration API")



@app.post(
    "/students",
    response_model=schemas.StudentResponse,
    status_code=status.HTTP_201_CREATED
)
def create_student(
    student: schemas.StudentCreate,
    db: Session = Depends(get_db)
):
    existed_code = db.query(models.Student).filter(
        models.Student.student_code == student.student_code
    ).first()

    if existed_code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Student code already exists"
        )

    existed_email = db.query(models.Student).filter(
        models.Student.email == student.email
    ).first()

    if existed_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already exists"
        )

    new_student = models.Student(
        student_code=student.student_code,
        full_name=student.full_name,
        email=student.email,
        status=student.status
    )

    db.add(new_student)
    db.commit()
    db.refresh(new_student)

    return new_student


@app.get(
    "/students",
    response_model=list[schemas.StudentResponse]
)
def get_students(
    db: Session = Depends(get_db)
):
    return db.query(models.Student).all()


@app.post(
    "/workshops",
    response_model=schemas.WorkshopResponse,
    status_code=status.HTTP_201_CREATED
)
def create_workshop(
    workshop: schemas.WorkshopCreate,
    db: Session = Depends(get_db)
):
    new_workshop = models.Workshop(
        title=workshop.title,
        description=workshop.description,
        maximum_participants=workshop.maximum_participants,
        status=workshop.status,
        start_time=workshop.start_time
    )

    db.add(new_workshop)
    db.commit()
    db.refresh(new_workshop)

    return new_workshop


@app.get(
    "/workshops",
    response_model=list[schemas.WorkshopResponse]
)
def get_workshops(
    db: Session = Depends(get_db)
):
    return db.query(models.Workshop).all()


@app.get(
    "/workshops/{id}",
    response_model=schemas.WorkshopResponse
)
def get_workshop(
    id: int,
    db: Session = Depends(get_db)
):
    workshop = db.query(models.Workshop).filter(
        models.Workshop.id == id
    ).first()

    if not workshop:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workshop not found"
        )

    return workshop


@app.post(
    "/registrations",
    response_model=schemas.RegistrationResponse,
    status_code=status.HTTP_201_CREATED
)
def create_registration(
    registration: schemas.RegistrationCreate,
    db: Session = Depends(get_db)
):
    student = db.query(models.Student).filter(
        models.Student.id == registration.student_id
    ).first()

    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found"
        )

    workshop = db.query(models.Workshop).filter(
        models.Workshop.id == registration.workshop_id
    ).first()

    if not workshop:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workshop not found"
        )

    if student.status != "ACTIVE":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Student is inactive"
        )

    if workshop.status != "OPEN":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Workshop is closed"
        )

    if workshop.start_time <= datetime.utcnow():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Workshop has already started"
        )

    existed = db.query(models.Registration).filter(
        models.Registration.student_id == registration.student_id,
        models.Registration.workshop_id == registration.workshop_id,
        models.Registration.status == "REGISTERED"
    ).first()

    if existed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Student already registered"
        )

    current = db.query(models.Registration).filter(
        models.Registration.workshop_id == registration.workshop_id,
        models.Registration.status == "REGISTERED"
    ).count()

    if current >= workshop.maximum_participants:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Workshop is full"
        )

    new_registration = models.Registration(
        student_id=registration.student_id,
        workshop_id=registration.workshop_id
    )

    db.add(new_registration)
    db.commit()
    db.refresh(new_registration)

    return new_registration


@app.get(
    "/students/{id}/workshops",
    response_model=schemas.StudentWorkshopsResponse
)
def get_student_workshops(
    id: int,
    db: Session = Depends(get_db)
):
    student = db.query(models.Student).filter(
        models.Student.id == id
    ).first()

    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found"
        )

    workshops = []

    for registration in student.registrations:
        if registration.status == "REGISTERED":
            workshops.append(
                schemas.WorkshopInfo(
                    id=registration.workshop.id,
                    title=registration.workshop.title
                )
            )

    return schemas.StudentWorkshopsResponse(
        student_id=student.id,
        full_name=student.full_name,
        workshops=workshops
    )

@app.get(
    "/workshops/{id}/students",
    response_model=schemas.WorkshopStudentsResponse
)
def get_workshop_students(
    id: int,
    db: Session = Depends(get_db)
):
    workshop = db.query(models.Workshop).filter(
        models.Workshop.id == id
    ).first()

    if not workshop:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workshop not found"
        )

    students = []

    for registration in workshop.registrations:
        if registration.status == "REGISTERED":
            students.append(
                schemas.StudentInfo(
                    id=registration.student.id,
                    student_code=registration.student.student_code,
                    full_name=registration.student.full_name
                )
            )

    return schemas.WorkshopStudentsResponse(
        workshop_id=workshop.id,
        title=workshop.title,
        students=students
    )

@app.delete("/registrations/{id}")
def cancel_registration(
    id: int,
    db: Session = Depends(get_db)
):
    registration = db.query(models.Registration).filter(
        models.Registration.id == id
    ).first()

    if not registration:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Registration not found"
        )

    registration.status = "CANCELLED"

    db.commit()

    return {
        "message": "Registration cancelled successfully"
    }