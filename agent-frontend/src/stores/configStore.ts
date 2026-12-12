import { defineStore } from 'pinia'
import { ref, watch } from 'vue'
import type { AgentRole } from '@/types/chat'

const STORAGE_KEY = 'agent_workbench_config_v1'

interface PersistedConfig {
  role: AgentRole
  temperature: number
  top_p: number
  max_tokens: number
  streamEnabled: boolean
  contextLimit: number
  inputPricePer1M: number
  outputPricePer1M: number
  inspectorOpen: boolean
}

const defaultConfig: PersistedConfig = {
  role: 'python_expert',
  temperature: 0.7,
  top_p: 0.9,
  max_tokens: 1024,
  streamEnabled: true,
  contextLimit: 128000,
  inputPricePer1M: 1,
  outputPricePer1M: 4,
  inspectorOpen: true,
}

function loadInitialConfig(): PersistedConfig {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return defaultConfig
    return { ...defaultConfig, ...JSON.parse(raw) }
  } catch {
    return defaultConfig
  }
}

export const useConfigStore = defineStore('config', () => {
  const initial = loadInitialConfig()

  const role = ref<AgentRole>(initial.role)
  const temperature = ref<number>(initial.temperature)
  const top_p = ref<number>(initial.top_p)
  const max_tokens = ref<number>(initial.max_tokens)
  const streamEnabled = ref<boolean>(initial.streamEnabled)
  const contextLimit = ref<number>(initial.contextLimit)
  const inputPricePer1M = ref<number>(initial.inputPricePer1M)
  const outputPricePer1M = ref<number>(initial.outputPricePer1M)
  const inspectorOpen = ref<boolean>(initial.inspectorOpen)

  watch(
    [
      role,
      temperature,
      top_p,
      max_tokens,
      streamEnabled,
      contextLimit,
      inputPricePer1M,
      outputPricePer1M,
      inspectorOpen,
    ],
    () => {
      const data: PersistedConfig = {
        role: role.value,
        temperature: temperature.value,
        top_p: top_p.value,
        max_tokens: max_tokens.value,
        streamEnabled: streamEnabled.value,
        contextLimit: contextLimit.value,
        inputPricePer1M: inputPricePer1M.value,
        outputPricePer1M: outputPricePer1M.value,
        inspectorOpen: inspectorOpen.value,
      }
      localStorage.setItem(STORAGE_KEY, JSON.stringify(data))
    }
  )

  function resetModelParams() {
    temperature.value = 0.7
    top_p.value = 0.9
    max_tokens.value = 1024
  }

  return {
    role,
    temperature,
    top_p,
    max_tokens,
    streamEnabled,
    contextLimit,
    inputPricePer1M,
    outputPricePer1M,
    inspectorOpen,
    resetModelParams,
  }
})