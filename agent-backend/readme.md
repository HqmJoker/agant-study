Day 06 实战：将 Day 05 用户管理 API 改造为数据库版本

agent-backend/
├── data/
│   └── app.db
├── app/
│   ├── main.py
│   ├── database.py
│   ├── exceptions.py
│   ├── models/
│   │   ├── __init__.py
│   │   └── user.py
│   ├── routers/
│   │   └── users.py
│   ├── schemas/
│   │   └── user.py
│   └── services/
│       └── user_service.py
└── requirements.txt

具体功能
接口	方法	要求
/users	POST	创建用户
/users	GET	分页查询用户
/users/{id}	GET	查询用户详情
/users/{id}	PATCH	修改用户
/users/{id}	DELETE	删除用户

业务约束
1. 用户名不能重复。
2. 邮箱不能重复。
3. 用户创建时必须校验用户名、年龄、邮箱和密码。
4. 用户更新时只修改提交的字段。
5. 空 PATCH 请求应拒绝。
6. 用户不存在时返回 404。
7. 用户名或邮箱重复时返回 400 或 409。
8. 密码不能出现在 API 响应中。
9. 使用 Depends(get_db) 注入 Session。
10. 数据必须真正保存到 SQLite，重启服务后仍然存在。

注意两项工程要求：
- 数据库的唯一约束必须真正定义在 Model 中，不能只依赖 Python 查询判断重复，因为并发情况下仍可能出现竞争条件。
- 写入发生异常时需要 rollback，不能让数据库 Session 停留在失败事务状态。
