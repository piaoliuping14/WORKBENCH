<script setup lang="ts">
import { withBase } from 'vitepress'
import { Download, PackageCheck, Radio, SlidersHorizontal, Smartphone } from 'lucide-vue-next'

// 如后续改为 GitHub Releases 托管，替换下方链接即可
const DOWNLOAD_URL = '/downloads/AirLink-Studio-win-x64.zip'
</script>

<template>
  <div class="airlink-page">
    <p class="airlink-lead">
      绿色免安装的桌面串口与蓝牙双通道调试工具，解压双击即可运行。
    </p>

    <div class="download-bar">
      <a :href="withBase(DOWNLOAD_URL)" download="AirLink-Studio-win-x64.zip" class="tool-btn primary dl-btn">
        <Download :size="15" :stroke-width="1.6" />
        <span>下载 Windows 便携版</span>
      </a>
      <span class="dl-meta tabular">Win 10 / 11 (64-bit) · 34.2 MB · 免环境依赖</span>
    </div>

    <div class="highlight-grid">
      <div class="hl-item">
        <PackageCheck :size="17" :stroke-width="1.5" class="hl-icon" />
        <div>
          <div class="hl-title">开箱即用</div>
          <div class="hl-desc">内置独立运行时与串口驱动，无需装 Node 或配置环境。</div>
        </div>
      </div>

      <div class="hl-item">
        <Radio :size="17" :stroke-width="1.5" class="hl-icon" />
        <div>
          <div class="hl-title">串口 + 蓝牙双通道</div>
          <div class="hl-desc">自动识别 USB 串口与已配对蓝牙设备，两路独立并行收发。</div>
        </div>
      </div>

      <div class="hl-item">
        <SlidersHorizontal :size="17" :stroke-width="1.5" class="hl-icon" />
        <div>
          <div class="hl-title">可拖拽 DIY 遥控器</div>
          <div class="hl-desc">自由拼装点动、长按、自锁开关、PWM 滑块与键盘快捷键。</div>
        </div>
      </div>

      <div class="hl-item">
        <Smartphone :size="17" :stroke-width="1.5" class="hl-icon" />
        <div>
          <div class="hl-title">手机扫码遥控</div>
          <div class="hl-desc">局域网扫码即连，手机浏览器直接同步操控自定义面板。</div>
        </div>
      </div>
    </div>

    <div class="shot-section">
      <div class="shot-stack">
        <figure class="shot-frame">
          <img :src="withBase('/images/airlink-1.png')" alt="AirLink Studio 界面预览 1" loading="lazy" />
        </figure>
        <figure class="shot-frame">
          <img :src="withBase('/images/airlink-2.png')" alt="AirLink Studio 界面预览 2" loading="lazy" />
        </figure>
      </div>
    </div>
  </div>
</template>

<style scoped>
.airlink-lead {
  margin: 0.5rem 0 0;
  font-size: 0.98rem;
  color: var(--vp-c-text-2);
  line-height: 1.6;
}

.download-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 1rem;
  margin-top: 1.35rem;
  padding-bottom: 1.5rem;
  border-bottom: 1px solid var(--mono-hairline);
}

.dl-btn {
  text-decoration: none;
  padding: 0.58rem 1.15rem;
}

.dl-meta {
  font-family: var(--vp-font-family-mono);
  font-size: 0.78rem;
  color: var(--vp-c-text-3);
}

.highlight-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 1.35rem 2rem;
  padding: 1.6rem 0;
  border-bottom: 1px solid var(--mono-hairline);
}

.hl-item {
  display: flex;
  align-items: flex-start;
  gap: 0.85rem;
}

.hl-icon {
  color: var(--vp-c-brand-1);
  flex-shrink: 0;
  margin-top: 0.15rem;
}

.hl-title {
  font-size: 0.95rem;
  font-weight: 500;
  color: var(--vp-c-text-1);
}

.hl-desc {
  margin-top: 0.25rem;
  font-size: 0.85rem;
  color: var(--vp-c-text-2);
  line-height: 1.55;
}

.shot-section {
  padding-top: 1.75rem;
}

.shot-stack {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
}

.shot-frame {
  margin: 0;
  border: 1px solid var(--mono-hairline);
  border-radius: 6px;
  overflow: hidden;
  background: var(--mono-surface);
}

.shot-frame img {
  display: block;
  width: 100%;
  height: auto;
}

@media (max-width: 640px) {
  .highlight-grid {
    grid-template-columns: 1fr;
  }
}
</style>
