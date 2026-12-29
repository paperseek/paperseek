<script setup lang="ts">
import { computed } from 'vue'
import { useData, withBase } from 'vitepress'

const props = defineProps<{ name: string, width: string, height: string, caption: string }>()
const { isDark } = useData()
const src = computed(() => withBase('/images/design/' + props.name + (isDark.value ? '-dark.png' : '-light.png')))
</script>

<template>
  <figure>
    <a :href="src" target="_blank" rel="noopener">
      <img :src="src" :alt="caption" :width="width" :height="height" loading="lazy" decoding="async" />
    </a>
    <figcaption>{{ caption }}</figcaption>
  </figure>
</template>

<style scoped>
figure { margin: 24px auto; text-align: center; }
a { display: inline-block; max-width: 100%; padding: 12px; background: #fff; border: 1px solid var(--vp-c-divider); border-radius: 10px; overflow: hidden; cursor: zoom-in; }
.dark a { background: #0a0a0a; }
img { display: block; max-width: 100%; height: auto; }
figcaption { margin-top: 4px; font-size: 13px; line-height: 1.6; color: var(--vp-c-text-2); }
</style>
