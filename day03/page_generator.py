"""
目标：实现一个通用分页生成器。

要求：
1. 接收数据列表和每页数量。
2. 每次只生成一页数据。
3. 支持最后一页不足 page_size 条数据。
4. page_size 必须是正整数，且不能是 bool。
5. 数据为空时不报错。
6. 返回页码、数据和当前页数据数量
预期数据结构：
{
    "page": 1,
    "data": [
        {"id": 1},
        {"id": 2}
    ],
    "count": 2
}
测试数据：
users = [
    {"id": i, "name": f"user_{i}"}
    for i in range(1, 8)
]

for page in paginate(users, 3):
    print(page)
    
预期结果：
- 第 1 页：3 条数据
- 第 2 页：3 条数据
- 第 3 页：1 条数据

"""
def paginate(data, page_size):

    # 校验 page_size
    if not isinstance(page_size, int) or isinstance(page_size, bool) or page_size <= 0:
        raise ValueError("page_size 必须是正整数")
    
    # 校验 data
    if not data:
        return {
            "page": 0,
            "data": [],
            "count": 0
        }

    # 遍历数据
    for i in range(0, len(data), page_size):
        yield {
            "page": i // page_size + 1,
            "data": data[i:i + page_size],
            "count": len(data[i:i + page_size])
        }

user = [
    {"id": i, "name": f"user_{i}"}
    for i in range(1, 8)
]

for page in paginate(user, 3):
    print(page)