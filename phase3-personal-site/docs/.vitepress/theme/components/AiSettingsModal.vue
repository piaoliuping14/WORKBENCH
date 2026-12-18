<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import {
  Download,
  Eye,
  EyeOff,
  KeyRound,
  Loader2,
  Plus,
  RefreshCw,
  Trash2,
  Upload,
  Wifi,
  X
} from 'lucide-vue-next'
import {
  PROVIDER_PRESETS,
  fetchProviderModels,
  testProviderConnection,
  useAiProviders,
  type AiProviderConfig
} from '../composables/useAiProviders'

const {
  providers,
  activeId,
  isSettingsOpen,
  closeSettings,
  addFromPreset,
  updateProvider,
  deleteProvider,
  clearAll,
  exportConfig,
  importConfig
} = useAiProviders()

const activeSection = ref<'api'>('api')
const draft = ref<AiProviderConfig | null>(null)
const showKey = ref<boolean>(false)
const showPresetMenu = ref<boolean>(false)
const customModelMode = ref<boolean>(false)
const loadingModels = ref<boolean>(false)
const testing = ref<boolean>(false)
const feedback = ref<{ ok: boolean; text: string } | null>(null)
const fileInputEl = ref<HTMLInputElement | null>(null)

const availableModels = computed<string[]>(() => {
  if (!draft.value) return []
  const merged = new Set<string>(draft.value.savedModels || [])
  if (draft.value.model && !customModelMode.value) {
    merged.add(draft.value.model)
  }
  return Array.from(merged).filter(Boolean)
})

const selectedModelOption = computed<string>({
  get() {
    if (customModelMode.value || availableModels.value.length === 0) return '__custom__'
    return draft.value?.model || '__custom__'
  },
  set(val: string) {
    if (!draft.value) return
    if (val === '__custom__') {
      customModelMode.value = true
      return
    }
    customModelMode.value = false
    draft.value.model = val
    handleSave()
  }
})

watch(
  [isSettingsOpen, activeId, providers],
  () => {
    if (!isSettingsOpen.value) return
    syncDraft()
  },
  { immediate: true }
)

function syncDraft() {
  const found = providers.value.find((p) => p.id === activeId.value) || providers.value[0]
  if (found && activeId.value !== found.id) {
    activeId.value = found.id
  }
  draft.value = found ? { ...found, savedModels: [...(found.savedModels || [])] } : null
  customModelMode.value = false
  feedback.value = null
  showKey.value = false
  if (
    draft.value &&
    (!draft.value.savedModels || draft.value.savedModels.length === 0) &&
    draft.value.baseUrl.trim() &&
    (draft.value.apiKey.trim() || /localhost|127\.0\.0\.1/i.test(draft.value.baseUrl))
  ) {
    handleFetchModels(true)
  }
}

function selectProvider(id: string) {
  activeId.value = id
  syncDraft()
}

function handleSave(autoFetchIfEmpty = false) {
  if (!draft.value) return
  updateProvider(draft.value)
  feedback.value = { ok: true, text: '已保存' }
  if (
    autoFetchIfEmpty &&
    (!draft.value.savedModels || draft.value.savedModels.length === 0) &&
    draft.value.baseUrl.trim() &&
    (draft.value.apiKey.trim() || /localhost|127\.0\.0\.1/i.test(draft.value.baseUrl))
  ) {
    handleFetchModels(true)
  }
}

function handleAddPreset(presetIdx: number) {
  addFromPreset(PROVIDER_PRESETS[presetIdx])
  showPresetMenu.value = false
  syncDraft()
}

function handleDelete() {
  if (!draft.value) return
  if (providers.value.length <= 1) {
    feedback.value = { ok: false, text: '至少保留一个方案' }
    return
  }
  deleteProvider(draft.value.id)
  syncDraft()
}

async function handleFetchModels(silent = false) {
  if (!draft.value) return
  updateProvider(draft.value)
  loadingModels.value = true
  if (!silent) feedback.value = null
  try {
    const list = await fetchProviderModels(draft.value)
    draft.value.savedModels = list
    customModelMode.value = false
    if (list.length > 0 && !list.includes(draft.value.model)) {
      draft.value.model = list[0]
    }
    updateProvider(draft.value)
    feedback.value = { ok: true, text: `已拉取并保存 ${list.length} 个模型` }
  } catch (err: any) {
    if (!silent) {
      feedback.value = { ok: false, text: err?.message || '获取模型失败' }
    }
  } finally {
    loadingModels.value = false
  }
}

async function handleTest() {
  if (!draft.value) return
  updateProvider(draft.value)
  testing.value = true
  feedback.value = null
  const res = await testProviderConnection(draft.value)
  feedback.value = { ok: res.ok, text: res.message }
  testing.value = false
}

function handleExport() {
  const content = exportConfig(true)
  const blob = new Blob([content], { type: 'application/json;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = 'workbench-ai-config.json'
  a.click()
  URL.revokeObjectURL(url)
}

function triggerImport() {
  fileInputEl.value?.click()
}

async function handleImportFile(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  try {
    const text = await file.text()
    const count = importConfig(text)
    syncDraft()
    feedback.value = { ok: true, text: `已导入 ${count} 个方案` }
  } catch (err: any) {
    feedback.value = { ok: false, text: err?.message || '导入失败' }
  } finally {
    input.value = ''
  }
}

function handleClearAll() {
  clearAll()
  syncDraft()
  feedback.value = { ok: true, text: '已重置' }
}

const isLocalBackend = computed(() => draft.value?.protocol === 'local_backend')
</script>

<template>
  <Teleport to="body">
    <div v-if="isSettingsOpen" class="settings-backdrop" @click.self="closeSettings">
      <div class="settings-modal" role="dialog" aria-modal="true" aria-label="设置">
        <header class="settings-head">
          <h2 class="settings-title">设置</h2>
          <button class="icon-close" aria-label="关闭" @click="closeSettings">
            <X :size="17" :stroke-width="1.6" />
          </button>
        </header>

        <div class="settings-body">
          <nav class="settings-nav">
            <button
              class="settings-nav-item"
              :class="{ active: activeSection === 'api' }"
              @click="activeSection = 'api'"
            >
              <KeyRound :size="15" :stroke-width="1.6" />
              <span>API 配置</span>
            </button>
          </nav>

          <section v-if="activeSection === 'api' && draft" class="settings-content">
            <div class="provider-bar">
              <div class="provider-tabs">
                <button
                  v-for="p in providers"
                  :key="p.id"
                  class="tag-pill"
                  :class="{ active: activeId === p.id }"
                  @click="selectProvider(p.id)"
                >
                  {{ p.name || '未命名' }}
                </button>
              </div>

              <div class="add-wrap">
                <button class="tool-btn" @click="showPresetMenu = !showPresetMenu">
                  <Plus :size="14" :stroke-width="1.7" />
                  <span>新增</span>
                </button>
                <div v-if="showPresetMenu" class="preset-dropdown">
                  <button
                    v-for="(preset, idx) in PROVIDER_PRESETS"
                    :key="preset.label"
                    class="preset-option"
                    @click="handleAddPreset(idx)"
                  >
                    {{ preset.label }}
                  </button>
                </div>
              </div>
            </div>

            <div class="tool-field">
              <label>名称</label>
              <input v-model="draft.name" type="text" class="tool-input" @change="handleSave" />
            </div>

            <div class="tool-field" style="margin-top: 0.85rem">
              <label>Base URL</label>
              <input
                v-model="draft.baseUrl"
                type="text"
                class="tool-input"
                placeholder="https://api.deepseek.com"
                @change="handleSave(true)"
              />
            </div>

            <div v-if="!isLocalBackend" class="tool-field" style="margin-top: 0.85rem">
              <label>API Key</label>
              <div class="inline-row">
                <input
                  v-model="draft.apiKey"
                  :type="showKey ? 'text' : 'password'"
                  class="tool-input"
                  placeholder="sk-..."
                  autocomplete="off"
                  @change="handleSave(true)"
                />
                <button class="tool-btn" type="button" @click="showKey = !showKey">
                  <EyeOff v-if="showKey" :size="14" :stroke-width="1.6" />
                  <Eye v-else :size="14" :stroke-width="1.6" />
                </button>
              </div>
            </div>

            <div v-if="!isLocalBackend" class="tool-field" style="margin-top: 0.85rem">
              <label>Model</label>
              <div class="inline-row">
                <select v-model="selectedModelOption" class="tool-select">
                  <option v-for="m in availableModels" :key="m" :value="m">{{ m }}</option>
                  <option value="__custom__">自定义输入…</option>
                </select>
                <button
                  class="tool-btn"
                  type="button"
                  :disabled="loadingModels"
                  title="拉取模型列表"
                  @click="handleFetchModels(false)"
                >
                  <Loader2 v-if="loadingModels" :size="14" class="spin" />
                  <RefreshCw v-else :size="14" :stroke-width="1.6" />
                  <span>拉取</span>
                </button>
              </div>
              <input
                v-if="customModelMode || availableModels.length === 0"
                v-model="draft.model"
                type="text"
                class="tool-input"
                style="margin-top: 0.45rem"
                placeholder="输入模型名称"
                @change="handleSave"
              />
            </div>

            <details class="adv-details">
              <summary>高级选项</summary>
              <div class="form-grid" style="margin-top: 0.75rem">
                <div class="tool-field">
                  <label>接口格式</label>
                  <select v-model="draft.protocol" class="tool-select" @change="handleSave">
                    <option value="openai">通用（OpenAI 兼容）</option>
                    <option value="anthropic">Anthropic 原生</option>
                    <option value="gemini">Gemini 原生</option>
                  </select>
                </div>
                <div class="tool-field">
                  <label>Temperature</label>
                  <input
                    v-model.number="draft.temperature"
                    type="number"
                    min="0"
                    max="2"
                    step="0.1"
                    class="tool-input"
                    @change="handleSave"
                  />
                </div>
              </div>
              <div class="tool-field" style="margin-top: 0.75rem">
                <label>自定义 Headers</label>
                <input
                  v-model="draft.customHeaders"
                  type="text"
                  class="tool-input"
                  placeholder='{"X-Key":"val"}'
                  @change="handleSave"
                />
              </div>
            </details>

            <div class="action-row">
              <div class="action-left">
                <button class="tool-btn primary" @click="handleSave">保存</button>
                <button class="tool-btn" :disabled="testing" @click="handleTest">
                  <Loader2 v-if="testing" :size="14" class="spin" />
                  <Wifi v-else :size="14" :stroke-width="1.6" />
                  <span>测试连接</span>
                </button>
                <button class="tool-btn" title="删除当前方案" @click="handleDelete">
                  <Trash2 :size="14" :stroke-width="1.6" />
                </button>
              </div>

              <div class="action-right">
                <button class="tool-btn" title="导出配置" @click="handleExport">
                  <Download :size="13" :stroke-width="1.6" />
                </button>
                <button class="tool-btn" title="导入配置" @click="triggerImport">
                  <Upload :size="13" :stroke-width="1.6" />
                </button>
                <input
                  ref="fileInputEl"
                  type="file"
                  accept="application/json"
                  style="display: none"
                  @change="handleImportFile"
                />
                <button class="tool-btn" @click="handleClearAll">清空</button>
              </div>
            </div>

            <div v-if="feedback" class="feedback-box" :class="{ ok: feedback.ok, err: !feedback.ok }">
              {{ feedback.text }}
            </div>
          </section>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<style scoped>
.settings-backdrop {
  position: fixed;
  inset: 0;
  z-index: 200;
  background: rgba(11, 11, 11, 0.42);
  backdrop-filter: blur(4px);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 1rem;
}

.settings-modal {
  width: min(740px, 100%);
  max-height: 86vh;
  display: flex;
  flex-direction: column;
  background: var(--vp-c-bg);
  border: 1px solid var(--mono-hairline);
  border-radius: 8px;
  overflow: hidden;
  color: var(--vp-c-text-1);
}

.settings-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0.9rem 1.2rem;
  border-bottom: 1px solid var(--mono-hairline);
  background: var(--mono-surface);
}

.settings-title {
  margin: 0;
  font-size: 1rem;
  font-weight: 500;
}

.icon-close {
  background: none;
  border: 1px solid var(--mono-hairline);
  border-radius: 4px;
  padding: 0.3rem;
  color: var(--vp-c-text-2);
  cursor: pointer;
  display: inline-flex;
}

.icon-close:hover {
  border-color: var(--mono-ink);
  color: var(--mono-ink);
}

.settings-body {
  display: grid;
  grid-template-columns: 150px 1fr;
  overflow-y: auto;
  flex: 1;
}

.settings-nav {
  padding: 0.85rem 0.65rem;
  border-right: 1px solid var(--mono-hairline);
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
}

.settings-nav-item {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.5rem 0.7rem;
  border-radius: 4px;
  border: none;
  background: transparent;
  color: var(--vp-c-text-2);
  font-size: 0.84rem;
  font-weight: 500;
  cursor: pointer;
  text-align: left;
}

.settings-nav-item.active {
  background: var(--vp-c-brand-soft);
  color: var(--vp-c-brand-1);
}

.settings-content {
  padding: 1.15rem 1.25rem;
  background: var(--mono-surface);
}

.provider-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.65rem;
  padding-bottom: 0.9rem;
  margin-bottom: 0.9rem;
  border-bottom: 1px solid var(--mono-hairline);
}

.provider-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
}

.add-wrap {
  position: relative;
  flex-shrink: 0;
}

.preset-dropdown {
  position: absolute;
  right: 0;
  top: calc(100% + 4px);
  z-index: 20;
  min-width: 140px;
  padding: 0.3rem;
  border-radius: 6px;
  border: 1px solid var(--mono-hairline);
  background: var(--vp-c-bg);
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
}

.preset-option {
  padding: 0.4rem 0.65rem;
  border: none;
  border-radius: 4px;
  background: transparent;
  color: var(--vp-c-text-1);
  font-size: 0.82rem;
  text-align: left;
  cursor: pointer;
}

.preset-option:hover {
  background: var(--vp-c-brand-soft);
  color: var(--vp-c-brand-1);
}

.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.85rem;
}

.inline-row {
  display: flex;
  gap: 0.4rem;
}

.inline-row .tool-btn {
  flex-shrink: 0;
}

.adv-details {
  margin-top: 1rem;
  font-size: 0.8rem;
  color: var(--vp-c-text-2);
}

.adv-details summary {
  cursor: pointer;
  user-select: none;
}

.action-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  margin-top: 1.15rem;
  padding-top: 0.9rem;
  border-top: 1px solid var(--mono-hairline);
}

.action-left,
.action-right {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
}

.feedback-box {
  margin-top: 0.85rem;
  padding: 0.6rem 0.85rem;
  border-radius: 4px;
  font-size: 0.82rem;
  line-height: 1.5;
}

.feedback-box.ok {
  background: var(--vp-c-brand-soft);
  border: 1px solid var(--vp-c-brand-1);
  color: var(--vp-c-brand-1);
}

.feedback-box.err {
  background: rgba(185, 28, 28, 0.08);
  border: 1px solid rgba(185, 28, 28, 0.3);
  color: #b91c1c;
}

.spin {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

@media (max-width: 640px) {
  .settings-body {
    grid-template-columns: 1fr;
  }

  .settings-nav {
    flex-direction: row;
    border-right: none;
    border-bottom: 1px solid var(--mono-hairline);
  }

  .form-grid {
    grid-template-columns: 1fr;
  }
}
</style>
