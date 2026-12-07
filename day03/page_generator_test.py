import unittest

from page_generator import paginate


def build_users(n):
    """生成 1 ~ n 的测试用户数据。"""
    return [{"id": i, "name": f"user_{i}"} for i in range(1, n + 1)]


class TestPaginate(unittest.TestCase):
    # ---------- 需求 1 & 6：返回值结构、页码、数量 ----------
    def test_return_structure(self):
        """每页返回 page / data / count 三个字段。"""
        page = next(paginate(build_users(3), 3))
        self.assertEqual(set(page.keys()), {"page", "data", "count"})

    def test_page_and_count(self):
        """页码从 1 开始，count 等于本页实际数据量。"""
        pages = list(paginate(build_users(7), 3))
        self.assertEqual([p["page"] for p in pages], [1, 2, 3])
        self.assertEqual([p["count"] for p in pages], [3, 3, 1])

    def test_count_matches_data_length(self):
        """count 与 data 长度一致。"""
        for page in paginate(build_users(7), 3):
            self.assertEqual(page["count"], len(page["data"]))

    # ---------- 需求 2：每次只生成一页 ----------
    def test_is_generator(self):
        """返回的是生成器，支持逐页消费。"""
        gen = paginate(build_users(7), 3)
        self.assertTrue(hasattr(gen, "__next__"))
        self.assertEqual(next(gen)["page"], 1)
        self.assertEqual(next(gen)["page"], 2)
        self.assertEqual(next(gen)["page"], 3)

    # ---------- 需求 3：最后一页不足 page_size ----------
    def test_normal_pagination(self):
        """7 条数据按 3 分页，得到 3 / 3 / 1。"""
        users = build_users(7)
        pages = list(paginate(users, 3))
        self.assertEqual(len(pages), 3)
        self.assertEqual([p["count"] for p in pages], [3, 3, 1])

    def test_page_data_content(self):
        """每页数据内容为正确的切片。"""
        users = build_users(7)
        pages = list(paginate(users, 3))
        self.assertEqual(pages[0]["data"], users[0:3])
        self.assertEqual(pages[1]["data"], users[3:6])
        self.assertEqual(pages[2]["data"], users[6:7])

    def test_exact_division(self):
        """能整除时不应产生多余的空白页。"""
        pages = list(paginate(build_users(6), 3))
        self.assertEqual(len(pages), 2)
        self.assertEqual([p["count"] for p in pages], [3, 3])

    def test_page_size_larger_than_data(self):
        """page_size 大于数据量时只有一页。"""
        pages = list(paginate(build_users(7), 10))
        self.assertEqual(len(pages), 1)
        self.assertEqual(pages[0]["count"], 7)

    def test_page_size_equals_data_length(self):
        """page_size 恰好等于数据量时只有一页。"""
        pages = list(paginate(build_users(3), 3))
        self.assertEqual(len(pages), 1)
        self.assertEqual(pages[0]["count"], 3)

    def test_page_size_one(self):
        """page_size 为 1 时逐条分页。"""
        pages = list(paginate(build_users(3), 1))
        self.assertEqual([p["count"] for p in pages], [1, 1, 1])

    def test_single_item(self):
        """只有一条数据时也正常分页。"""
        pages = list(paginate(build_users(1), 3))
        self.assertEqual(len(pages), 1)
        self.assertEqual(pages[0]["count"], 1)

    # ---------- 需求 4：page_size 必须是正整数，且不能是 bool ----------
    def test_page_size_zero(self):
        with self.assertRaises(ValueError):
            list(paginate(build_users(3), 0))

    def test_page_size_negative(self):
        with self.assertRaises(ValueError):
            list(paginate(build_users(3), -1))

    def test_page_size_float(self):
        with self.assertRaises(ValueError):
            list(paginate(build_users(3), 2.5))

    def test_page_size_string(self):
        with self.assertRaises(ValueError):
            list(paginate(build_users(3), "3"))

    def test_page_size_none(self):
        with self.assertRaises(ValueError):
            list(paginate(build_users(3), None))

    def test_page_size_bool(self):
        """bool 是 int 的子类，也必须被拒绝。"""
        with self.assertRaises(ValueError):
            list(paginate(build_users(3), True))

    def test_error_raised_lazily(self):
        """生成器函数：调用时不校验，开始迭代时才抛错。"""
        gen = paginate(build_users(3), 0)  # 不应在此处报错
        with self.assertRaises(ValueError):
            next(gen)

    # ---------- 需求 5：数据为空时不报错 ----------
    def test_empty_data_no_error(self):
        """空数据不抛异常，且不产生任何页。"""
        self.assertEqual(list(paginate([], 3)), [])

    def test_empty_data_stop_iteration(self):
        """空数据迭代立即结束。"""
        with self.assertRaises(StopIteration):
            next(paginate([], 3))


if __name__ == "__main__":
    unittest.main()
