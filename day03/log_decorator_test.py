import io
import re
import time
import unittest
from contextlib import redirect_stdout

from log_decorator import log_execution, get_user


def capture(func, *args, **kwargs):
    """调用 func 并返回 (返回值, 标准输出内容)。"""
    buf = io.StringIO()
    with redirect_stdout(buf):
        result = func(*args, **kwargs)
    return result, buf.getvalue()


class TestLogExecution(unittest.TestCase):
    def test_return_result(self):
        """保留原函数返回值。"""
        result, _ = capture(get_user, 1001)
        self.assertEqual(result, {"id": 1001, "name": "张三"})

    def test_func_name(self):
        """functools.wraps 生效，__name__ 仍为原函数名。"""
        self.assertEqual(get_user.__name__, "get_user")

    def test_func_metadata(self):
        """__wrapped__ 指向原函数。"""
        self.assertTrue(hasattr(get_user, "__wrapped__"))

    def test_args_pos(self):
        @log_execution
        def add(a, b):
            return a + b

        result, _ = capture(add, 2, 3)
        self.assertEqual(result, 5)

    def test_kwargs(self):
        @log_execution
        def greet(name, greeting="你好"):
            return f"{greeting}，{name}"

        result, _ = capture(greet, name="张三", greeting="Hello")
        self.assertEqual(result, "Hello，张三")

    def test_mix_args_kwargs(self):
        @log_execution
        def build(a, b, c=0):
            return (a, b, c)

        result, _ = capture(build, 1, 2, c=3)
        self.assertEqual(result, (1, 2, 3))

    def test_log_func_name(self):
        """输出中包含函数名。"""
        _, output = capture(get_user, 1)
        self.assertIn("函数 get_user 开始执行", output)

    def test_log_execution_time(self):
        """输出中包含耗时统计。"""
        _, output = capture(get_user, 1)
        self.assertRegex(output, rf"函数 {get_user.__name__} 执行耗时：\d+\.\d{{4}} 秒")

    def test_execution_time_reasonable(self):
        """耗时统计应接近实际运行时间。"""

        @log_execution
        def slow():
            time.sleep(0.1)

        _, output = capture(slow)
        elapsed = float(re.search(rf"函数 {slow.__name__} 执行耗时：([\d.]+) 秒", output).group(1))
        self.assertGreaterEqual(elapsed, 0.1)

    def test_raise_exception(self):
        """原函数异常时装饰器应继续抛出。"""

        @log_execution
        def boom():
            raise ValueError("出错了")

        with self.assertRaises(ValueError):
            capture(boom)

    def test_log_exception(self):
        """异常信息被打印出来。"""

        @log_execution
        def boom():
            raise ValueError("出错了")

        buf = io.StringIO()
        try:
            with redirect_stdout(buf):
                boom()
        except ValueError:
            pass
        self.assertIn(f"函数 {boom.__name__} 执行异常：出错了", buf.getvalue())

    def test_log_execution_time_even_with_exception(self):
        """finally 中的耗时统计在异常时也会执行。"""

        @log_execution
        def boom():
            raise RuntimeError("fail")

        buf = io.StringIO()
        try:
            with redirect_stdout(buf):
                boom()
        except RuntimeError:
            pass
        self.assertIn(f"函数 {boom.__name__} 执行耗时", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
