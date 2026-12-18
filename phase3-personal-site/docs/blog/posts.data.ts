import { createContentLoader } from 'vitepress'

export interface BlogPost {
  title: string
  url: string
  date: {
    time: number
    string: string
    year: string
  }
  category: string
  tags: string[]
  summary: string
}

declare const data: BlogPost[]
export { data }

function formatDate(raw: unknown): { time: number; string: string; year: string } {
  const date = raw ? new Date(String(raw)) : new Date(0)
  const time = Number.isNaN(date.getTime()) ? 0 : date.getTime()
  const iso = time > 0 ? date.toISOString().slice(0, 10) : '1970-01-01'
  return {
    time,
    string: iso,
    year: iso.slice(0, 4)
  }
}

export default createContentLoader('blog/*.md', {
  excerpt: true,
  transform(rawData): BlogPost[] {
    return rawData
      .filter((page) => page.url !== '/blog/' && !page.url.endsWith('/blog/index.html'))
      .map((page) => {
        const fm = page.frontmatter || {}
        const tags = Array.isArray(fm.tags)
          ? fm.tags.map((t) => String(t))
          : typeof fm.tags === 'string'
            ? [fm.tags]
            : []
        const rawSummary = fm.summary || fm.description || page.excerpt || ''
        const cleanSummary = String(rawSummary).replace(/<[^>]+>/g, '').trim()

        return {
          title: String(fm.title || '未命名文章'),
          url: page.url,
          date: formatDate(fm.date),
          category: String(fm.category || '未分类'),
          tags,
          summary: cleanSummary
        }
      })
      .sort((a, b) => b.date.time - a.date.time)
  }
})
