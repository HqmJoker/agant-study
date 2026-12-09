
def calculate_context_budget(
    context_limit: int,
    system_tokens: int,
    history_tokens: int,
    user_tokens: int,
    reserved_output_tokens: int,
):
    """计算上下文剩余 Token 预算"""

    values = {
        "context_limit": context_limit,
        "system_tokens": system_tokens,
        "history_tokens": history_tokens,
        "user_tokens": user_tokens,
        "reserved_output_tokens": reserved_output_tokens,
    }

    for name, value in values.items():
        if value < 0:
            raise ValueError(f"{name} 不能为负数")

    used_tokens = (
        system_tokens
        + history_tokens
        + user_tokens
        + reserved_output_tokens
    )

    remaining_tokens = context_limit - used_tokens

    return {
        "context_limit": context_limit,
        "used_tokens": used_tokens,
        "remaining_tokens": max(remaining_tokens, 0),
        "exceeded_tokens": max(-remaining_tokens, 0)
    }


if __name__ == "__main__":
    result = calculate_context_budget(
        context_limit=128000,
        system_tokens=2000,
        history_tokens=30000,
        user_tokens=5000,
        reserved_output_tokens=4000,
    )

    print(result)
