# 个人综合数字空间 (Phase 3 - VitePress)

基于 **VitePress + Vue 3** 构建的可扩展个人综合静态网站，支持：
- **核心博客系统 (`/blog/`)**：Markdown 自动扫描、时间倒序归档、分类筛选、多标签筛选与全文搜索。
- **模块化专题区 (`/topics/`)**：按目录自动生成侧边栏，预置 `stm32` 与 `notes`，新增领域只需新建文件夹。
- **插件式实验室 (`/lab/`)**：内置 `stm32-calc`（定时器/PWM/分压电阻计算器）和 `web-serial`（浏览器串口与实时波形调试器）。
- **GitHub Actions 自动部署**：推送 `main` 分支自动构建并发布到 GitHub Pages。

## 1. 本地开发与构建

```bash
cd phase3-personal-site
npm install
npm run dev      # 本地预览（默认 http://localhost:5173）
npm run build    # 生产构建（输出至 docs/.vitepress/dist）
npm run preview  # 本地预览构建产物
```

## 2. 个性化配置（首次使用必改）

打开 `docs/.vitepress/config.mts`，修改顶部的占位常量：
- `SITE_TITLE`：站点标题
- `SITE_DESCRIPTION`：站点简介
- `GITHUB_USER` / `GITHUB_REPO`：你的 GitHub 用户名与仓库名
- `base`：
  - 若部署到 `https://<user>.github.io/<repo>/`，请改为 `'/<repo>/'`
  - 若部署到根域名或 `<user>.github.io`，保持 `'/'`

同时建议更新 `docs/index.md` 与 `docs/about.md` 中的个人简介。

## 3. 日常写作与扩展指南

### 新增博客文章
在 `docs/blog/` 下新建 `.md` 文件（如 `2026-12-20-my-post.md`），添加 Frontmatter：

```yaml
---
title: 文章标题
date: 2026-12-20
category: 技术
tags:
  - STM32
  - 随笔
summary: 一句话摘要，将显示在列表卡片中。
---
```

保存后首页最新文章、博客列表、时间归档与标签计数均会自动更新。

### 新增专题领域
在 `docs/topics/` 下新建子目录（如 `docs/topics/ai/`），放入 `index.md` 和笔记 `.md` 文件，`docs/.vitepress/sidebar.ts` 会自动生成侧边栏分组。

### 新增 `/lab/` 工具
1. 在 `docs/.vitepress/theme/components/` 新建 `.vue` 组件；
2. 在 `docs/.vitepress/theme/index.ts` 注册全局组件；
3. 在 `docs/lab/` 新建 `.md` 页面引入组件标签即可。

## 4. GitHub Pages 部署

1. 将仓库推送到 GitHub `main` 分支；
2. 进入仓库 **Settings -> Pages**，将 **Source** 设置为 **GitHub Actions**；
3. `.github/workflows/deploy.yml` 会自动触发构建并发布。
