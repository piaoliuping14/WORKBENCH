<script setup lang="ts">
import { withBase } from 'vitepress'
import { ArrowUpRight, Bluetooth, BookOpen, Cpu } from 'lucide-vue-next'
</script>

<template>
  <div class="lab-directory">
    <a :href="withBase('/lab/stm32-calc')" class="lab-row">
      <div class="lab-row-left">
        <span class="mono-eyebrow">01</span>
        <Cpu :size="18" :stroke-width="1.5" class="lab-icon" />
        <div>
          <div class="lab-name">STM32 参数计算</div>
          <div class="lab-sub">定时器 PSC / ARR · PWM 占空比 · ADC 分压与限流电阻</div>
        </div>
      </div>
      <ArrowUpRight :size="16" :stroke-width="1.5" class="lab-arrow" />
    </a>

    <a :href="withBase('/lab/airlink-studio')" class="lab-row">
      <div class="lab-row-left">
        <span class="mono-eyebrow">02</span>
        <Bluetooth :size="18" :stroke-width="1.5" class="lab-icon" />
        <div>
          <div class="lab-name">AirLink Studio</div>
          <div class="lab-sub">桌面端串口与蓝牙双通道调试 · DIY 遥控器 · 绿色便携下载</div>
        </div>
      </div>
      <ArrowUpRight :size="16" :stroke-width="1.5" class="lab-arrow" />
    </a>

    <a :href="withBase('/lab/stm32-manual')" class="lab-row">
      <div class="lab-row-left">
        <span class="mono-eyebrow">03</span>
        <BookOpen :size="18" :stroke-width="1.5" class="lab-icon" />
        <div>
          <div class="lab-name">STM32 手册问答</div>
          <div class="lab-sub">结合中文参考手册原文的 AI 问答与页码溯源</div>
        </div>
      </div>
      <ArrowUpRight :size="16" :stroke-width="1.5" class="lab-arrow" />
    </a>
  </div>
</template>

<style scoped>
.lab-directory {
  margin-top: 1.75rem;
  border-top: 1px solid var(--mono-hairline);
}

.lab-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  padding: 1.35rem 0.25rem;
  border-bottom: 1px solid var(--mono-hairline);
  text-decoration: none;
  color: inherit;
  transition: background-color 0.15s ease;
}

.lab-row-left {
  display: flex;
  align-items: center;
  gap: 1.1rem;
}

.lab-icon {
  color: var(--vp-c-text-3);
  flex-shrink: 0;
  transition: color 0.15s ease;
}

.lab-row:hover .lab-icon,
.lab-row:hover .lab-name,
.lab-row:hover .lab-arrow {
  color: var(--vp-c-brand-1);
}

.lab-name {
  font-size: 1.02rem;
  font-weight: 500;
  color: var(--vp-c-text-1);
  transition: color 0.15s ease;
}

.lab-sub {
  margin-top: 0.2rem;
  font-size: 0.84rem;
  color: var(--vp-c-text-2);
}

.lab-arrow {
  color: var(--vp-c-text-3);
  flex-shrink: 0;
  transition: transform 0.15s ease, color 0.15s ease;
}

.lab-row:hover .lab-arrow {
  transform: translate(2px, -2px);
}
</style>
