from fastapi import APIRouter, HTTPException
from app.schemas.user import UserCreate, UserUpdate, UserPage, UserPageParams, UserResponse, UserNotFoundError, DuplicateUsernameError
from app.services import user_service 

router = APIRouter(prefix="/users", tags=["users"])   

@router.post("", response_model=UserResponse) 
async def creater_user(user: UserCreate):
    try:
        return user_service.creater_user(user)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("", response_model=UserPage) 
async def get_user_list(params: UserPageParams):
    return user_service.list_users(params)

@router.get("/{user_id}", response_model=UserResponse)
async def get_user_detail(user_id: int):
    try:
        return user_service.get_user(user_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(user_id: int, user: UserUpdate):
    try:
        return user_service.update_user(user_id, user)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except UserNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except DuplicateUsernameError as e:
        raise HTTPException(status_code=400 , detail=str(e))

@router.delete("/{user_id}", status_code=204)
async def delete_user(user_id: int):
    try:
        user_service.delete_user(user_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

