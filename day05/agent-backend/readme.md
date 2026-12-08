Day 05 实战：用户管理 API

业务需求
开发一个用户管理服务，提供以下功能：
API	Method	功能
/users	POST	创建用户
/users	GET	分页查询用户
/users/{user_id}	GET	查询用户详情
/users/{user_id}	PUT	修改用户信息
/users/{user_id}	DELETE	删除用户

具体要求
1. 数据模型

用户至少包含：
- id：自动生成。
- username：3–20 个字符，必填。
- age：1–120。
- email：合法邮箱。
- password：至少 6 位。
要求请求模型和响应模型分开，响应中不能包含 password。

2. 数据存储
今天暂时使用 Python 字典模拟数据库：users_db = {}

3. 分页查询

接口：
GET /users?page=1&page_size=10

要求：
- page 从 1 开始。
- page_size 范围为 1–100。
- 返回 total、page、page_size、items。

4. 数据校验

使用 Pydantic 完成字段校验。

5. 异常处理

至少覆盖：
- 用户不存在：404。
- 用户名重复：400。
- 参数非法：422。
- 更新时不能修改用户 id。
6. 工程结构

按照前面介绍的目录结构拆分 Router、Schema 和 Service。

创建用户成功：
``` json
{
  "id": 1,
  "username": "tom",
  "age": 25,
  "email": "tom@example.com"
}
```
分页查询：
``` json
{
  "total": 2,
  "page": 1,
  "page_size": 10,
  "items": []
}
```