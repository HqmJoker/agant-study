任务一：封装 APIClient
创建 api_client.py：
要求：
1. 使用 httpx.AsyncClient。
2. 支持配置基础 URL。
3. 支持 GET 请求参数。
4. 支持 POST JSON 请求体。
5. 设置请求超时。
6. 检查 HTTP 状态码。
7. 对请求异常进行合理处理。
8. 支持关闭客户端、释放资源

任务二：并发请求
创建 main.py：

使用 APIClient 并发请求以下三个接口：
接口	请求方式	地址
用户信息	GET	/users/1
文章信息	GET	/posts/1
待办事项	GET	/todos/1

基础 URL：https://jsonplaceholder.typicode.com

要求：
- 使用 asyncio.gather()。
- 统计总耗时。
- 输出三个接口的结果。
- 某个请求发生异常时，不能简单地让其他请求结果全部丢失。需要考虑单个任务的异常隔离。


1. HTTP 请求中，Headers 和 Body 分别承担什么作用？
Headers保存请求/响应头相关的信息，如content-type，method等内容
Body保留请求/响应体相关的信息，如请求的params，data，响应的data，msg，status等信息

2. GET 请求中的 params 和 POST 请求中的 json 参数有什么区别？
Get请求中的params会直接拼接到请求的url中，而POST请求中json参数会放在请求体body中

3. HTTP 401、403、404、429 分别代表什么？
401表示未授权
403表示没有权限
404表示资源不存在
429表示请求频率过快，在AI聊天应用开发中遇见频率会多点

4. requests.get(url) 如果服务器一直没有响应，会有什么问题？应该如何处理？
程序可能长时间等待服务器响应；如果服务器一直没有响应，程序最后会超时报错；
可以设置请求超时时间和重试，设置最大重试次数，超过最大重试次数后，抛出异常。

5. 为什么在 Agent 应用中，多个 HTTP API 请求适合使用 httpx.AsyncClient 和 asyncio.gather？
可以并发处理多个请求，提高程序运行效率
可以统一设置超时以及重试机制，统一处理异常情况
