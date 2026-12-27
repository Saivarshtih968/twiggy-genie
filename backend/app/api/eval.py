
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth.dependencies import get_db
from app.auth.security import create_access_token, hash_password
from app.models.user import User
from app.models.profile import UserProfile
from app.schemas.eval import EvalTokenRequest, EvalTokenResponse


router = APIRouter(
    prefix="/eval",
    tags=["Evaluation"]
)


@router.post(
    "/token",
    response_model=EvalTokenResponse
)
def create_eval_token(
    request: EvalTokenRequest,
    db: Session = Depends(get_db)
):
    # Create a fresh evaluation user
    user = User(
        id=str(uuid.uuid4()),
        name="Evaluation User",
        email=f"eval-{uuid.uuid4()}@twiggygenie.local",
        hashed_password=hash_password(uuid.uuid4().hex)
    )

    db.add(user)
    db.flush()

    # Create the evaluation user's profile
    profile = UserProfile(
        user_id=user.id,
        city=request.city,
        diet=request.diet,
        allergens=request.allergens,
        default_budget=request.budget
    )

    db.add(profile)

    try:
        db.commit()
        db.refresh(user)

        token = create_access_token(user.id)

        return {"token": token}

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not create evaluation user"
        )
