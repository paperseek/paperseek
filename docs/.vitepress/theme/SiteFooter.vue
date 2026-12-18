<script setup lang="ts">
import { computed } from 'vue'
import { useData, withBase } from 'vitepress'
import { VPImage } from 'vitepress/theme'

const { lang, theme } = useData()
const zh = computed(() => lang.value.startsWith('zh'))
const t = (en: string, cn: string) => zh.value ? cn : en
const link = (path: string) => withBase((zh.value ? '/zh/' : '/') + path)
const repo = 'https://github.com/paperseek/paperseek'
</script>

<template>
  <footer class="ps-footer">
    <div class="ps-container">
      <div class="columns">
        <div class="brand">
          <a :href="link('')"><VPImage :image="theme.logo" width="158" height="20" /></a>
          <p>{{ t('An open-source workspace for finding papers, exploring citations, and writing literature reviews.', '在同一个开源工作台里检索文献、探索引用关系、撰写综述。') }}</p>
          <div class="social">
            <a :href="repo" aria-label="GitHub" target="_blank" rel="noopener noreferrer">
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <path d="M9 19c-4.3 1.4-4.3-2.5-6-3m12 6v-3.9a3.4 3.4 0 0 0-.9-2.7c3-.3 6.2-1.5 6.2-6.9A5.4 5.4 0 0 0 18.8 5a5 5 0 0 0-.1-3.5S17.5 1.2 15 2.8a13.4 13.4 0 0 0-7 0C5.5 1.2 4.3 1.5 4.3 1.5A5 5 0 0 0 4.2 5a5.4 5.4 0 0 0-1.5 3.7c0 5.3 3.2 6.5 6.2 6.9A3.4 3.4 0 0 0 8 18.1V22"/>
              </svg>
            </a>
            <a href="https://x.com/paperseekapp" aria-label="X (@paperseekapp)" target="_blank" rel="noopener noreferrer">
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3.5 3.5h5l12 17h-5zM3.5 20.5l7-7m3-3 7-7" /></svg>
            </a>
            <a href="mailto:support@paperseek.app" :aria-label="t('Email PaperSeek', '联系 PaperSeek')">
              <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="4.5" width="20" height="15" rx="2.5" /><path d="m3 6 9 7 9-7" /></svg>
            </a>
          </div>
        </div>
        <div>
          <h2>{{ t('Get started', '开始使用') }}</h2>
          <a :href="link('get-started/')">{{ t('Introduction', '项目简介') }}</a>
          <a :href="link('get-started/online')">{{ t('Online guide', '在线使用') }}</a>
          <a :href="link('get-started/local')">{{ t('Local setup', '本地安装') }}</a>
        </div>
        <div>
          <h2>{{ t('Guides', '使用指南') }}</h2>
          <a :href="link('guide/search')">{{ t('Search', '文献检索') }}</a>
          <a :href="link('guide/citation-map')">{{ t('Citation maps', '引用图谱') }}</a>
          <a :href="link('guide/bibliometrics')">{{ t('Bibliometrics', '文献计量') }}</a>
        </div>
        <div>
          <h2>{{ t('Developers', '开发者') }}</h2>
          <a :href="link('developers/api')">HTTP API</a>
          <a :href="link('developers/mcp')">{{ t('MCP server', 'MCP 服务') }}</a>
          <a :href="link('developers/contributing')">{{ t('Contributing', '贡献指南') }}</a>
        </div>
      </div>
      <div class="credits">
        <div class="legal">
          <span>© 2026 PaperSeek contributors</span>
          <a :href="`${repo}/blob/main/LICENSE`">Apache-2.0</a>
          <a :href="link('terms')">{{ t('Terms of Service', '服务条款') }}</a>
          <a :href="link('privacy')">{{ t('Privacy Policy', '隐私政策') }}</a>
        </div>
        <a class="ps-cloud-partner" href="https://discover.vultr.com/open-source" target="_blank" rel="sponsored noopener noreferrer">
          {{ t('Cloud Infrastructure Partner', '云基础设施合作伙伴') }}
          <VPImage :image="{ light: '/vultr.svg', dark: '/vultr-dark.svg', alt: 'Vultr' }" width="80" height="19" />
        </a>
      </div>
    </div>
    <VPImage class="seascape" :image="{ light: '/images/footer-sail.jpg', dark: '/images/footer-sail-dark.jpg' }" alt="" width="2560" height="720" loading="lazy" />
  </footer>
</template>

<style scoped>
.ps-footer {
  container-type: inline-size;
  z-index: var(--vp-z-index-footer);
  background: var(--vp-c-bg);
  border-top: 1px solid var(--vp-c-divider);
  font: 14px/1.6 var(--ps-font-display);
  scroll-snap-align: end;
}
@media (min-width: 960px) {
  .VPContent.has-sidebar + .ps-footer {
    --gutter: max(0px, (100vw - var(--vp-layout-max-width)) / 2);
    margin-inline: calc(var(--vp-sidebar-width) + var(--gutter)) var(--gutter);
  }
}
.columns { display: grid; grid-template-columns: 1.8fr repeat(3, 1fr); gap: 24px; padding-top: clamp(48px, 5.5cqw, 88px); }
.columns > div { display: flex; flex-direction: column; align-items: flex-start; }
.columns h2 { margin-bottom: 12px; color: var(--vp-c-text-2); font: 500 11px/22px var(--vp-font-family-mono); text-transform: uppercase; letter-spacing: .11em; }
.columns > div:not(.brand) a { line-height: 34px; font-weight: 480; }
.columns > div:not(.brand) a:hover, .credits a:hover { text-decoration: underline; text-underline-offset: 4px; }
.brand p { max-width: 268px; margin: 18px 0 12px; color: var(--vp-c-text-2); text-wrap: pretty; }
.social { display: flex; gap: 6px; margin-left: -8px; }
.social a { display: grid; place-items: center; width: 34px; height: 34px; color: var(--vp-c-text-2); }
.social a:hover { color: var(--vp-c-text-1); }
.social svg { width: 20px; height: 20px; fill: none; stroke: currentColor; stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; }
.credits { display: flex; justify-content: space-between; align-items: center; gap: 12px; margin-top: clamp(36px, 4.5cqw, 72px); font-size: 13px; color: var(--vp-c-text-2); }
.legal { display: flex; flex-wrap: wrap; gap: 8px 20px; }
.ps-cloud-partner { display: inline-flex; align-items: center; gap: 12px; min-height: 36px; }
/* A wide rendering of Painterly's Sail, using the same p5.brush washes as the hero. */
.ps-footer :deep(.seascape) { width: 100%; height: clamp(184px, 25cqw, 400px); object-fit: cover; mask-image: linear-gradient(transparent, #000 38%); }
@media (min-width: 960px) and (min-height: 640px) {
  html.ps-snap .ps-footer { display: flex; flex-direction: column; min-height: calc(100svh - var(--vp-nav-height)); }
  html.ps-snap .ps-container { display: flex; flex: 1; flex-direction: column; }
  html.ps-snap .columns { margin-block: auto; padding-top: 24px; }
  html.ps-snap .credits { margin-top: 24px; }
  html.ps-snap .ps-footer :deep(.seascape) { height: min(46svh, 32vw); }
}
@container (max-width: 880px) {
  .credits { flex-direction: column; align-items: flex-start; gap: 8px; }
}
@container (max-width: 760px) {
  .columns { grid-template-columns: repeat(3, 1fr); gap: 28px 12px; }
  .brand { grid-column: 1 / -1; }
  .brand p { max-width: 360px; }
  .legal span { width: 100%; }
}
@container (max-width: 479px) {
  .columns { font-size: 13px; }
  .columns h2 { font-size: 10px; }
  .credits { font-size: 12px; }
  .legal { column-gap: 14px; }
}
</style>
