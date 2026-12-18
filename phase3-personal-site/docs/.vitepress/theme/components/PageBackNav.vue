<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, withBase } from 'vitepress'
import { ArrowLeft, Home } from 'lucide-vue-next'

const route = useRoute()

interface BackTarget {
  label: string
  link: string
  crumbs: Array<{ label: string; link?: string }>
}

const navInfo = computed<BackTarget | null>(() => {
  const path = route.path.replace(/\.html$/, '')
  if (path === '/' || path === '/index') return null

  if (path === '/blog' || path === '/blog/') {
    return {
      label: '返回首页',
      link: '/',
      crumbs: [{ label: '首页', link: '/' }, { label: '文章' }]
    }
  }
  if (path.startsWith('/blog/')) {
    return {
      label: '返回文章列表',
      link: '/blog/',
      crumbs: [
        { label: '首页', link: '/' },
        { label: '文章', link: '/blog/' },
        { label: '正文' }
      ]
    }
  }
  if (path === '/topics' || path === '/topics/') {
    return {
      label: '返回首页',
      link: '/',
      crumbs: [{ label: '首页', link: '/' }, { label: '知识库' }]
    }
  }
  if (path.startsWith('/topics/')) {
    const segs = path.split('/').filter(Boolean)
    const group = segs[1] || ''
    const groupLabelMap: Record<string, string> = {
      projects: '项目实战',
      stm32: 'STM32 开发',
      ai: 'AI 实践',
      linux: 'Linux 运维'
    }
    const groupLabel = groupLabelMap[group] || group.toUpperCase()
    if (segs.length === 2) {
      return {
        label: '返回知识库目录',
        link: '/topics/',
        crumbs: [
          { label: '首页', link: '/' },
          { label: '知识库', link: '/topics/' },
          { label: groupLabel }
        ]
      }
    }
    return {
      label: `返回 ${groupLabel}`,
      link: `/topics/${group}/`,
      crumbs: [
        { label: '首页', link: '/' },
        { label: '知识库', link: '/topics/' },
        { label: groupLabel, link: `/topics/${group}/` },
        { label: '笔记' }
      ]
    }
  }
  if (path === '/lab' || path === '/lab/') {
    return {
      label: '返回首页',
      link: '/',
      crumbs: [{ label: '首页', link: '/' }, { label: '工具箱' }]
    }
  }
  if (path.startsWith('/lab/')) {
    return {
      label: '返回工具箱',
      link: '/lab/',
      crumbs: [
        { label: '首页', link: '/' },
        { label: '工具箱', link: '/lab/' },
        { label: '当前工具' }
      ]
    }
  }
  return {
    label: '返回首页',
    link: '/',
    crumbs: [{ label: '首页', link: '/' }, { label: '当前页' }]
  }
})
</script>

<template>
  <nav v-if="navInfo" class="page-back-bar" aria-label="页面返回导航">
    <a :href="withBase(navInfo.link)" class="back-btn">
      <ArrowLeft :size="14" :stroke-width="1.6" />
      <span>{{ navInfo.label }}</span>
    </a>

    <div class="crumb-trail">
      <template v-for="(c, idx) in navInfo.crumbs" :key="idx">
        <span v-if="idx > 0" class="crumb-sep">/</span>
        <a v-if="c.link" :href="withBase(c.link)" class="crumb-link">{{ c.label }}</a>
        <span v-else class="crumb-current">{{ c.label }}</span>
      </template>
    </div>

    <a v-if="navInfo.link !== '/'" :href="withBase('/')" class="home-quick" title="回到首页">
      <Home :size="14" :stroke-width="1.6" />
      <span>首页</span>
    </a>
  </nav>
</template>

<style scoped>
.page-back-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding-bottom: 0.9rem;
  margin-bottom: 1.5rem;
  border-bottom: 1px solid var(--mono-hairline);
  font-size: 0.82rem;
}

.back-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.38rem;
  padding: 0.3rem 0.65rem;
  border-radius: 4px;
  border: 1px solid var(--mono-hairline);
  color: var(--vp-c-text-1);
  text-decoration: none;
  font-weight: 500;
  transition: border-color 0.15s ease, color 0.15s ease;
}

.back-btn:hover {
  border-color: var(--vp-c-brand-1);
  color: var(--vp-c-brand-1);
}

.crumb-trail {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  color: var(--vp-c-text-3);
  margin-right: auto;
}

.crumb-link {
  color: var(--vp-c-text-2);
  text-decoration: none;
}

.crumb-link:hover {
  color: var(--vp-c-brand-1);
}

.crumb-current {
  color: var(--vp-c-text-3);
}

.crumb-sep {
  opacity: 0.5;
}

.home-quick {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  color: var(--vp-c-text-2);
  text-decoration: none;
}

.home-quick:hover {
  color: var(--vp-c-brand-1);
}

@media (max-width: 640px) {
  .crumb-trail {
    display: none;
  }
}
</style>
