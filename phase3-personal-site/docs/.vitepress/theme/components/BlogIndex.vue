<script setup lang="ts">
import { computed, ref } from 'vue'
import { withBase } from 'vitepress'
import { ArrowUpRight, Calendar, LayoutList, Search, X } from 'lucide-vue-next'
import { data as posts } from '../../../blog/posts.data'

const selectedCategory = ref<string>('全部')
const selectedTag = ref<string>('')
const searchQuery = ref<string>('')
const viewMode = ref<'cards' | 'archive'>('cards')

const categories = computed(() => {
  const map = new Map<string, number>()
  for (const post of posts) {
    map.set(post.category, (map.get(post.category) || 0) + 1)
  }
  return [['全部', posts.length] as const, ...Array.from(map.entries())]
})

const allTags = computed(() => {
  const map = new Map<string, number>()
  for (const post of posts) {
    for (const tag of post.tags) {
      map.set(tag, (map.get(tag) || 0) + 1)
    }
  }
  return Array.from(map.entries()).sort((a, b) => b[1] - a[1])
})

const filteredPosts = computed(() => {
  const q = searchQuery.value.trim().toLowerCase()
  return posts.filter((post) => {
    if (selectedCategory.value !== '全部' && post.category !== selectedCategory.value) {
      return false
    }
    if (selectedTag.value && !post.tags.includes(selectedTag.value)) {
      return false
    }
    if (q) {
      const hay = `${post.title} ${post.summary} ${post.tags.join(' ')} ${post.category}`.toLowerCase()
      if (!hay.includes(q)) return false
    }
    return true
  })
})

const groupedByYear = computed(() => {
  const groups = new Map<string, typeof filteredPosts.value>()
  for (const post of filteredPosts.value) {
    const year = post.date.year
    if (!groups.has(year)) groups.set(year, [])
    groups.get(year)!.push(post)
  }
  return Array.from(groups.entries())
})

function toggleTag(tag: string) {
  selectedTag.value = selectedTag.value === tag ? '' : tag
}

function resetFilters() {
  selectedCategory.value = '全部'
  selectedTag.value = ''
  searchQuery.value = ''
}
</script>

<template>
  <div class="blog-index">
    <div class="blog-controls">
      <div class="blog-search-row">
        <div class="search-wrap">
          <Search :size="15" :stroke-width="1.5" class="search-icon" />
          <input
            v-model="searchQuery"
            type="text"
            class="tool-input search-input"
            placeholder="搜索文章标题或标签…"
          />
        </div>
        <div class="view-switch">
          <button
            class="tool-btn"
            :class="{ primary: viewMode === 'cards' }"
            @click="viewMode = 'cards'"
          >
            <LayoutList :size="14" :stroke-width="1.6" />
            <span>列表</span>
          </button>
          <button
            class="tool-btn"
            :class="{ primary: viewMode === 'archive' }"
            @click="viewMode = 'archive'"
          >
            <Calendar :size="14" :stroke-width="1.6" />
            <span>归档</span>
          </button>
        </div>
      </div>

      <div class="filter-row">
        <button
          v-for="[cat, count] in categories"
          :key="cat"
          class="tag-pill"
          :class="{ active: selectedCategory === cat }"
          @click="selectedCategory = cat"
        >
          <span>{{ cat }}</span>
          <span class="pill-count tabular">{{ count }}</span>
        </button>

        <span v-if="allTags.length" class="filter-sep" aria-hidden="true"></span>

        <button
          v-for="[tag] in allTags"
          :key="tag"
          class="tag-pill subtle"
          :class="{ active: selectedTag === tag }"
          @click="toggleTag(tag)"
        >
          #{{ tag }}
        </button>

        <button
          v-if="selectedCategory !== '全部' || selectedTag || searchQuery"
          class="clear-btn"
          @click="resetFilters"
        >
          <X :size="13" :stroke-width="1.6" />
          <span>重置</span>
        </button>
      </div>
    </div>

    <div v-if="filteredPosts.length === 0" class="empty-state">
      没有找到匹配的文章。
    </div>

    <div v-else-if="viewMode === 'cards'" class="post-ledger">
      <article v-for="post in filteredPosts" :key="post.url" class="post-row">
        <div class="post-aside">
          <span class="post-date tabular">{{ post.date.string }}</span>
          <span class="post-cat">{{ post.category }}</span>
        </div>
        <div class="post-main">
          <h2 class="post-title">
            <a :href="withBase(post.url)">
              <span>{{ post.title }}</span>
              <ArrowUpRight :size="15" :stroke-width="1.5" class="title-arrow" />
            </a>
          </h2>
          <p v-if="post.summary" class="post-summary">{{ post.summary }}</p>
          <div v-if="post.tags.length" class="post-tags">
            <button
              v-for="tag in post.tags"
              :key="tag"
              class="meta-tag"
              @click="toggleTag(tag)"
            >
              #{{ tag }}
            </button>
          </div>
        </div>
      </article>
    </div>

    <div v-else class="archive-list">
      <section v-for="[year, yearPosts] in groupedByYear" :key="year" class="archive-year">
        <div class="archive-year-head">
          <span class="mono-eyebrow tabular">{{ year }}</span>
          <span class="archive-count tabular">{{ yearPosts.length }} 篇</span>
        </div>
        <ul class="archive-ul">
          <li v-for="post in yearPosts" :key="post.url" class="archive-item">
            <a :href="withBase(post.url)" class="archive-row-link">
              <span class="archive-date tabular">{{ post.date.string }}</span>
              <span class="archive-link">{{ post.title }}</span>
              <span class="post-cat">{{ post.category }}</span>
              <ArrowUpRight :size="14" :stroke-width="1.5" class="title-arrow" />
            </a>
          </li>
        </ul>
      </section>
    </div>
  </div>
</template>

<style scoped>
.blog-controls {
  display: flex;
  flex-direction: column;
  gap: 0.9rem;
  padding: 1.25rem 0;
  border-top: 1px solid var(--mono-hairline);
  border-bottom: 1px solid var(--mono-hairline);
  margin: 1.5rem 0 0;
}

.blog-search-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  align-items: center;
}

.search-wrap {
  position: relative;
  flex: 1 1 240px;
}

.search-icon {
  position: absolute;
  left: 0.75rem;
  top: 50%;
  transform: translateY(-50%);
  color: var(--vp-c-text-3);
  pointer-events: none;
}

.search-input {
  padding-left: 2.2rem;
}

.view-switch {
  display: flex;
  gap: 0.45rem;
}

.filter-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.4rem;
}

.pill-count {
  font-family: var(--vp-font-family-mono);
  font-size: 0.7rem;
  opacity: 0.65;
}

.filter-sep {
  width: 1px;
  height: 14px;
  background: var(--mono-hairline);
  margin: 0 0.25rem;
}

.clear-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.2rem;
  background: none;
  border: none;
  font-size: 0.78rem;
  color: var(--vp-c-text-3);
  cursor: pointer;
  padding: 0.2rem 0.4rem;
}

.clear-btn:hover {
  color: var(--vp-c-brand-1);
}

.post-row {
  display: grid;
  grid-template-columns: 120px 1fr;
  gap: 1.25rem;
  padding: 1.5rem 0;
  border-bottom: 1px solid var(--mono-hairline);
}

.post-aside {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  padding-top: 0.15rem;
}

.post-date {
  font-family: var(--vp-font-family-mono);
  font-size: 0.78rem;
  color: var(--vp-c-text-3);
}

.post-cat {
  font-size: 0.76rem;
  color: var(--vp-c-brand-1);
  font-weight: 500;
}

.post-title {
  margin: 0;
  border: none;
  padding: 0;
  font-size: 1.12rem;
  font-weight: 500;
  line-height: 1.35;
}

.post-title a {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  text-decoration: none;
  color: var(--vp-c-text-1);
}

.post-title a:hover {
  color: var(--vp-c-brand-1);
}

.title-arrow {
  color: var(--vp-c-text-3);
  transition: transform 0.15s ease, color 0.15s ease;
}

.post-title a:hover .title-arrow,
.archive-row-link:hover .title-arrow {
  color: var(--vp-c-brand-1);
  transform: translate(2px, -2px);
}

.post-summary {
  margin: 0.45rem 0 0.7rem;
  color: var(--vp-c-text-2);
  font-size: 0.9rem;
  line-height: 1.65;
  max-width: 62ch;
}

.post-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 0.65rem;
}

.meta-tag {
  background: none;
  border: none;
  padding: 0;
  font-size: 0.78rem;
  color: var(--vp-c-text-3);
  cursor: pointer;
}

.meta-tag:hover {
  color: var(--vp-c-brand-1);
}

.archive-year {
  margin-top: 1.75rem;
}

.archive-year-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  padding-bottom: 0.6rem;
  border-bottom: 1px solid var(--mono-hairline);
}

.archive-count {
  font-size: 0.78rem;
  color: var(--vp-c-text-3);
}

.archive-ul {
  list-style: none;
  margin: 0;
  padding: 0;
}

.archive-item {
  border-bottom: 1px solid var(--mono-hairline);
}

.archive-row-link {
  display: grid;
  grid-template-columns: 105px 1fr auto 16px;
  align-items: center;
  gap: 1rem;
  padding: 0.85rem 0.15rem;
  text-decoration: none;
  color: inherit;
}

.archive-row-link:hover .archive-link {
  color: var(--vp-c-brand-1);
}

.archive-date {
  font-family: var(--vp-font-family-mono);
  font-size: 0.78rem;
  color: var(--vp-c-text-3);
}

.archive-link {
  font-size: 0.95rem;
  font-weight: 500;
  color: var(--vp-c-text-1);
}

.empty-state {
  padding: 3rem 0;
  text-align: center;
  color: var(--vp-c-text-3);
  font-size: 0.9rem;
}

@media (max-width: 640px) {
  .post-row {
    grid-template-columns: 1fr;
    gap: 0.45rem;
  }

  .post-aside {
    flex-direction: row;
    align-items: center;
    gap: 0.75rem;
  }

  .archive-row-link {
    grid-template-columns: 92px 1fr 16px;
  }

  .archive-row-link .post-cat {
    display: none;
  }
}
</style>
