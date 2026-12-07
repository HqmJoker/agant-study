"""
创建 main.py：

使用 APIClient 并发请求以下三个接口：
接口	请求方式	地址
用户信息	GET	/users/1
文章信息	GET	/posts/1
待办事项	GET	/todos/1

要求：
- 使用 asyncio.gather()。
- 统计总耗时。
- 输出三个接口的结果。
- 某个请求发生异常时，不能简单地让其他请求结果全部丢失。需要考虑单个任务的异常隔离。
"""

import asyncio
import time

from api_client import APIClient

async def safe_request(name, api, path):
    """单个请求异常隔离。"""
    try:
        result = await api.get(path)
        return {
            "name": name,
            "success": True,
            "data": result
        }
    except Exception as e:
        return {
            "name": name,
            "success": False,
            "error": str(e)
        }


async def main():

    base_url = "https://jsonplaceholder.typicode.com"

    async with APIClient(base_url, timeout=10) as api:

        # GET 请求
        user = await api.get("/users/1")
        print("用户信息：", user)

        # POST 请求
        body = {
            "title": "foo",
            "body": "bar",
            "userId": 1
        }

        post_result = await api.post("/posts", data=body)
        print("创建文章：", post_result)

        # 并发请求
        tasks = [
            safe_request("用户信息", api, "/users/1"),
            safe_request("文章信息", api, "/posts/1"),
            safe_request("待办事项", api, "/todos/1"),
            safe_request("错误接口", api, "/invalid-endpoint")
        ]

        start = time.perf_counter()

        results = await asyncio.gather(*tasks)

        elapsed = time.perf_counter() - start

        print(f"\n并发请求总耗时：{elapsed:.4f} 秒")

        for result in results:
            if result["success"]:
                print(f'{result["name"]}：请求成功')
                print(result["data"])
            else:
                print(f'{result["name"]}：请求失败')
                print(result["error"])


if __name__ == "__main__":
    asyncio.run(main())
