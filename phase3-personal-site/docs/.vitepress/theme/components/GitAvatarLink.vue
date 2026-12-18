<script setup lang="ts">
import { withBase } from 'vitepress'
import { GITHUB_URL, GITHUB_USER } from '../../siteMeta'
</script>

<template>
  <a
    :href="GITHUB_URL"
    target="_blank"
    rel="noopener noreferrer"
    class="git-avatar-link"
    :title="`${GITHUB_USER} · GitHub`"
    aria-label="GitHub 主页"
  >
    <img :src="withBase('/avatar.png')" alt="GitHub" class="git-avatar-img" />
  </a>
</template>

<style scoped>
.git-avatar-link {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  margin-left: 0.65rem;
  border-radius: 50%;
  border: 1px solid var(--mono-hairline);
  padding: 1px;
  transition: border-color 0.15s ease, transform 0.15s ease;
}

.git-avatar-link:hover {
  border-color: var(--vp-c-brand-1);
  transform: scale(1.04);
}

.git-avatar-img {
  width: 26px;
  height: 26px;
  border-radius: 50%;
  display: block;
}
</style>
