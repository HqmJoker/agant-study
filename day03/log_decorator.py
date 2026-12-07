import time
from functools import wraps
"""
目标：实现一个通用日志装饰器，记录函数执行信息。

要求：
1. 支持任意位置参数和关键字参数。
2. 记录函数名称。
3. 记录执行开始和结束时间。
4. 统计函数执行耗时。
5. 保留原函数返回值。
6. 捕获异常并记录错误，然后继续抛出异常。
7. 使用 functools.wraps。
"""
def log_execution(func):

    @wraps(func)
    def wrapper(*args, **kwargs):

        # 记录开始时间
        start_time = time.perf_counter()
        # 打印函数名称
        print(f"函数 {func.__name__} 开始执行")

        try:
            result = func(*args, **kwargs)
            print(f"函数 {func.__name__} 执行成功")
            return result

        except Exception as e:
            print(f"函数 {func.__name__} 执行异常：{e}")
            raise

        finally:
            end_time = time.perf_counter()
            print(f"函数 {func.__name__} 执行耗时：{end_time - start_time:.4f} 秒")

    return wrapper


@log_execution
def get_user(user_id):
    time.sleep(1)

    return {
        "id": user_id,
        "name": "张三"
    }


if __name__ == "__main__":
    result = get_user(1001)
    print(result)