'''
创建 Tom	成功，ID 自动生成
查询 Tom	返回用户信息
更新 Tom 年龄	年龄更新成功
查询不存在的 ID	返回 None
删除 Tom	删除成功
再次查询 Tom	返回 None
创建空名称用户	抛出异常
创建负数年龄用户	抛出异常
查询全部用户	返回所有现存用户
'''
from user_service import UserService

class TestUserService:
    def __init__(self):
        self.users = UserService()

    def test_create_user(self, name: str, age: int, email: str):
        try:
            return self.users.create_user(name, age, email)
        except ValueError as e:
            print(f"创建用户失败：{e}")
            return None
    
    def test_get_user(self, user_id):
        user = self.users.get_user(user_id)
        return user
    
    def test_update_user(self, user_id, **kwargs):
        user = self.users.update_user(user_id, **kwargs)
        if not user:
            return None
        return user
    
    def test_delete_user(self, user_id):
        if not self.users.user_exists(user_id):
            return None
        self.users.delete_user(user_id)
        return user_id

    def test_get_all_users(self):
        return self.users.get_all_users()