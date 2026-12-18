import { defineConfig } from 'vitepress'
import { getLabSidebar, getTopicsSidebar } from './sidebar'
import { SITE_DESCRIPTION, SITE_TITLE } from './siteMeta'

export default defineConfig({
  lang: 'zh-CN',
  title: SITE_TITLE,
  description: SITE_DESCRIPTION,
  base: '/WORKBENCH/',
  lastUpdated: true,
  cleanUrls: true,

  head: [
    ['meta', { name: 'theme-color', content: '#0f766e' }],
    ['link', { rel: 'preconnect', href: 'https://fonts.googleapis.com' }],
    ['link', { rel: 'preconnect', href: 'https://fonts.gstatic.com', crossorigin: '' }],
    [
      'link',
      {
        rel: 'stylesheet',
        href: 'https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap'
      }
    ]
  ],

  themeConfig: {
    siteTitle: SITE_TITLE,
    nav: [
      { text: '首页', link: '/' },
      { text: '文章', link: '/blog/', activeMatch: '/blog/' },
      { text: '知识库', link: '/topics/', activeMatch: '/topics/' },
      { text: '工具箱', link: '/lab/', activeMatch: '/lab/' },
      { text: '关于', link: '/about' }
    ],

    sidebar: {
      '/topics/': getTopicsSidebar(),
      '/lab/': getLabSidebar()
    },

    search: {
      provider: 'local',
      options: {
        translations: {
          button: {
            buttonText: '搜索',
            buttonAriaLabel: '搜索全站'
          },
          modal: {
            noResultsText: '没有找到相关内容',
            resetButtonTitle: '清空',
            footer: {
              selectText: '打开',
              navigateText: '切换'
            }
          }
        }
      }
    },

    outline: {
      level: [2, 3],
      label: '本页目录'
    },

    docFooter: {
      prev: '上一篇',
      next: '下一篇'
    },

    lastUpdated: {
      text: '更新于'
    },

    footer: {
      copyright: `© 2026 ${SITE_TITLE}`
    }
  }
})
