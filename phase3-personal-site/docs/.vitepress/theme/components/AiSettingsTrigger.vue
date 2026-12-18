<script setup lang="ts">
import { Settings } from 'lucide-vue-next'
import { useAiProviders } from '../composables/useAiProviders'

const { openSettings } = useAiProviders()
</script>

<template>
  <button class="nav-ai-btn" title="AI API 设置" @click="openSettings">
    <Settings :size="15" :stroke-width="1.6" />
    <span>设置</span>
  </button>
</template>

<style scoped>
.nav-ai-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.32rem;
  margin-left: 0.75rem;
  padding: 0.28rem 0.6rem;
  border-radius: 4px;
  border: 1px solid var(--mono-hairline);
  background: transparent;
  color: var(--vp-c-text-2);
  font-size: 0.78rem;
  font-weight: 500;
  cursor: pointer;
  transition: border-color 0.15s ease, color 0.15s ease;
}

.nav-ai-btn:hover {
  border-color: var(--vp-c-brand-1);
  color: var(--vp-c-brand-1);
}
</style>
