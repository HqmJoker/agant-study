/**
 * 对应后端 Day 07 token_counter.py / context_budget.py 的前端轻量估算器
 * 用于流式输出期间及面板实时展示上下文预算与预估成本
 */

export function estimateTextTokens(text: string): number {
  if (!text) return 0
  // 中文字符约 1.5~2 token，英文/符号约 0.25~0.4 token
  const cjkMatches = text.match(/[\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]/g)
  const cjkCount = cjkMatches ? cjkMatches.length : 0
  const otherCount = text.length - cjkCount
  return Math.ceil(cjkCount * 1.6 + otherCount * 0.35)
}

export interface ContextBudgetResult {
  context_limit: number
  used_tokens: number
  remaining_tokens: number
  exceeded_tokens: number
  usage_ratio: number
}

export function calculateContextBudget(params: {
  context_limit: number
  system_tokens: number
  history_tokens: number
  user_tokens: number
  reserved_output_tokens: number
}): ContextBudgetResult {
  const {
    context_limit,
    system_tokens,
    history_tokens,
    user_tokens,
    reserved_output_tokens,
  } = params

  const used_tokens =
    Math.max(0, system_tokens) +
    Math.max(0, history_tokens) +
    Math.max(0, user_tokens) +
    Math.max(0, reserved_output_tokens)

  const remaining = context_limit - used_tokens
  return {
    context_limit,
    used_tokens,
    remaining_tokens: Math.max(remaining, 0),
    exceeded_tokens: Math.max(-remaining, 0),
    usage_ratio: context_limit > 0 ? Math.min(used_tokens / context_limit, 1) : 0,
  }
}

export function estimateCostUsd(params: {
  input_tokens: number
  output_tokens: number
  input_price_per_1m: number
  output_price_per_1m: number
}): number {
  const inputCost = (Math.max(0, params.input_tokens) / 1_000_000) * params.input_price_per_1m
  const outputCost = (Math.max(0, params.output_tokens) / 1_000_000) * params.output_price_per_1m
  return Number((inputCost + outputCost).toFixed(6))
}