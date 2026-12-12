import { nextTick, ref, type Ref } from 'vue'

export function useAutoScroll(containerRef: Ref<HTMLElement | null>) {
  const isAtBottom = ref(true)

  function handleScroll() {
    const el = containerRef.value
    if (!el) return
    const distanceToBottom = el.scrollHeight - el.scrollTop - el.clientHeight
    isAtBottom.value = distanceToBottom < 48
  }

  async function scrollToBottom(force = false) {
    await nextTick()
    const el = containerRef.value
    if (!el) return
    if (force || isAtBottom.value) {
      el.scrollTop = el.scrollHeight
      isAtBottom.value = true
    }
  }

  return {
    isAtBottom,
    handleScroll,
    scrollToBottom,
  }
}