import tiktoken

class TokenCounter:
    """Token 数量计算工具"""

    def __init__(self, encoding_name="cl100k_base"):
        try:
            self.encoding = tiktoken.get_encoding(encoding_name)
        except ValueError as e:
            raise ValueError(f"不支持的 Tokenizer 编码：{encoding_name}") from e
        self.encoding = tiktoken.get_encoding(encoding_name)

    def count_tokens(self, text: str) -> int:
        """计算文本 Token 数量"""
        if not text:
            return 0

        tokens = self.encoding.encode(text)
        return len(tokens)

    def estimate_cost(
        self,
        input_tokens: int,
        output_tokens: int,
        input_price: float,
        output_price: float,
    ) -> float:
        """估算 API 调用成本，价格单位为美元 / 100万 Tokens"""
        if min(input_tokens, output_tokens) < 0:
            raise ValueError("Token 数量不能为负数")

        if min(input_price, output_price) < 0:
            raise ValueError("Token 单价不能为负数")
        input_cost = input_tokens / 1_000_000 * input_price
        output_cost = output_tokens / 1_000_000 * output_price

        return round(input_cost + output_cost, 8)


if __name__ == "__main__":
    counter = TokenCounter()

    text = "你好，我正在学习 Agent 开发。"

    tokens = counter.count_tokens(text)

    print("原始文本：", text)
    print("Token 数量：", tokens)

    cost = counter.estimate_cost(
        input_tokens=tokens,
        output_tokens=100,
        input_price=1,
        output_price=4,
    )

    print("预估调用成本：", cost, "USD")
