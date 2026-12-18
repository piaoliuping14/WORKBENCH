<script setup lang="ts">
import { computed } from 'vue'
import { withBase } from 'vitepress'
import { ArrowUpRight, Feather, Layers, SlidersHorizontal } from 'lucide-vue-next'
import { data as posts } from '../../../blog/posts.data'

const latest = computed(() => posts.slice(0, 4))
</script>

<template>
  <div class="mono-home">
    <header class="hero-block">
      <h1 class="hero-title">WORKBENCH</h1>
      <p class="hero-lead">记录嵌入式开发、AI 折腾与日常思考，附带顺手的在线调试工具。</p>
      <div class="hero-actions">
        <a :href="withBase('/blog/')" class="hero-cta primary">
          <span>阅读文章</span>
          <ArrowUpRight :size="15" :stroke-width="1.6" />
        </a>
        <a :href="withBase('/lab/')" class="hero-cta">
          <span>打开工具箱</span>
          <ArrowUpRight :size="15" :stroke-width="1.6" />
        </a>
      </div>
    </header>

    <section class="index-grid" aria-label="快捷入口">
      <a :href="withBase('/blog/')" class="index-col">
        <div class="col-head">
          <span class="mono-eyebrow">01</span>
          <Feather :size="18" :stroke-width="1.5" class="col-icon" />
        </div>
        <h2 class="col-title">文章</h2>
        <p class="col-desc">日常随笔、踩坑记录与阶段复盘。</p>
      </a>

      <a :href="withBase('/topics/')" class="index-col">
        <div class="col-head">
          <span class="mono-eyebrow">02</span>
          <Layers :size="18" :stroke-width="1.5" class="col-icon" />
        </div>
        <h2 class="col-title">知识库</h2>
        <p class="col-desc">按专题整理的 STM32 与工程笔记。</p>
      </a>

      <a :href="withBase('/lab/')" class="index-col">
        <div class="col-head">
          <span class="mono-eyebrow">03</span>
          <SlidersHorizontal :size="18" :stroke-width="1.5" class="col-icon" />
        </div>
        <h2 class="col-title">工具箱</h2>
        <p class="col-desc">STM32 参数计算与 AirLink 桌面串口/蓝牙调试。</p>
      </a>
    </section>

    <section class="recent-section">
      <div class="section-bar">
        <span class="mono-eyebrow">最新文章</span>
        <a :href="withBase('/blog/')" class="all-link">
          <span>查看全部</span>
          <ArrowUpRight :size="14" :stroke-width="1.5" />
        </a>
      </div>

      <ul class="entry-ledger">
        <li v-for="post in latest" :key="post.url" class="ledger-row">
          <a :href="withBase(post.url)" class="ledger-link">
            <span class="ledger-date tabular">{{ post.date.string }}</span>
            <span class="ledger-title">{{ post.title }}</span>
            <span class="ledger-cat">{{ post.category }}</span>
            <ArrowUpRight :size="15" :stroke-width="1.5" class="ledger-arrow" />
          </a>
        </li>
      </ul>
    </section>
  </div>
</template>

<style scoped>
.mono-home {
  max-width: 960px;
  margin: 0 auto;
  padding: 4.5rem 1.5rem 5rem;
}

.hero-block {
  padding-bottom: 3.5rem;
  border-bottom: 1px solid var(--mono-hairline);
}

.hero-title {
  margin: 0.9rem 0 0;
  font-size: clamp(2.4rem, 5vw, 3.6rem);
  font-weight: 500;
  letter-spacing: -0.03em;
  line-height: 1.05;
  color: var(--vp-c-text-1);
}

.hero-lead {
  margin: 1.1rem 0 0;
  font-size: 1.06rem;
  color: var(--vp-c-text-2);
  max-width: 52ch;
  line-height: 1.65;
}

.hero-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  margin-top: 2rem;
}

.hero-cta {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  padding: 0.55rem 1.1rem;
  border-radius: 4px;
  font-size: 0.86rem;
  font-weight: 500;
  text-decoration: none;
  border: 1px solid var(--mono-hairline);
  color: var(--vp-c-text-1);
  transition: all 0.16s ease;
}

.hero-cta:hover {
  border-color: var(--mono-ink);
}

.hero-cta.primary {
  background: var(--mono-ink);
  border-color: var(--mono-ink);
  color: var(--mono-ink-inv);
}

.hero-cta.primary:hover {
  opacity: 0.86;
}

.index-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  border-bottom: 1px solid var(--mono-hairline);
}

.index-col {
  display: flex;
  flex-direction: column;
  padding: 2rem 1.5rem 2rem 0;
  text-decoration: none;
  color: inherit;
  transition: color 0.16s ease;
}

.index-col + .index-col {
  padding-left: 1.5rem;
  border-left: 1px solid var(--mono-hairline);
}

.col-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 1.25rem;
}

.col-icon {
  color: var(--vp-c-text-3);
  transition: color 0.16s ease;
}

.index-col:hover .col-icon {
  color: var(--vp-c-brand-1);
}

.col-title {
  margin: 0;
  font-size: 1.08rem;
  font-weight: 500;
  color: var(--vp-c-text-1);
  letter-spacing: -0.01em;
}

.col-desc {
  margin: 0.45rem 0 0;
  font-size: 0.88rem;
  color: var(--vp-c-text-2);
  line-height: 1.6;
}

.recent-section {
  padding-top: 3rem;
}

.section-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 1rem;
}

.all-link {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  font-size: 0.82rem;
  color: var(--vp-c-text-2);
  text-decoration: none;
}

.all-link:hover {
  color: var(--vp-c-brand-1);
}

.entry-ledger {
  list-style: none;
  margin: 0;
  padding: 0;
  border-top: 1px solid var(--mono-hairline);
}

.ledger-row {
  border-bottom: 1px solid var(--mono-hairline);
}

.ledger-link {
  display: grid;
  grid-template-columns: 105px 1fr auto 18px;
  align-items: center;
  gap: 1rem;
  padding: 1rem 0.25rem;
  text-decoration: none;
  color: inherit;
  transition: background-color 0.14s ease;
}

.ledger-link:hover .ledger-title {
  color: var(--vp-c-brand-1);
}

.ledger-date {
  font-family: var(--vp-font-family-mono);
  font-size: 0.8rem;
  color: var(--vp-c-text-3);
}

.ledger-title {
  font-size: 0.96rem;
  font-weight: 500;
  color: var(--vp-c-text-1);
  transition: color 0.14s ease;
}

.ledger-cat {
  font-size: 0.76rem;
  color: var(--vp-c-text-3);
  letter-spacing: 0.02em;
}

.ledger-arrow {
  color: var(--vp-c-text-3);
  transition: transform 0.16s ease, color 0.16s ease;
}

.ledger-link:hover .ledger-arrow {
  color: var(--vp-c-brand-1);
  transform: translate(2px, -2px);
}

@media (max-width: 720px) {
  .mono-home {
    padding: 2.5rem 1.25rem 3.5rem;
  }

  .index-grid {
    grid-template-columns: 1fr;
  }

  .index-col {
    padding: 1.5rem 0;
  }

  .index-col + .index-col {
    padding-left: 0;
    border-left: none;
    border-top: 1px solid var(--mono-hairline);
  }

  .ledger-link {
    grid-template-columns: 92px 1fr 18px;
  }

  .ledger-cat {
    display: none;
  }
}
</style>
