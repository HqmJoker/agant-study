from app.schemas.user import  UserCreate, UserUpdate, UserResponse, UserPage
from app.exceptions import UserNotFoundError, DuplicateUsernameError

users_db: dict[int, dict] = {}
_id_counter = 0

def create_user(data: UserCreate) -> UserResponse:
    global _id_counter
    # 校验用户名是否存在
    for user in users_db.values():
        if data.username == user["username"]:
            raise DuplicateUsernameError("用户名已存在")

    _id_counter += 1
    user = data.model_dump()
    user["id"] = _id_counter
    users_db[_id_counter] = user
    print("用户创建成功")
    return UserResponse.model_validate(user)

def list_users(page: int, page_size: int) -> UserPage:
    data = list(users_db.values())
    start = (page - 1) * page_size
    end = start + page_size
    return UserPage(
        total=len(users_db),
        page=page,
        page_size=page_size,
        items=data[start:end]
    )

def get_user(user_id: int) -> UserResponse:
    if user_id not in users_db:
        raise UserNotFoundError("用户不存在")
    print("用户获取成功")
    userInfo = users_db[user_id]
    return UserResponse.model_validate(userInfo)
    
def update_user(user_id: int, user: UserUpdate) -> UserResponse:
    if user_id not in users_db:
        raise UserNotFoundError("用户不存在")

    update_data = user.model_dump(exclude_unset=True)

    if not update_data:
        raise ValueError("至少需要提供一个更新字段")

    if any(value is None for value in update_data.values()):
        raise ValueError("更新字段不能为 null")

    if "username" in update_data:
        for uid, user in users_db.items():
            if uid != user_id and user["username"] == update_data["username"]:
                raise DuplicateUsernameError("用户名已存在")

    users_db[user_id].update(update_data)

    return UserResponse.model_validate(users_db[user_id])

def delete_user(user_id: int):
    if user_id not in users_db:
        raise UserNotFoundError("用户不存在")
    print("用户删除成功")
    del users_db[user_id]
