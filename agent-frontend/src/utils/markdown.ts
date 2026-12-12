import MarkdownIt from 'markdown-it'
import hljs from 'highlight.js'
import DOMPurify from 'dompurify'

function escapeHtml(str: string): string {
  return str
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
}

const md = new MarkdownIt({
  html: false,
  linkify: true,
  breaks: true,
})

md.renderer.rules.fence = (tokens, idx) => {
  const token = tokens[idx]
  const lang = token.info.trim().split(/\s+/)[0] || ''
  const rawCode = token.content

  let highlighted = ''
  if (lang && hljs.getLanguage(lang)) {
    try {
      highlighted = hljs.highlight(rawCode, { language: lang, ignoreIllegals: true }).value
    } catch {
      highlighted = escapeHtml(rawCode)
    }
  } else {
    highlighted = escapeHtml(rawCode)
  }

  const displayLang = escapeHtml(lang || 'text')
  return `
    <div class="code-block">
      <div class="code-block-header">
        <span>${displayLang}</span>
        <button type="button" class="copy-code-btn">复制</button>
      </div>
      <pre><code class="hljs language-${displayLang}">${highlighted}</code></pre>
    </div>
  `
}

export function renderMarkdown(source: string): string {
  if (!source) return ''
  const html = md.render(source)
  return DOMPurify.sanitize(html, {
    ADD_TAGS: ['button'],
    ADD_ATTR: ['type', 'class'],
  })
}