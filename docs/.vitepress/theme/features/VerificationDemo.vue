<script setup lang="ts">
import { computed, ref } from 'vue'
import { glide, HAND, press, useStage } from './useStage'

const props = defineProps<{ zh: boolean }>()
const t = (en: string, cn: string) => props.zh ? cn : en
const frame = ref<HTMLElement>()
const stage = ref<HTMLElement>()
const W = 760, H = 466
const papers = [
  ['Pipes, pools, and filters', 'Singh H, Kryscynski D, Li X, et al. · Strategic Management Journal, 2016, 37(8), 1649–1666', t('Verified', '已核实')],
  ['Ecosystem as structure', 'Adner R. · Journal of Management, 2016, 43(1), 39–58', t('Needs review', '需人工核对')],
  ['How communities share field notes', 'Chen L. · Working paper, 2024', t('No match', '无法匹配')],
]
const steps = [['preview', t('Preview', '预览引文')], ['check', t('Verify', '逐条核验')], ['compare', t('Compare', '核对差异')]]
const finishes = [3.1, 4.05, 5]
const { scale, progress, seek, labelTime } = useStage(frame, stage, { width: W, height: H }, (gsap, root) => {
  const q = (s: string) => root.querySelector(s)!
  const tl = gsap.timeline({ repeat: -1, repeatDelay: 0.15 })
  const hand = q('.psd-cursor')
  tl.from(q('.vd-content'), { opacity: 0, duration: 0.3 }, 0)
  tl.from(root.querySelectorAll('.vd-entry'), { opacity: 0, y: 16, duration: 0.4, stagger: 0.12 }, 0.1)
  tl.addLabel('preview', 0.8)
  tl.fromTo(hand, { opacity: 0 }, { opacity: 1, duration: 0.18 }, 1)
  glide(tl, hand, [730, 480], [640, 409], 1)
  press(tl, hand, q('.psd-btn'), 1.85)
  tl.to(hand, { opacity: 0, duration: 0.2 }, 2.05)
  tl.to(q('.vd-input'), { opacity: 0, y: -20, duration: 0.3 }, 2.2)
  tl.from(q('.vd-results'), { opacity: 0, y: 16, duration: 0.35 }, 2.45)
  root.querySelectorAll('.vd-segment').forEach((segment, i) => {
    tl.from(segment, { scaleX: 0, transformOrigin: 'left', duration: 0.32 }, finishes[i])
  })
  root.querySelectorAll('.vd-verdict').forEach((badge, i) => {
    tl.from(badge, { opacity: 0, x: 10, duration: 0.32 }, finishes[i])
  })
  tl.addLabel('check', 3.5)
  tl.to(hand, { opacity: 1, duration: 0.15 }, 5.45)
  glide(tl, hand, [640, 409], [627, 188], 5.45)
  press(tl, hand, q('.vd-review'), 6.3)
  tl.to(hand, { opacity: 0, duration: 0.2 }, 6.45)
  tl.fromTo(q('.vd-expand'), { gridTemplateRows: '0fr' }, { gridTemplateRows: '1fr', duration: 0.5, ease: 'power2.inOut' }, 6.45)
  tl.from(q('.vd-source'), { opacity: 0, y: -10, duration: 0.35 }, 6.75)
  tl.fromTo(q('.psd-mark'), { backgroundSize: '0% 100%' }, { backgroundSize: '100% 100%', duration: 0.4 }, 7)
  tl.addLabel('compare', 7.45)
  tl.addLabel('end', 7.5)
  tl.to(q('.vd-content'), { opacity: 0, duration: 0.4 }, 11.6)
  return tl
})
const checked = computed(() => finishes.filter(at => progress.value >= at).length)
const current = computed(() => progress.value < finishes[0] ? 0 : progress.value < labelTime('compare') ? 1 : 2)
</script>

<template>
  <div class="psd">
    <div class="psd-top"><i /><i /><i /><b>{{ t('Verification', '文献核验') }}</b><span>/ {{ t('References', '参考文献') }}</span><span class="psd-tag">{{ t('ILLUSTRATION', '示意') }}</span></div>
    <div ref="frame" class="psd-frame" :style="{ '--scale': scale, '--w': W + 'px', '--h': H + 'px' }">
      <div ref="stage" class="psd-stage" aria-hidden="true">
        <div class="vd-content">
          <div class="vd-input">
            <strong>{{ t('Preview references', '预览引文') }} · 3</strong>
            <div v-for="([title, citation], i) in papers" :key="title" class="vd-entry">
              <b><span>#{{ i + 1 }}</span> {{ title }}</b>
              <p>{{ citation }}</p>
            </div>
            <span class="psd-btn">{{ t('Start verification', '开始核验') }}</span>
          </div>
          <div class="vd-results">
            <strong>{{ t('Checked', '已核验') }} {{ checked }} / 3</strong>
            <div class="vd-bar"><i v-for="i in 3" :key="i" class="vd-segment" /></div>
            <div v-for="([title, , verdict], i) in papers" :key="title" class="vd-row" :class="{ 'vd-review': i === 1 }">
              <div class="vd-line">
                <span>#{{ i + 1 }}</span><b>{{ title }}</b><span class="vd-verdict">{{ verdict }}</span>
              </div>
              <div v-if="i === 1" class="vd-expand">
                <div class="vd-source">
                  <div class="vd-fields">
                    <span>{{ t('Field', '字段') }}</span><span>{{ t('Citation', '引文') }}</span><span>Crossref</span>
                    <b>{{ t('Year', '年份') }} ≠</b><b>2016</b>
                    <div><b class="psd-mark">2017 {{ t('issue', '卷期年') }}</b> · 2016 {{ t('online', '在线年') }}</div>
                  </div>
                  <p>Journal of Management · 43(1) · 39–58</p>
                </div>
              </div>
            </div>
          </div>
          <div class="psd-cursor" v-html="HAND" />
        </div>
      </div>
    </div>
    <div class="psd-steps" role="group" :aria-label="t('Verification steps', '核验步骤')">
      <button v-for="([label, text], i) in steps" :key="label" type="button" :aria-current="current === i ? 'step' : undefined" @click="seek(label)"><b>{{ i + 1 }}</b>{{ text }}</button>
    </div>
  </div>
</template>

<style scoped>
.psd { container-type: inline-size; }
.psd-frame { height: calc(var(--h) * var(--scale)); }
.psd-stage { width: var(--w); height: var(--h); transform: scale(var(--scale)); }
.vd-input, .vd-results { position: absolute; inset: 26px 32px; font-size: 19px; }
strong { display: block; font-size: 22px; }
.vd-entry, .vd-row { margin-top: 12px; padding: 16px 20px; border: 1px solid var(--d-line); background: var(--d-bg); border-radius: 12px; }
.vd-row { padding-block: 12px; }
.vd-entry p, .vd-source p { color: var(--d-muted); font-size: 15px; margin-top: 6px; }
.vd-entry span, .vd-line > span:first-child { color: var(--d-muted); font: 16px var(--vp-font-family-mono); margin-right: 8px; }
.psd-btn { position: absolute; bottom: 0; right: 0; width: 178px; height: 48px; font-size: 17px; }
.vd-bar { display: flex; height: 10px; margin: 12px 0 20px; background: var(--d-soft); border-radius: 6px; overflow: hidden; }
.vd-segment { flex: 1; background: var(--tone); }
.vd-segment:first-child, .vd-bar + .vd-row { --tone: #16a34a; }
.vd-segment:nth-child(2), .vd-review { --tone: #eab308; }
.vd-segment:last-child, .vd-row:last-child { --tone: #dc2626; }
.vd-line, .vd-verdict { display: flex; align-items: center; gap: 8px; }
.vd-verdict { margin-left: auto; font-size: 16px; padding: 5px 12px; border-radius: 20px; background: color-mix(in srgb, var(--tone) 12%, transparent); }
.vd-verdict::before { content: ''; background: var(--tone); border-radius: 50%; width: 9px; height: 9px; }
.vd-expand { display: grid; }
.vd-source { overflow: hidden; font-size: 18px; }
.vd-fields { display: grid; grid-template-columns: 20% 24% 1fr; row-gap: 8px; margin-top: 12px; border-top: 1px solid var(--d-line); padding-top: 12px; }
.vd-fields span { font-size: 15px; color: var(--d-muted); }
.vd-source p { margin-top: 12px; }
@container (max-width: 540px) {
  .psd-frame { height: 368px; }
  .psd-stage { width: 100%; height: 100%; transform: none; }
  .psd-cursor { display: none; }
  .vd-input, .vd-results { inset: 14px; font-size: 13px; }
  strong { font-size: 16px; }
  .vd-entry, .vd-row { padding: 10px; margin-top: 8px; }
  .vd-entry p, .vd-source, .vd-source p, .vd-fields span { font-size: 12px; }
  .vd-bar { height: 6px; margin: 10px 0 14px; }
  .vd-entry span, .vd-line > span:first-child { font-size: 12px; margin-right: 0; }
  .vd-line, .vd-verdict { gap: 5px; }
  .vd-verdict { flex: none; font-size: 11px; padding: 4px 6px; }
  .vd-verdict::before { width: 6px; height: 6px; }
  .vd-fields { grid-template-columns: 23% 22% 1fr; row-gap: 4px; }
  .psd-btn { height: 32px; width: 140px; font-size: 13px; }
  .psd-steps { gap: 2px; padding-inline: 6px; }
  .psd-steps button { gap: 4px; padding-inline: 5px; }
}
</style>
