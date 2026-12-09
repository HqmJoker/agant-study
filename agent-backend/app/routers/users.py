from fastapi import APIRouter, HTTPException, Query, Depends
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from app.schemas.user import UserCreate, UserUpdate, UserPage, UserResponse
from app.exceptions import UserNotFoundError, UserCreateError, UserUpdateError, DuplicateUsernameError, DuplicateEmailError
from app.services import user_service 

from app.database import get_db

router = APIRouter(prefix="/users", tags=["users"])   

@router.post("", response_model = UserResponse, status_code=201)
async def create_user(user: UserCreate, db: Session = Depends(get_db)):
    try:
        return user_service.create_user(user, db)
    except UserCreateError as e:
        raise HTTPException(status_code = 400, detail = str(e))
    except DuplicateUsernameError as e:
        raise HTTPException(status_code = 409, detail = str(e))
    except DuplicateEmailError as e:
        raise HTTPException(status_code = 409, detail = str(e))
    except ValueError as e:
        raise HTTPException(status_code = 400, detail = str(e))

@router.get("", response_model = UserPage) 
async def get_user_list(
    page: int = Query(default = 1, ge = 1),
    page_size: int = Query(default = 10, ge = 1, le = 100),
    db: Session = Depends(get_db)
):
    return user_service.list_users(page, page_size, db)

@router.get("/{user_id}", response_model = UserResponse)
async def get_user_detail(user_id: int, db: Session = Depends(get_db)):
    try:
        return user_service.get_user(user_id, db)
    except UserNotFoundError as e:
        raise HTTPException(status_code = 404, detail = str(e))

@router.patch("/{user_id}", response_model = UserResponse)
async def update_user(user_id: int, user: UserUpdate, db: Session = Depends(get_db)):
    try:
        return user_service.update_user(user_id, user, db)
    except UserNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except DuplicateUsernameError as e:
        raise HTTPException(status_code=409, detail=str(e))
    except DuplicateEmailError as e:
        raise HTTPException(status_code=409, detail=str(e))
    except UserUpdateError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/{user_id}", status_code=204)
async def delete_user(user_id: int, db: Session = Depends(get_db)):
    try:
        user_service.delete_user(user_id, db)
    except UserNotFoundError as e:
        raise HTTPException(status_code = 404, detail = str(e))
    except SQLAlchemyError as e:
        raise HTTPException(status_code = 500, detail = str(e))

