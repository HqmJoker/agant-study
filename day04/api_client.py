import httpx

class APIClient:

    def __init__(self, base_url, timeout=10):
        self.base_url = base_url
        self.timeout = timeout
        self.client = None

    async def __aenter__(self):
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()

    async def get(self, path, params=None, headers=None):
        if self.client is None:
            raise RuntimeError("请先通过 async with 初始化 APIClient")

        response = await self.client.get(
            path,
            params=params,
            headers=headers
        )

        response.raise_for_status()
        return response.json()

    async def post(self, path, data=None, headers=None):
        if self.client is None:
            raise RuntimeError("请先通过 async with 初始化 APIClient")

        response = await self.client.post(
            path,
            json=data,
            headers=headers
        )

        response.raise_for_status()
        return response.json()

    async def close(self):
        if self.client is not None:
            await self.client.aclose()
            self.client = None
