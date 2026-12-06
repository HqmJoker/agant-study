import asyncio
import time


# 统一处理超时和普通异常
async def timeout_handler(coro, name, timeout, semaphore):
    try:
        async with semaphore:
            result = await asyncio.wait_for(coro, timeout)

        return {
            "status": 1,
            "data": result,
            "error": None
        }

    except asyncio.TimeoutError:
        return {
            "status": 0,
            "data": None,
            "error": f"{name} 超时"
        }

    except Exception as e:
        return {
            "status": 0,
            "data": None,
            "error": f"{name} 执行失败：{e}"
        }


async def get_weather(delay):
    await asyncio.sleep(delay)
    return {"weather": "晴"}


async def get_user(delay):
    await asyncio.sleep(delay)
    return {
        "name": "张三",
        "age": 30
    }


async def get_orders(delay):
    await asyncio.sleep(delay)
    return {
        "order_id": 123456,
        "total_price": 100.00
    }


async def main():
    start = time.perf_counter()

    timeout = 2.5
    semaphore = asyncio.Semaphore(3)

    results = await asyncio.gather(
        timeout_handler(
            get_weather(3), "天气接口", timeout, semaphore
        ),
        timeout_handler(
            get_user(2), "用户接口", timeout, semaphore
        ),
        timeout_handler(
            get_orders(1), "订单接口", timeout, semaphore
        )
    )

    end = time.perf_counter()

    for name, result in zip(
        ["天气", "用户", "订单"], results
    ):
        print(f"{name}: {result}")

    print(f"总耗时: {end - start:.2f}秒")


if __name__ == "__main__":
    asyncio.run(main())