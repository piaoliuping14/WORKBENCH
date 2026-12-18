<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { withBase } from 'vitepress'
import MiniSearch from 'minisearch'
import { Download, Loader2, Send, Sparkles, Square } from 'lucide-vue-next'
import {
  streamProviderChat,
  useAiProviders,
  type ChatMessage
} from '../composables/useAiProviders'

interface ManualMeta {
  file_name: string
  chip_model: string
  chunks: number
  max_page: number
}

interface RawChunk {
  i: number
  f: number
  p: number
  c: string
  t: string
}

interface StaticIndexPayload {
  manuals: ManualMeta[]
  docs: RawChunk[]
}

interface CitationItem {
  file_name: string
  chapter: string
  page_number: number
  content: string
}

const { activeProvider, updateProvider, refreshProviderModels } = useAiProviders()

interface QuickOption {
  value: string
  label: string
}

const quickOptions = computed<QuickOption[]>(() => {
  const p = activeProvider.value
  if (!p) return []
  const hasUrl = Boolean(p.baseUrl.trim())
  const isLocal = /localhost|127\.0\.0\.1/i.test(p.baseUrl)
  const hasKey = Boolean(p.apiKey.trim())
  if (!hasUrl || (!hasKey && !isLocal)) return []

  const models = new Set<string>(p.savedModels || [])
  if (p.model.trim()) models.add(p.model.trim())

  return Array.from(models).map((m) => ({
    value: m,
    label: `${p.name || '未命名'} · ${m}`
  }))
})

const selectedQuickOption = computed<string>({
  get: () => activeProvider.value?.model || '',
  set: (model: string) => {
    if (!activeProvider.value) return
    updateProvider({ ...activeProvider.value, model })
  }
})

const indexLoading = ref<boolean>(true)
const manuals = ref<ManualMeta[]>([])
const question = ref<string>('')
const answer = ref<string>('')
const errorMsg = ref<string>('')
const streaming = ref<boolean>(false)
let abortCtrl: AbortController | null = null

let miniSearch: MiniSearch | null = null
let rawDocsMap = new Map<number, RawChunk>()

const QUICK_QUESTIONS = [
  'TIM3 部分重映射引脚怎么配？',
  'ADC 采样周期和校准流程是什么？',
  '独立看门狗 IWDG 怎么配置？'
]

function cjkTokenize(text: string): string[] {
  return text.match(/[\u4e00-\u9fa5]|[A-Za-z0-9_]+/g) || []
}

onMounted(async () => {
  try {
    const res = await fetch(withBase('/data/stm32-index.json'))
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    const data: StaticIndexPayload = await res.json()
    manuals.value = data.manuals || []

    const ms = new MiniSearch({
      idField: 'i',
      fields: ['c', 't'],
      storeFields: ['i'],
      tokenize: cjkTokenize,
      searchOptions: {
        boost: { c: 2.2 },
        prefix: true,
        fuzzy: 0.15
      }
    })
    for (const d of data.docs) rawDocsMap.set(d.i, d)
    ms.addAll(data.docs)
    miniSearch = ms
  } catch (err: any) {
    errorMsg.value = err?.message || '手册索引加载失败'
  } finally {
    indexLoading.value = false
  }

  const p = activeProvider.value
  if (p) {
    const isLocal = /localhost|127\.0\.0\.1/i.test(p.baseUrl)
    if (p.baseUrl.trim() && (p.apiKey.trim() || isLocal) && (!p.savedModels || p.savedModels.length === 0)) {
      refreshProviderModels(p.id).catch(() => {})
    }
  }
})

function retrieveTop5(q: string): CitationItem[] {
  if (!miniSearch) return []
  const results = miniSearch.search(q, {
    combineWith: 'OR',
    prefix: true,
    fuzzy: 0.15
  })
  const out: CitationItem[] = []
  for (const r of results) {
    const doc = rawDocsMap.get(Number(r.id))
    if (!doc) continue
    const m = manuals.value[doc.f]
    if (!m) continue
    out.push({
      file_name: m.file_name,
      chapter: doc.c,
      page_number: doc.p,
      content: doc.t
    })
    if (out.length >= 5) break
  }
  return out
}

async function ask(customQ?: string) {
  if (typeof customQ === 'string') {
    question.value = customQ
  }
  errorMsg.value = ''
  answer.value = ''

  const q = question.value.trim()
  if (!q) return

  if (!activeProvider.value) {
    errorMsg.value = '请先在顶栏「设置」中配置 API'
    return
  }

  const top5 = retrieveTop5(q)
  const contextBlock =
    top5.length > 0
      ? top5
          .map(
            (h, idx) =>
              `[片段 ${idx + 1}] ${h.file_name} | P.${h.page_number} | ${h.chapter}\n${h.content}`
          )
          .join('\n\n')
      : '（未匹配到直接相关的手册原文）'

  const messages: ChatMessage[] = [
    {
      role: 'system',
      content:
        '你是严谨的 STM32 硬件工程师助手。请严格依据下方提供的官方中文参考手册原文回答问题，禁止编造寄存器位或引脚编号；回答中必须标注出处页码（如 P.178）。'
    },
    {
      role: 'user',
      content: `问题：${q}\n\n手册原文参考：\n\n${contextBlock}`
    }
  ]

  streaming.value = true
  abortCtrl = new AbortController()
  try {
    await streamProviderChat(
      activeProvider.value,
      messages,
      (delta) => {
        answer.value += delta
      },
      abortCtrl.signal
    )
  } catch (err: any) {
    errorMsg.value = err?.message || '请求失败'
  } finally {
    streaming.value = false
    abortCtrl = null
  }
}

function stop() {
  abortCtrl?.abort()
}
</script>

<template>
  <div class="manual-ai">
    <div class="tool-panel">
      <div class="ai-head">
        <div class="ai-title-wrap">
          <Sparkles :size="15" :stroke-width="1.6" class="ai-icon" />
          <span class="ai-heading">STM32 手册问答</span>
        </div>

        <select
          v-model="selectedQuickOption"
          class="provider-select"
          aria-label="切换模型"
        >
          <option v-if="quickOptions.length === 0" value="" disabled>未配置 API</option>
          <option v-for="opt in quickOptions" :key="opt.value" :value="opt.value">
            {{ opt.label }}
          </option>
        </select>
      </div>

      <div class="ask-row">
        <input
          v-model="question"
          type="text"
          class="tool-input"
          placeholder="输入 STM32 寄存器、外设或引脚问题…"
          :disabled="indexLoading"
          @keydown.enter="ask()"
        />
        <button v-if="!streaming" class="tool-btn primary" :disabled="indexLoading" @click="ask()">
          <Loader2 v-if="indexLoading" :size="14" class="spin" />
          <Send v-else :size="14" :stroke-width="1.6" />
          <span>提问</span>
        </button>
        <button v-else class="tool-btn danger" @click="stop">
          <Square :size="13" :stroke-width="1.6" />
          <span>停止</span>
        </button>
      </div>

      <div class="quick-row">
        <button v-for="q in QUICK_QUESTIONS" :key="q" class="tag-pill" @click="ask(q)">
          {{ q }}
        </button>
      </div>

      <div v-if="errorMsg" class="err-box">{{ errorMsg }}</div>
      <div v-if="answer" class="ai-output">{{ answer }}</div>

      <div class="manual-dl-bar">
        <span class="dl-label">参考手册原件</span>
        <div class="dl-links">
          <a
            :href="withBase('/downloads/STM32F10xxx-CN.pdf')"
            download="STM32F10xxx参考手册（中文）.pdf"
            class="tool-btn"
          >
            <Download :size="13" :stroke-width="1.6" />
            <span>中文版 PDF</span>
          </a>
          <a
            :href="withBase('/downloads/STM32F10xxx-EN.pdf')"
            download="STM32F10xxx参考手册（英文）.pdf"
            class="tool-btn"
          >
            <Download :size="13" :stroke-width="1.6" />
            <span>英文版 PDF</span>
          </a>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.ai-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  margin-bottom: 0.9rem;
}

.ai-title-wrap {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
}

.ai-heading {
  font-size: 0.92rem;
  font-weight: 500;
}

.ai-icon {
  color: var(--vp-c-brand-1);
}

.provider-select {
  font-family: var(--vp-font-family-mono);
  font-size: 0.75rem;
  padding: 0.25rem 0.6rem;
  border-radius: 4px;
  border: 1px solid var(--mono-hairline);
  color: var(--vp-c-text-1);
  background: var(--vp-c-bg);
  cursor: pointer;
}

.provider-select:focus {
  outline: none;
  border-color: var(--vp-c-brand-1);
}

.ask-row {
  display: flex;
  gap: 0.5rem;
}

.ask-row .tool-input {
  flex: 1 1 220px;
}

.quick-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
  margin-top: 0.85rem;
}

.err-box {
  margin-top: 0.85rem;
  padding: 0.65rem 0.9rem;
  border-radius: 4px;
  background: rgba(185, 28, 28, 0.08);
  border: 1px solid rgba(185, 28, 28, 0.3);
  color: #b91c1c;
  font-size: 0.84rem;
}

.ai-output {
  margin-top: 1.1rem;
  padding: 1rem;
  border-radius: 4px;
  border: 1px solid var(--mono-hairline);
  background: var(--vp-c-bg);
  font-size: 0.92rem;
  line-height: 1.75;
  white-space: pre-wrap;
  word-break: break-word;
}

.manual-dl-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  margin-top: 1.25rem;
  padding-top: 0.9rem;
  border-top: 1px solid var(--mono-hairline);
}

.dl-label {
  font-size: 0.8rem;
  color: var(--vp-c-text-3);
}

.dl-links {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
}

.dl-links .tool-btn {
  text-decoration: none;
}

.spin {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
</style>
