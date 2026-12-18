import fs from 'node:fs'
import path from 'node:path'
import type { DefaultTheme } from 'vitepress'

const DOCS_ROOT = path.resolve(__dirname, '..')

function extractTitle(filePath: string, fallback: string): string {
  try {
    const content = fs.readFileSync(filePath, 'utf-8')
    const fmMatch = content.match(/^---\r?\n([\s\S]*?)\r?\n---/)
    if (fmMatch) {
      const titleMatch = fmMatch[1].match(/^title:\s*["']?(.+?)["']?\s*$/m)
      if (titleMatch) return titleMatch[1].trim()
    }
    const h1Match = content.match(/^#\s+(.+)$/m)
    if (h1Match) return h1Match[1].trim()
  } catch {
    // ignore read errors
  }
  return fallback
}

export function getTopicsSidebar(): DefaultTheme.SidebarItem[] {
  const topicsDir = path.join(DOCS_ROOT, 'topics')
  if (!fs.existsSync(topicsDir)) return []

  const entries = fs.readdirSync(topicsDir, { withFileTypes: true })
  const groups: DefaultTheme.SidebarItem[] = [
    {
      text: '全部专题',
      link: '/topics/'
    }
  ]

  const TOPIC_LABELS: Record<string, string> = {
    projects: '项目实战',
    stm32: 'STM32 开发',
    ai: 'AI 实践',
    linux: 'Linux 运维'
  }

  for (const entry of entries) {
    if (!entry.isDirectory()) continue
    const topicName = entry.name
    const topicPath = path.join(topicsDir, topicName)
    const files = fs
      .readdirSync(topicPath)
      .filter((f) => f.endsWith('.md'))
      .sort((a, b) => {
        if (a === 'index.md') return -1
        if (b === 'index.md') return 1
        return a.localeCompare(b)
      })

    if (files.length === 0) continue

    const items: DefaultTheme.SidebarItem[] = files.map((file) => {
      const fullPath = path.join(topicPath, file)
      const slug = file.replace(/\.md$/, '')
      const link = slug === 'index' ? `/topics/${topicName}/` : `/topics/${topicName}/${slug}`
      const fallback = slug === 'index' ? '概览' : slug
      return {
        text: extractTitle(fullPath, fallback),
        link
      }
    })

    groups.push({
      text: TOPIC_LABELS[topicName] || topicName.toUpperCase(),
      collapsed: false,
      items
    })
  }

  return groups
}

export function getLabSidebar(): DefaultTheme.SidebarItem[] {
  const labDir = path.join(DOCS_ROOT, 'lab')
  if (!fs.existsSync(labDir)) return []

  const files = fs
    .readdirSync(labDir)
    .filter((f) => f.endsWith('.md'))
    .sort((a, b) => {
      if (a === 'index.md') return -1
      if (b === 'index.md') return 1
      return a.localeCompare(b)
    })

  return [
    {
      text: '工具箱',
      items: files.map((file) => {
        const fullPath = path.join(labDir, file)
        const slug = file.replace(/\.md$/, '')
        const link = slug === 'index' ? '/lab/' : `/lab/${slug}`
        const fallback = slug === 'index' ? '全部工具' : slug
        return {
          text: extractTitle(fullPath, fallback),
          link
        }
      })
    }
  ]
}
