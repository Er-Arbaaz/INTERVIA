
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database.connection import get_db
from models.user import User
from models.candidate import Candidate
from schemas.user import SignupRequest, LoginRequest
from pwdlib import PasswordHash


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)

password_hash = PasswordHash.recommended()


def get_or_create_candidate(db: Session, user: User):
    """
    Return the candidate linked to this user.
    Create one only when no linked candidate exists.
    """

    candidate = (
        db.query(Candidate)
        .filter(Candidate.user_id == user.id)
        .first()
    )

    if candidate:
        return candidate

    candidate = Candidate(
        user_id=user.id,
        name=user.name,
        skill="auto",
        candidate_type="technical"
    )

    db.add(candidate)

    try:
        db.commit()
        db.refresh(candidate)
        return candidate

    except IntegrityError:
        # Handles simultaneous login requests safely.
        db.rollback()

        candidate = (
            db.query(Candidate)
            .filter(Candidate.user_id == user.id)
            .first()
        )

        if candidate:
            return candidate

        raise HTTPException(
            status_code=500,
            detail="Unable to initialize candidate profile."
        )


@router.post("/signup")
def signup(
    user_data: SignupRequest,
    db: Session = Depends(get_db)
):
    existing_user = (
        db.query(User)
        .filter(User.email == user_data.email)
        .first()
    )

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    new_user = User(
        name=user_data.name,
        email=user_data.email,
        password_hash=password_hash.hash(user_data.password)
    )

    try:
        db.add(new_user)
        db.flush()

        new_candidate = Candidate(
            user_id=new_user.id,
            name=new_user.name,
            skill="auto",
            candidate_type="technical"
        )

        db.add(new_candidate)
        db.commit()

        db.refresh(new_user)
        db.refresh(new_candidate)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="Email already registered or candidate profile could not be created."
        )

    return {
        "message": "User registered successfully",
        "id": new_user.id,
        "candidate_id": new_candidate.id,
        "name": new_user.name,
        "email": new_user.email
    }


@router.post("/login")
def login(
    user_data: LoginRequest,
    db: Session = Depends(get_db)
):
    user = (
        db.query(User)
        .filter(User.email == user_data.email)
        .first()
    )

    if not user or not password_hash.verify(
        user_data.password,
        user.password_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    candidate = get_or_create_candidate(db, user)

    return {
        "message": "Login successful",
        "id": user.id,
        "candidate_id": candidate.id,
        "name": user.name,
        "email": user.email
    }
