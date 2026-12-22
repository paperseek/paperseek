import { mkdir, writeFile } from 'node:fs/promises'
import { dirname, join } from 'node:path'

const bilingual = {
  contributing: 'developers/contributing',
  'guide/quick-start': 'get-started/local',
  'integrations/api': 'developers/api',
  'integrations/cli': 'developers/cli',
  'integrations/mcp': 'developers/mcp',
  'integrations/skill': 'developers/skill',
  'reference/bibliometrics-architecture': 'developers/architecture',
  'reference/design-system': 'developers/design-system'
}

const originalSite = {
  deployment: 'self-hosting/',
  'online-demo': 'online/',
  'site-maintenance': 'developers/contributing',
  'user-manual': 'get-started/',
  'v0.3.0': 'changelog'
}

export const redirects = [
  ...Object.entries({ ...originalSite, ...bilingual }).map(([from, to]) => ({ from, to, lang: 'en' })),
  ...Object.entries(bilingual).map(([from, to]) => ({ from: 'zh/' + from, to: 'zh/' + to, lang: 'zh-CN' }))
]

export async function writeRedirects({ outDir, site }) {
  for (const { from, to, lang } of redirects) {
    const path = join(outDir, from + '.html')
    const target = site.base + to
    const label = lang === 'en' ? 'Open documentation' : '打开文档'
    const html = `<!doctype html>
<html lang="${lang}">
<head>
<meta charset="utf-8">
<title>${label} · PaperSeek</title>
<meta name="robots" content="noindex">
<link rel="canonical" href="https://docs.paperseek.app${target}">
<script>location.replace(${JSON.stringify(target)} + location.search + location.hash)</script>
<noscript><meta http-equiv="refresh" content="0;url=${target}"></noscript>
</head>
<body><a href="${target}">${label}</a></body>
</html>
`
    await mkdir(dirname(path), { recursive: true })
    await writeFile(path, html, { flag: 'wx' })
  }
}
