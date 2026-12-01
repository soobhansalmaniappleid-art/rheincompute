from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.auth.security import get_user
from app.core.database import get_db
from app.core.models import User
from app.core.rate_limits import limit_operation
from app.inference.schemas import PlaygroundInput
from app.inference.service import complete

router = APIRouter(tags=["inference playground"])


@router.post("/customer/playground")
def playground(data: PlaygroundInput, db: Session = Depends(get_db), user: User = Depends(get_user)):
    limit_operation(db, user, "playground.request", limit=10)
    return complete(db, user, data)
