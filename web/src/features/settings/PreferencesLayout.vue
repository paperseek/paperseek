<script setup lang="ts">
import { computed, onMounted, watch, watchEffect } from "vue";
import { useRoute } from "vue-router";
import Icon from "../../components/Icon.vue";
import UiSelect from "../../components/UiSelect.vue";
import { useLocale } from "../../locales";
import { useTheme, type ThemeMode } from "../../locales/theme";
import { useUi } from "../../locales/ui";
import { setHeader } from "../workspace/state";
import { sections, rememberSection } from "./navigation";
import { loadSettings, workspaceSettings } from "./store";
import SettingsSources from "./SettingsSources.vue";

defineProps<{ connectionCount?: number }>();
const route = useRoute();
const u = useUi();
const { language, setLanguage } = useLocale();
const { theme, setTheme } = useTheme();
const section = computed(() => sections.find(item => item === route.params.section) || "general");
const usable = computed(() => workspaceSettings.sources.filter(item => item.usable).length);
const languageValue = computed({ get: () => language.value, set: (value: "zh" | "en") => setLanguage(value) });
const themeValue = computed({ get: () => theme.value, set: (value: ThemeMode) => setTheme(value) });
const themeOptions = computed(() => (["system", "light", "dark"] as const).map((value) => ({ value, label: u(`theme_${value}`) })));
watch(section, rememberSection, { immediate: true });
watchEffect(() => setHeader(u("settings")));
onMounted(() => void loadSettings(true));
</script>

<template>
  <main class="page settings-page">
    <nav class="tabs" role="tablist" :aria-label="u('settings')">
      <RouterLink v-for="id in sections" :key="id" class="tab" :class="{ active: section === id }"
        role="tab" :aria-selected="section === id" :to="'/settings/' + id">
        {{ u(`tab_${id}`) }}
        <span v-if="id === 'models' && workspaceSettings.loaded && connectionCount != null" class="badge badge-secondary">{{ connectionCount }}</span>
        <span v-if="id === 'sources' && workspaceSettings.loaded" class="badge badge-secondary">{{ usable }} / {{ workspaceSettings.sources.length }}</span>
      </RouterLink>
    </nav>
    <div v-if="workspaceSettings.error" class="alert" role="alert">
      <Icon name="fail" /><p class="alert-title">{{ u("loadError") }}</p>
      <div class="alert-act"><button class="btn btn-outline btn-sm" type="button" @click="loadSettings(true)">{{ u("retry") }}</button></div>
    </div>
    <slot v-if="section === 'models' && !workspaceSettings.error" name="models" />
    <SettingsSources v-else-if="section === 'sources' && !workspaceSettings.error" />
    <div v-else-if="section === 'general'" class="stack general-settings">
      <section class="card c preferences" :aria-label="u('tab_general')">
        <div class="card-content">
          <slot name="service" />
          <div class="setrow">
            <div class="stack"><h2 class="sm medium">{{ u("language") }}</h2><p class="help">{{ u("generalDesc") }}</p></div>
            <UiSelect v-model="languageValue" :options="[{ value: 'zh', label: '简体中文' }, { value: 'en', label: 'English' }]" :label="u('language')" size="sm" />
          </div>
          <div class="setrow">
            <div class="stack"><div class="sm medium">{{ u("appearance") }}</div><p class="help">{{ u("appearanceDesc") }}</p></div>
            <UiSelect v-model="themeValue" :options="themeOptions" :label="u('appearance')" size="sm" />
          </div>
        </div>
      </section>
      <slot name="general" />
    </div>
  </main>
</template>

<style scoped>
.settings-page { max-width: 1072px; margin-inline: auto; }
.tabs { align-self: flex-start; }
.general-settings { gap: 16px; }
.preferences { padding-block: 6px; }
.preferences :deep(.setrow .menu-root) { max-width: 216px; flex-shrink: 0; }
@media (max-width: 640px) {
  .preferences :deep(.setrow) { align-items: stretch; flex-direction: column; gap: 8px; }
  .preferences :deep(.setrow .menu-root) { max-width: none; }
  .tab { padding-inline: 7px; font-size: 13px; }
  .tab .badge { display: none; }
}
</style>

<style>
/* Keep actions in view when a full table would require horizontal scrolling. */
.settings-table { container-type: inline-size; }
@container (max-width: 800px) {
  .settings-table .table, .settings-table tbody { display: block; }
  .settings-table thead { position: absolute; clip-path: inset(50%); width: 1px; height: 1px; overflow: hidden; }
  .settings-table tr {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    align-items: center;
    gap: 8px 12px;
    padding: 12px;
  }
  .settings-table tr + tr { border-top: 1px solid var(--border); }
  .settings-table .table tr td {
    min-width: 0 !important;
    padding: 0;
    border: 0;
    white-space: normal;
    overflow-wrap: anywhere;
  }
  .settings-table .table td:last-child { grid-area: 1 / 2; justify-self: end; }
  .settings-table .table td.connection-roles { grid-column: 1 / -1; grid-row: 3; }
  .settings-table .table td.connection-roles:not(:has(.badge)), .settings-table td.source-options { display: none; }
  .settings-table .table td.endpoint p { display: none; }
  .settings-table .table td.endpoint span { display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
}
</style>
