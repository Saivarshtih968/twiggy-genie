
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.user import User
from app.schemas.auth import SignupRequest
from app.auth.security import hash_password, verify_password


def create_user(
    db: Session,
    user_data: SignupRequest
) -> User:
    """Register a new user."""

    normalized_email = str(user_data.email).strip().lower()

    existing_user = db.query(User).filter(
        User.email == normalized_email
    ).first()

    if existing_user:
        raise ValueError("Email is already registered")

    new_user = User(
        name=user_data.name.strip(),
        email=normalized_email,
        hashed_password=hash_password(user_data.password)
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        return new_user

    except IntegrityError:
        db.rollback()
        raise ValueError("Email is already registered")

    except Exception:
        db.rollback()
        raise


def authenticate_user(
    db: Session,
    email: str,
    password: str
) -> User | None:
    """Verify login credentials and return the user."""

    normalized_email = email.strip().lower()

    user = db.query(User).filter(
        User.email == normalized_email
    ).first()

    if user is None or not user.is_active:
        return None

    if not verify_password(password, user.hashed_password):
        return None

    return user
