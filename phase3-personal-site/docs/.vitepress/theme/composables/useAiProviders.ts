import { computed, ref, watch } from 'vue'

export type AiProtocol = 'openai' | 'anthropic' | 'gemini' | 'local_backend'

export interface AiProviderConfig {
  id: string
  name: string
  protocol: AiProtocol
  baseUrl: string
  apiKey: string
  model: string
  savedModels?: string[]
  customHeaders: string
  temperature: number
}

export interface ChatMessage {
  role: 'system' | 'user' | 'assistant'
  content: string
}

export interface ProviderPreset {
  label: string
  name: string
  protocol: AiProtocol
  baseUrl: string
  model: string
  temperature: number
}

export const PROVIDER_PRESETS: ProviderPreset[] = [
  {
    label: 'DeepSeek',
    name: 'DeepSeek',
    protocol: 'openai',
    baseUrl: 'https://api.deepseek.com',
    model: 'deepseek-chat',
    temperature: 0.2
  },
  {
    label: 'ChatGPT',
    name: 'ChatGPT',
    protocol: 'openai',
    baseUrl: 'https://api.openai.com',
    model: 'gpt-4o-mini',
    temperature: 0.2
  },
  {
    label: '本地 Ollama',
    name: '本地 Ollama',
    protocol: 'openai',
    baseUrl: 'http://127.0.0.1:11434',
    model: 'qwen2.5:7b',
    temperature: 0.2
  },
  {
    label: '自定义',
    name: '自定义模型',
    protocol: 'openai',
    baseUrl: '',
    model: '',
    temperature: 0.2
  }
]

const STORAGE_KEY = 'workbench_ai_providers_v1'
const ACTIVE_KEY = 'workbench_ai_active_id_v1'

function makeId(): string {
  return `p_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 7)}`
}

function defaultProviders(): AiProviderConfig[] {
  return [
    {
      id: 'preset_deepseek',
      name: 'DeepSeek',
      protocol: 'openai',
      baseUrl: 'https://api.deepseek.com',
      apiKey: '',
      model: 'deepseek-chat',
      customHeaders: '',
      temperature: 0.2
    }
  ]
}

// Singleton reactive state across the whole site
const providers = ref<AiProviderConfig[]>(defaultProviders())
const activeId = ref<string>('preset_deepseek')
const isSettingsOpen = ref<boolean>(false)
let initialized = false

function loadFromStorage() {
  if (initialized || typeof window === 'undefined') return
  initialized = true
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY)
    if (raw) {
      const parsed = JSON.parse(raw)
      if (Array.isArray(parsed) && parsed.length > 0) {
        providers.value = parsed
      }
    }
    const savedActive = window.localStorage.getItem(ACTIVE_KEY)
    if (savedActive && providers.value.some((p) => p.id === savedActive)) {
      activeId.value = savedActive
    } else if (providers.value.length > 0) {
      activeId.value = providers.value[0].id
    }
  } catch {
    // ignore storage errors
  }

  watch(
    providers,
    (val) => {
      try {
        window.localStorage.setItem(STORAGE_KEY, JSON.stringify(val))
      } catch {
        // ignore quota errors
      }
    },
    { deep: true }
  )

  watch(activeId, (val) => {
    try {
      window.localStorage.setItem(ACTIVE_KEY, val)
    } catch {
      // ignore
    }
  })
}

export function normalizeBaseUrl(raw: string): string {
  return raw.trim().replace(/\/+$/, '')
}

export function normalizeOpenAiV1Base(raw: string): string {
  const base = normalizeBaseUrl(raw)
  if (!base) return ''
  if (/\/v\d+(?:alpha|beta)?$/i.test(base)) return base
  return `${base}/v1`
}

export function parseCustomHeaders(raw: string): Record<string, string> {
  const trimmed = raw.trim()
  if (!trimmed) return {}
  const parsed = JSON.parse(trimmed)
  if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
    throw new Error('自定义 Headers 必须是 JSON 对象，例如 {"X-Title":"Workbench"}')
  }
  const out: Record<string, string> = {}
  for (const [k, v] of Object.entries(parsed)) {
    out[String(k)] = String(v)
  }
  return out
}

function formatNetworkError(err: unknown): string {
  const msg = err instanceof Error ? err.message : String(err)
  if (err instanceof TypeError || /Failed to fetch|NetworkError|Load failed/i.test(msg)) {
    return '连接失败（可能是浏览器 CORS 跨域限制或地址不可达）。请确认接口支持浏览器跨域、已开启本地服务（Ollama 需设置 OLLAMA_ORIGINS=*），或改用支持 CORS 的中转站。'
  }
  return msg
}

export async function fetchProviderModels(provider: AiProviderConfig): Promise<string[]> {
  if (provider.protocol === 'local_backend') {
    return ['chromadb-local']
  }
  const extra = parseCustomHeaders(provider.customHeaders)

  if (provider.protocol === 'gemini') {
    const base = normalizeBaseUrl(provider.baseUrl) || 'https://generativelanguage.googleapis.com'
    const url = `${base}/v1beta/models?key=${encodeURIComponent(provider.apiKey.trim())}`
    const res = await fetch(url, { headers: extra })
    if (!res.ok) throw new Error(`HTTP ${res.status}: ${(await res.text()).slice(0, 180)}`)
    const data = await res.json()
    return (data.models || [])
      .map((m: any) => String(m.name || '').replace(/^models\//, ''))
      .filter(Boolean)
  }

  if (provider.protocol === 'anthropic') {
    return [
      'claude-3-7-sonnet-latest',
      'claude-3-5-sonnet-latest',
      'claude-3-5-haiku-latest'
    ]
  }

  // OpenAI-compatible
  const v1 = normalizeOpenAiV1Base(provider.baseUrl)
  if (!v1) throw new Error('请先填写 Base URL')
  const headers: Record<string, string> = { ...extra }
  if (provider.apiKey.trim()) {
    headers.Authorization = `Bearer ${provider.apiKey.trim()}`
  }
  const res = await fetch(`${v1}/models`, { headers })
  if (!res.ok) throw new Error(`HTTP ${res.status}: ${(await res.text()).slice(0, 180)}`)
  const data = await res.json()
  const list = Array.isArray(data.data) ? data.data : Array.isArray(data.models) ? data.models : []
  return list.map((m: any) => String(m.id || m.name || '')).filter(Boolean).sort()
}

export async function testProviderConnection(
  provider: AiProviderConfig
): Promise<{ ok: boolean; message: string }> {
  try {
    const extra = parseCustomHeaders(provider.customHeaders)

    if (provider.protocol === 'local_backend') {
      const base = normalizeBaseUrl(provider.baseUrl) || 'http://127.0.0.1:8000'
      const res = await fetch(`${base}/health`, { headers: extra })
      if (!res.ok) return { ok: false, message: `HTTP ${res.status}：本地后端未就绪` }
      return { ok: true, message: '本地 ChromaDB 后端连接正常' }
    }

    if (provider.protocol === 'gemini') {
      const models = await fetchProviderModels(provider)
      return { ok: true, message: `连通正常，可用模型 ${models.length} 个` }
    }

    if (provider.protocol === 'anthropic') {
      const base = normalizeBaseUrl(provider.baseUrl) || 'https://api.anthropic.com'
      const res = await fetch(`${base}/v1/messages`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'x-api-key': provider.apiKey.trim(),
          'anthropic-version': '2023-06-01',
          'anthropic-dangerous-direct-browser-access': 'true',
          ...extra
        },
        body: JSON.stringify({
          model: provider.model || 'claude-3-5-haiku-latest',
          max_tokens: 4,
          messages: [{ role: 'user', content: 'ping' }]
        })
      })
      if (!res.ok) {
        return { ok: false, message: `HTTP ${res.status}: ${(await res.text()).slice(0, 180)}` }
      }
      return { ok: true, message: 'Anthropic 接口连通正常' }
    }

    // OpenAI-compatible: try /models first
    const v1 = normalizeOpenAiV1Base(provider.baseUrl)
    if (!v1) return { ok: false, message: '请先填写 Base URL' }
    const headers: Record<string, string> = { ...extra }
    if (provider.apiKey.trim()) headers.Authorization = `Bearer ${provider.apiKey.trim()}`

    const res = await fetch(`${v1}/models`, { headers })
    if (res.ok) {
      const data = await res.json().catch(() => ({}))
      const count = Array.isArray(data.data) ? data.data.length : 0
      return {
        ok: true,
        message: count > 0 ? `连通正常，获取到 ${count} 个模型` : '接口连通正常'
      }
    }
    return { ok: false, message: `HTTP ${res.status}: ${(await res.text()).slice(0, 180)}` }
  } catch (err) {
    return { ok: false, message: formatNetworkError(err) }
  }
}

export async function streamProviderChat(
  provider: AiProviderConfig,
  messages: ChatMessage[],
  onDelta: (chunk: string) => void,
  signal?: AbortSignal
): Promise<void> {
  if (provider.protocol === 'local_backend') {
    throw new Error('当前选中方案为「本地 RAG 后端」，仅用于向量检索，请切换至一个对话模型（如 DeepSeek / Ollama）进行 AI 问答。')
  }

  const extra = parseCustomHeaders(provider.customHeaders)
  const temp = Number.isFinite(provider.temperature) ? provider.temperature : 0.2

  try {
    if (provider.protocol === 'gemini') {
      const base = normalizeBaseUrl(provider.baseUrl) || 'https://generativelanguage.googleapis.com'
      const model = provider.model.trim() || 'gemini-2.0-flash'
      const sysMsg = messages.find((m) => m.role === 'system')?.content || ''
      const userParts = messages
        .filter((m) => m.role !== 'system')
        .map((m) => ({
          role: m.role === 'assistant' ? 'model' : 'user',
          parts: [{ text: m.content }]
        }))

      const url = `${base}/v1beta/models/${encodeURIComponent(model)}:streamGenerateContent?alt=sse&key=${encodeURIComponent(provider.apiKey.trim())}`
      const res = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', ...extra },
        body: JSON.stringify({
          systemInstruction: sysMsg ? { parts: [{ text: sysMsg }] } : undefined,
          contents: userParts,
          generationConfig: { temperature: temp }
        }),
        signal
      })
      if (!res.ok) throw new Error(`HTTP ${res.status}: ${(await res.text()).slice(0, 220)}`)
      await readSseLines(res, (dataStr) => {
        try {
          const obj = JSON.parse(dataStr)
          const text = obj?.candidates?.[0]?.content?.parts?.[0]?.text
          if (text) onDelta(text)
        } catch {
          // ignore partial JSON
        }
      })
      return
    }

    if (provider.protocol === 'anthropic') {
      const base = normalizeBaseUrl(provider.baseUrl) || 'https://api.anthropic.com'
      const sysMsg = messages.find((m) => m.role === 'system')?.content || ''
      const res = await fetch(`${base}/v1/messages`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'x-api-key': provider.apiKey.trim(),
          'anthropic-version': '2023-06-01',
          'anthropic-dangerous-direct-browser-access': 'true',
          ...extra
        },
        body: JSON.stringify({
          model: provider.model.trim() || 'claude-3-5-sonnet-latest',
          max_tokens: 2048,
          temperature: temp,
          stream: true,
          system: sysMsg || undefined,
          messages: messages.filter((m) => m.role !== 'system')
        }),
        signal
      })
      if (!res.ok) throw new Error(`HTTP ${res.status}: ${(await res.text()).slice(0, 220)}`)
      await readSseLines(res, (dataStr) => {
        try {
          const obj = JSON.parse(dataStr)
          if (obj.type === 'content_block_delta' && obj.delta?.text) {
            onDelta(obj.delta.text)
          }
        } catch {
          // ignore
        }
      })
      return
    }

    // OpenAI-compatible (DeepSeek, Ollama, OpenAI, Custom Relay)
    const v1 = normalizeOpenAiV1Base(provider.baseUrl)
    if (!v1) throw new Error('请先在 API 设置中填写 Base URL')
    if (!provider.model.trim()) throw new Error('请先在 API 设置中填写 Model 名称')

    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      ...extra
    }
    if (provider.apiKey.trim()) {
      headers.Authorization = `Bearer ${provider.apiKey.trim()}`
    }

    const res = await fetch(`${v1}/chat/completions`, {
      method: 'POST',
      headers,
      body: JSON.stringify({
        model: provider.model.trim(),
        temperature: temp,
        stream: true,
        messages
      }),
      signal
    })
    if (!res.ok) throw new Error(`HTTP ${res.status}: ${(await res.text()).slice(0, 220)}`)

    await readSseLines(res, (dataStr) => {
      if (dataStr === '[DONE]') return
      try {
        const obj = JSON.parse(dataStr)
        const delta = obj?.choices?.[0]?.delta?.content
        if (delta) onDelta(delta)
      } catch {
        // ignore keepalive chunks
      }
    })
  } catch (err: any) {
    if (err?.name === 'AbortError') return
    throw new Error(formatNetworkError(err))
  }
}

async function readSseLines(res: Response, onData: (payload: string) => void): Promise<void> {
  if (!res.body) {
    const text = await res.text()
    onData(text)
    return
  }
  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const lines = buffer.split(/\r?\n/)
    buffer = lines.pop() || ''
    for (const line of lines) {
      const trimmed = line.trim()
      if (!trimmed.startsWith('data:')) continue
      const payload = trimmed.slice(5).trim()
      if (payload) onData(payload)
    }
  }
}

export function useAiProviders() {
  loadFromStorage()

  const activeProvider = computed<AiProviderConfig | null>(() => {
    return providers.value.find((p) => p.id === activeId.value) || providers.value[0] || null
  })

  function addFromPreset(preset: ProviderPreset): AiProviderConfig {
    const item: AiProviderConfig = {
      id: makeId(),
      name: preset.name,
      protocol: preset.protocol,
      baseUrl: preset.baseUrl,
      apiKey: '',
      model: preset.model,
      customHeaders: '',
      temperature: preset.temperature
    }
    providers.value.push(item)
    activeId.value = item.id
    return item
  }

  function updateProvider(updated: AiProviderConfig) {
    const idx = providers.value.findIndex((p) => p.id === updated.id)
    if (idx !== -1) {
      providers.value[idx] = { ...updated }
    }
  }

  function deleteProvider(id: string) {
    providers.value = providers.value.filter((p) => p.id !== id)
    if (activeId.value === id) {
      activeId.value = providers.value[0]?.id || ''
    }
  }

  function clearAll() {
    providers.value = defaultProviders()
    activeId.value = providers.value[0].id
    if (typeof window !== 'undefined') {
      window.localStorage.removeItem(STORAGE_KEY)
      window.localStorage.removeItem(ACTIVE_KEY)
    }
  }

  function exportConfig(stripKeys = true): string {
    const sanitized = providers.value.map((p) => ({
      ...p,
      apiKey: stripKeys ? '' : p.apiKey
    }))
    return JSON.stringify(
      { version: 1, activeId: activeId.value, providers: sanitized },
      null,
      2
    )
  }

  function importConfig(jsonStr: string): number {
    const parsed = JSON.parse(jsonStr)
    const list = Array.isArray(parsed) ? parsed : parsed?.providers
    if (!Array.isArray(list) || list.length === 0) {
      throw new Error('无效的配置 JSON')
    }
    const valid: AiProviderConfig[] = list.map((p: any) => ({
      id: String(p.id || makeId()),
      name: String(p.name || '未命名方案'),
      protocol: (['openai', 'anthropic', 'gemini', 'local_backend'].includes(p.protocol)
        ? p.protocol
        : 'openai') as AiProtocol,
      baseUrl: String(p.baseUrl || ''),
      apiKey: String(p.apiKey || ''),
      model: String(p.model || ''),
      savedModels: Array.isArray(p.savedModels) ? p.savedModels.map(String).filter(Boolean) : [],
      customHeaders: String(p.customHeaders || ''),
      temperature: Number.isFinite(Number(p.temperature)) ? Number(p.temperature) : 0.2
    }))
    providers.value = valid
    activeId.value =
      parsed?.activeId && valid.some((p) => p.id === parsed.activeId)
        ? parsed.activeId
        : valid[0].id
    return valid.length
  }

  function openSettings() {
    isSettingsOpen.value = true
  }

  function closeSettings() {
    isSettingsOpen.value = false
  }

  async function refreshProviderModels(id: string): Promise<string[]> {
    const target = providers.value.find((p) => p.id === id)
    if (!target) return []
    const list = await fetchProviderModels(target)
    const nextModel = target.model && list.includes(target.model) ? target.model : list[0] || target.model
    updateProvider({
      ...target,
      savedModels: list,
      model: nextModel
    })
    return list
  }

  return {
    providers,
    activeId,
    activeProvider,
    isSettingsOpen,
    openSettings,
    closeSettings,
    addFromPreset,
    updateProvider,
    deleteProvider,
    refreshProviderModels,
    clearAll,
    exportConfig,
    importConfig
  }
}
