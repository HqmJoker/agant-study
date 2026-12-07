"""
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

GET 成功	返回 JSON 数据
POST 成功	返回创建结果
GET 404	能识别 HTTP 错误
请求超时	能识别超时异常
并发请求	多个请求可以正常执行
客户端关闭	能正确释放资源
"""

import httpx
import asyncio

# config
default_url = "https://jsonplaceholder.typicode.com"
timeout = 10

class APIClient:
    url = ""
    def __init__(self, base_url=default_url):
        self.url = base_url

    def get(self, path, params=None, headers=None, timeout=timeout):
        print(f"GET {self.url}{path}")
        print(f"params: {params}")
        print(f"headers: {headers}")
        try:
            res = httpx.get(self.url + path, params=params, headers=headers, timeout=timeout)
            res.raise_for_status()
            return res.json()
        except httpx.HTTPError as e:
            print("请求错误", e)
            return None
        except Exception as e:
            print("请求异常", e)
            return None

    def post(self, path, data=None, headers=None):
        try:
            res = httpx.post(self.url + path, json=data, headers=headers)
            res.raise_for_status()
            return res.json()
        except httpx.HTTPError as e:
            print("请求错误", e)
            return None
        except Exception as e:
            print("请求异常", e)
            return None

async def main():
    api = APIClient()
    # GET 成功	返回 JSON 数据
    res_get = api.get("/users/1")
    print(res_get)

    # POST 成功	返回创建结果
    body = {
        "title": 'foo',
        "body": 'bar',
        "userId": 1,
    }
    headers = {
        'Content-type': 'application/json; charset=UTF-8',
    }
    res_post = api.post("/posts", data=body, headers=headers)
    print(res_post)

    # GET 404	能识别 HTTP 错误
    res_get_404 = api.get("/users/1000")
    print(res_get_404)

    # 请求超时	能识别超时异常
    res_get_timeout = api.get("/users/1", timeout=1)
    print(res_get_timeout)

    # 并发请求	多个请求可以正常执行
    urls = [
        "https://jsonplaceholder.typicode.com/users/1",
        "https://jsonplaceholder.typicode.com/posts/1",
        "https://jsonplaceholder.typicode.com/todos/1"
    ]

    async with httpx.AsyncClient(timeout=10) as client:
        req_list = []
        for url in urls: 
            req_list.append(client.get(url))
        
        results = await asyncio.gather(*req_list)

        for result in results:
            print(result)


if __name__ == "__main__":
    asyncio.run(main())