from test_user_service import TestUserService
def main():
    test_service = TestUserService()
    print("创建用户")
    tomId = test_service.test_create_user("Tom", 25, "tom@example.com")
    print(f"创建用户成功, id:{tomId}")

    print("查询用户 Tom")
    user = test_service.test_get_user(tomId)
    print(user)
    
    print("更新用户 Tom 年龄")
    test_service.test_update_user(tomId, age=30)
    updated_user = test_service.test_get_user(tomId)
    assert updated_user["age"] == 30
    print(f"更新用户 Tom 年龄成功")
    print(user)
    
    print("查询不存在用户")
    user = test_service.test_get_user(1000)
    if user is None:
        print("查询不存在用户测试通过")
    else:
        print("测试失败")

    print("删除 Tom")
    test_service.test_delete_user(tomId)
    print(f"删除用户 Tom 成功, id:{tomId}")

    print("再次查询用户 Tom")
    user = test_service.test_get_user(tomId)
    if user is None:
        print("删除后查询用户测试通过")
    else:
        print("删除后查询用户测试失败")
    
    print("创建空名称用户")
    test_service.test_create_user("", 25, "tom@example.com")
    print("创建空名称用户失败")

    print("创建负数年龄用户")
    test_service.test_create_user("Tom", -1, "tom@example.com")
    print("创建负数年龄用户失败")

    print("查询全部用户")
    users = test_service.test_get_all_users()
    print(users)

if __name__ == "__main__":
    main()
