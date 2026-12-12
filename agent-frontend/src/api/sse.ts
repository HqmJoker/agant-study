import { API_BASE_URL, ApiError, extractErrorMessage } from './http'

export interface SSECallbacks {
  onChunk: (content: string) => void
  onMeta?: (meta: { conversation_id?: string }) => void
  onError?: (errorType: string, message: string) => void
  onDone?: () => void
}

export async function postSSE(
  path: string,
  body: unknown,
  callbacks: SSECallbacks,
  signal?: AbortSignal
): Promise<void> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'text/event-stream',
    },
    body: JSON.stringify(body),
    signal,
  })

  if (!response.ok) {
    const detail = await extractErrorMessage(response)
    throw new ApiError(response.status, detail)
  }

  if (!response.body) {
    throw new Error('浏览器不支持流式响应或响应体为空')
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder('utf-8')
  let buffer = ''
  let finished = false

  const processBlock = (rawBlock: string) => {
    const block = rawBlock.trim()
    if (!block) return

    let eventName = 'message'
    const dataLines: string[] = []

    for (const line of block.split('\n')) {
      if (!line || line.startsWith(':')) continue
      if (line.startsWith('event:')) {
        eventName = line.slice(6).trim()
      } else if (line.startsWith('data:')) {
        dataLines.push(line.slice(5).trimStart())
      }
    }

    if (dataLines.length === 0) return
    const payload = dataLines.join('\n')

    if (payload === '[DONE]') {
      finished = true
      callbacks.onDone?.()
      return
    }

    if (eventName === 'error') {
      try {
        const parsed = JSON.parse(payload) as { type?: string; error?: string }
        callbacks.onError?.(parsed.type || 'stream_error', parsed.error || '流式生成发生错误')
      } catch {
        callbacks.onError?.('stream_error', payload)
      }
      finished = true
      return
    }

    if (eventName === 'meta') {
      try {
        const parsed = JSON.parse(payload) as { conversation_id?: string }
        callbacks.onMeta?.(parsed)
      } catch {
        // ignore invalid meta
      }
      return
    }

    try {
      const parsed = JSON.parse(payload) as { content?: string; conversation_id?: string }
      if (parsed.conversation_id) {
        callbacks.onMeta?.({ conversation_id: parsed.conversation_id })
      }
      if (typeof parsed.content === 'string') {
        callbacks.onChunk(parsed.content)
      }
    } catch {
      // 兼容纯文本 data 行
      callbacks.onChunk(payload)
    }
  }

  try {
    while (true) {
      const { value, done } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })
      // 统一换行符，解决 \r\n\r\n 与 \n\n 差异
      buffer = buffer.replace(/\r\n/g, '\n')

      let separatorIndex = buffer.indexOf('\n\n')
      while (separatorIndex !== -1) {
        const eventBlock = buffer.slice(0, separatorIndex)
        buffer = buffer.slice(separatorIndex + 2)
        processBlock(eventBlock)
        if (finished) return
        separatorIndex = buffer.indexOf('\n\n')
      }
    }

    buffer += decoder.decode()
    buffer = buffer.replace(/\r\n/g, '\n')
    if (buffer.trim()) {
      processBlock(buffer)
    }

    if (!finished) {
      callbacks.onDone?.()
    }
  } finally {
    reader.releaseLock()
  }
}