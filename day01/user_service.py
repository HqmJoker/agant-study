class UserService:
    
    def __init__(self):
        # 保存用户数据
        self.users = {}
        self.next_id = 1
    
    """
    创建用户
    要求：
    1. name 不能为空
    2. age 必须大于 0
    3. email 不能为空
    4. 自动生成用户 ID
    """
    def create_user(self, name: str, age: int, email: str):

        # 校验
        if not name or not name.strip():
            raise ValueError("用户名不能为空")
        if not email or not email.strip():
            raise ValueError("邮箱不能为空")
        if not isinstance(age, int) or isinstance(age, bool) or age <= 0:
            raise ValueError("年龄必须是正整数")

        # 生成用户 ID
        user_id = self.next_id
        self.next_id += 1
        # 保存用户
        self.users[user_id] = {"name": name, "age": age, "email": email}
        return user_id
    
    """根据 ID 获取用户"""
    def get_user(self, user_id: int):
        return self.users.get(user_id)

    """更新用户信息，更新用户时，只允许修改 name、age、email 三个字段，不允许修改 id。"""
    def update_user(self, user_id: int, **kwargs):
        if not self.user_exists(user_id):
            raise ValueError("用户不存在")
            
        # 校验更新字段
        allowed_fields = {"name", "age", "email"}

        for key in kwargs:
            if key not in allowed_fields:
                raise ValueError(f"不允许修改字段 {key}")

        self._validate_user_data(kwargs)
        
        user = self.get_user(user_id)
        user.update(kwargs)
        return user    

    """数据格式校验"""
    def _validate_user_data(self, data):
        if "name" in data:
            if not isinstance(data["name"], str) or not data["name"].strip():
                raise ValueError("用户名不能为空")

        if "age" in data:
            if (
                not isinstance(data["age"], int)
                or isinstance(data["age"], bool)
                or data["age"] <= 0
            ):
                raise ValueError("年龄必须是正整数")

        if "email" in data:
            if not isinstance(data["email"], str) or not data["email"].strip():
                raise ValueError("邮箱不能为空")

    """删除用户"""
    def delete_user(self, user_id: int):
        if not self.user_exists(user_id):
            raise ValueError("用户不存在")

        del self.users[user_id]
        return user_id

    """获取所有用户"""
    def get_all_users(self):
        return list(self.users.values())

    """判断用户是否存在"""
    def user_exists(self, user_id: int) -> bool:
        return user_id in self.users
