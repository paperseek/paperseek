<script setup lang="ts">
import { computed, reactive, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ApiError } from "../../api/client";
import type { SourceDescriptor } from "../../api/types";
import Icon from "../../components/Icon.vue";
import JournalTables from "./JournalTables.vue";
import OpenAccessLinks from "./OpenAccessLinks.vue";
import UiSelect from "../../components/UiSelect.vue";
import UiSheet from "../../components/UiSheet.vue";
import { toast } from "../../components/toast";
import { useLocale } from "../../locales";
import { useUi, useUiError } from "../../locales/ui";
import { pasteApiKeys } from "./key-paste";
import { useDates } from "../workspace/format";
import { loadSettings, settingsApi, sourceSetting, workspaceSettings, type Probe } from "./store";

const route = useRoute();
const router = useRouter();
const { sourceName, t } = useLocale();
const u = useUi();
const uiError = useUiError();
const { ago } = useDates();
const testing = reactive(new Set<string>());
const editing = ref<SourceDescriptor | null>(null);
const form = reactive({ api_key: "", clear: false, options: {} as Record<string, string> });
const initialOptions = ref<Record<string, string>>({});
const dirty = computed(() => Boolean(
  form.api_key.trim() ||
  form.clear ||
  Object.keys(form.options).some((key) => (form.options[key] || "") !== (initialOptions.value[key] || "")),
));
const showKey = ref(false);
const busy = ref(false);
const sheetProbe = ref<Probe | null>(null);
const sheetError = ref("");
const descriptors = computed(() => workspaceSettings.descriptors);
const defaultSource = computed({
  get: () => workspaceSettings.defaults?.source || "",
  set: async (value: string) => {
    try {
      await settingsApi.saveDefaults({ source: value });
      toast(u("savedToast"), { tone: "ok" });
    } catch {
      toast(u("actionFailed"), { tone: "fail" });
    }
  },
});
const sourceOptions = computed(() => descriptors.value.filter((item) => sourceSetting(item.id)?.usable).map((item) => ({ value: item.id, label: sourceName(item.id, item.label) })));
const optionLabels: Record<string, () => string> = {
  openalex_email: () => u("contactEmail"), crossref_email: () => u("contactEmail"),
  pubmed_tool: () => u("pubmedTool"), pubmed_email: () => u("pubmedEmail"), wos_db: () => u("wosDb"),
};
const abbreviations: Record<string, string> = {
  openalex: "OA", semanticscholar: "S2", pubmed: "PM", arxiv: "ar", crossref: "CR", datacite: "DC", paperhub: "CS", wos: "WS", googlescholar: "GS", wanfang: "万", nssd: "社", yiigle: "医",
};
function initials(item: SourceDescriptor) {
  return abbreviations[item.id] || item.label.slice(0, 2);
}
function editable(item: SourceDescriptor) {
  const setting = sourceSetting(item.id);
  return setting && (setting.access !== "provided" || item.api_key === "not_required") && setting.access !== "unavailable" &&
    (item.api_key !== "not_required" || Object.keys(setting.options).length > 0);
}
function canTest(item: SourceDescriptor) {
  const setting = sourceSetting(item.id);
  return setting?.usable && (item.api_key === "not_required" || setting.access !== "provided");
}
const testable = computed(() => descriptors.value.filter(canTest));
function keyText(item: SourceDescriptor) {
  const setting = sourceSetting(item.id);
  if (!setting) return { main: "—", muted: true };
  if (setting.access === "unavailable") return { main: u("platformUnavailable"), muted: true };
  if (item.api_key === "not_required" || (setting.access === "provided" && !setting.has_key))
    return { main: u("keyNotNeeded"), muted: true };
  if (setting.access === "provided") return { main: u("keyEnv") };
  const personal = setting.access === "personal";
  return {
    main: setting.has_key ? (setting.key_origin === "environment" ? u("keyEnv") : u("keySet")) : u("keyUnset"),
    sub: personal ? u("personalKey") : u(`req_${item.api_key}` as "req_optional"),
    muted: !setting.has_key,
    alert: (personal || item.api_key === "required") && !setting.has_key,
  };
}
function optionsText(item: SourceDescriptor) {
  if (!editable(item)) return "—";
  const options = sourceSetting(item.id)?.options || {};
  const entries = Object.entries(options);
  if (!entries.length) return "—";
  return entries.map(([key, value]) => `${optionLabels[key]?.() || key} · ${value || u("notFilled")}`).join(u("listSep"));
}
async function test(id: string, reload = true) {
  testing.add(id);
  try {
    await settingsApi.testSource(id);
  } catch {
    /* Recorded result is shown after reload. */
  } finally {
    testing.delete(id);
    if (reload) await loadSettings(true);
  }
}
async function testAll() {
  // One reload after every test has recorded its result, so no row shows an earlier snapshot.
  await Promise.all(testable.value.map((item) => test(item.id, false)));
  await loadSettings(true);
}
watch([() => route.query.source, () => workspaceSettings.loaded], ([id, ready]) => {
  if (!ready || typeof id !== "string") return;
  const item = descriptors.value.find(entry => entry.id === id);
  if (item && editable(item)) configure(item);
  void router.replace({ query: { ...route.query, source: undefined } });
}, { immediate: true });
watch(() => workspaceSettings.loaded, ready => { if (!ready) editing.value = null; });
const missingKey = computed(() => {
  if (!editing.value) return false;
  const setting = sourceSetting(editing.value.id);
  return (editing.value.api_key === "required" || setting?.access === "personal") &&
    (form.clear || (!setting?.has_key && !form.api_key.trim()));
});
function configure(item: SourceDescriptor) {
  editing.value = item;
  form.api_key = "";
  form.clear = false;
  form.options = { ...(sourceSetting(item.id)?.options || {}) };
  if (item.id === "pubmed" && !form.options.pubmed_tool) form.options.pubmed_tool = "paperseek";
  initialOptions.value = { ...form.options };
  sheetProbe.value = null;
  sheetError.value = "";
  showKey.value = false;
}
async function saveSource(close = true) {
  if (!editing.value || busy.value || (missingKey.value && !form.clear)) return false;
  busy.value = true;
  sheetError.value = "";
  try {
    await settingsApi.saveSource(editing.value.id, {
      api_key: form.clear ? "" : form.api_key.trim() || null,
      options: Object.keys(form.options).length ? form.options : null,
    });
    await loadSettings(true);
    if (close) {
      editing.value = null;
      toast(u("savedToast"), { tone: "ok" });
    }
    return true;
  } catch (e) {
    sheetError.value = e instanceof ApiError ? e.code : "generic";
    return false;
  } finally {
    busy.value = false;
  }
}
async function testSheet() {
  const item = editing.value;
  if (!item || missingKey.value || !(await saveSource(false)) || editing.value !== item) return;
  form.api_key = "";
  form.clear = false;
  busy.value = true;
  try {
    sheetProbe.value = await settingsApi.testSource(item.id).catch(() => ({ ok: false, latency_ms: null, code: "request_failed" }));
    await loadSettings(true);
  } finally {
    busy.value = false;
  }
}
</script>

<template>
  <div class="toolbar">
    <UiSelect v-model="defaultSource" :options="sourceOptions" :label="u('defaultSource')" :prefix="u('defaultSource')" size="sm" inline />
    <span class="xs muted source-note">{{ u("sourcesNote") }}</span>
    <div class="row end"><button class="btn btn-outline btn-sm" type="button" :disabled="testing.size > 0 || !testable.length" @click="testAll"><Icon v-if="testing.size" name="loader" />{{ u("testAll") }}</button></div>
  </div>
  <div class="table-wrap settings-table">
    <table class="table">
      <thead>
        <tr><th>{{ u("colSourceName") }}</th><th class="shrink">{{ u("colKey") }}</th><th class="shrink">{{ u("colStatus") }}</th><th>{{ u("colSourceOptions") }}</th><th class="shrink"><span class="sr-only">{{ u("colActions") }}</span></th></tr>
      </thead>
      <tbody>
        <tr v-for="item in descriptors" :key="item.id" :class="{ off: !sourceSetting(item.id)?.usable }">
          <td><div class="row" style="gap: 10px; flex-wrap: nowrap"><span class="prov">{{ initials(item) }}</span><span class="stack"><span class="medium">{{ sourceName(item.id, item.label) }}</span><span v-if="item.capabilities.citation_expansion" class="xs muted">{{ u("citationSupport") }}</span><span v-else-if="item.status === 'temporarily_unavailable'" class="xs muted">{{ u("srcTempUnavailable") }}</span></span></div></td>
          <td><span class="sm" :class="{ muted: keyText(item).muted && !keyText(item).alert }">{{ keyText(item).main }}<span v-if="sourceSetting(item.id)?.key_hint" class="mono xs muted"> · ••••{{ sourceSetting(item.id)?.key_hint }}</span></span><p v-if="keyText(item).sub" class="xs" :class="{ muted: !keyText(item).alert }" :style="keyText(item).alert ? 'color: var(--destructive)' : undefined">{{ keyText(item).sub }}</p></td>
          <td>
            <span v-if="testing.has(item.id)" class="row sm muted" style="gap: 6px; flex-wrap: nowrap"><Icon name="loader" />{{ u("testing") }}</span>
            <span v-else-if="!sourceSetting(item.id)?.usable" class="row sm" style="gap: 6px; flex-wrap: nowrap"><Icon name="circle-minus" />{{ u("srcUnusable") }}</span>
            <div v-else-if="canTest(item) && sourceSetting(item.id)?.test.status !== 'untested'" class="stack" style="gap: 2px">
              <span class="row sm" style="gap: 6px; flex-wrap: nowrap" :style="sourceSetting(item.id)?.test.status === 'failed' ? 'color: var(--destructive)' : undefined"><Icon :name="sourceSetting(item.id)?.test.status === 'ok' ? 'ok' : 'fail'" />{{ u(sourceSetting(item.id)?.test.status === "ok" ? "connOk" : "connFailed") }}</span>
              <span class="xs muted num" style="padding-left: 22px">{{ sourceSetting(item.id)?.test.status === "ok" ? `${sourceSetting(item.id)?.test.latency_ms ?? 0} ms` : uiError(sourceSetting(item.id)?.test.code || "") }} · {{ ago(sourceSetting(item.id)?.test.tested_at) }}</span>
            </div>
            <span v-else class="row sm" style="gap: 6px; flex-wrap: nowrap"><Icon name="ok" />{{ u("srcUsable") }}</span>
          </td>
          <td class="sm wrap source-options" :class="{ muted: optionsText(item) === '—' || sourceSetting(item.id)?.usable }" style="min-width: 160px">{{ optionsText(item) }}</td>
          <td>
            <button v-if="!sourceSetting(item.id)?.usable && editable(item)" class="btn btn-sm" type="button" style="height: 28px" @click="configure(item)">{{ u("configureKey") }}</button>
            <div v-else class="row" style="gap: 2px; flex-wrap: nowrap">
              <button v-if="canTest(item)" class="btn btn-ghost btn-sm" type="button" style="height: 28px" :disabled="testing.has(item.id)" @click="test(item.id)">{{ u("test") }}</button>
              <button v-if="editable(item)" class="btn btn-outline btn-sm" type="button" style="height: 28px" @click="configure(item)">{{ u("configure") }}</button>
            </div>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
  <p class="xs muted row" style="gap: 6px; flex-wrap: nowrap; align-items: baseline"><Icon name="lock" size="xs" />{{ u("sourcesFoot") }}</p>

  <JournalTables />
  <OpenAccessLinks />

  <UiSheet v-if="editing" :title="u('configureSource', { name: sourceName(editing.id, editing.label) })" :description="u('configureSourceDesc')" :busy="busy" :close-on-backdrop="!dirty" @close="editing = null">
    <form id="source-form" class="stack" style="gap: 16px" autocomplete="off" @submit.prevent="saveSource()">
      <div v-if="editing.credential" class="field">
        <label class="label" for="source-key">{{ editing.credential.input_label || u("apiKey") }} <span class="muted" style="font-weight: 400">· {{ sourceSetting(editing.id)?.access === "personal" ? u("personalKey") : u(`req_${editing.api_key}` as "req_optional") }}</span></label>
        <div class="ig">
          <input id="source-key" v-model="form.api_key" @paste="pasteApiKeys" :type="showKey ? 'text' : 'password'" spellcheck="false" :placeholder="sourceSetting(editing.id)?.key_origin === 'settings' && !form.clear ? '••••••••' : ''" :disabled="form.clear" />
          <button class="btn btn-ghost btn-icon btn-xs" type="button" :aria-label="u(showKey ? 'hideKey' : 'showKey')" style="margin-right: 4px" @click="showKey = !showKey"><Icon :name="showKey ? 'eye-off' : 'eye'" /></button>
        </div>
        <p class="help">{{ u("apiKeyPool") }}</p>
        <p class="help">
          <template v-if="sourceSetting(editing.id)?.key_origin === 'settings'">{{ form.clear ? u("clearKeyPending") : u("apiKeyKeep") }} · <button type="button" class="link" @click="form.clear = !form.clear">{{ form.clear ? u("cancel") : u("clearKey") }}</button> · </template>
          <a class="link" :href="editing.credential.guidance_url" target="_blank" rel="noopener">{{ u("getKey") }}</a>
        </p>
      </div>
      <div v-for="(_, key) in form.options" :key="key" class="field">
        <label class="label" :for="`source-${key}`">{{ optionLabels[key]?.() || key }}</label>
        <input :id="`source-${key}`" v-model="form.options[key]" class="input" :type="String(key).endsWith('email') ? 'email' : 'text'" maxlength="320" />
        <p v-if="String(key).endsWith('email')" class="help">{{ u("contactEmailHelp") }}</p>
      </div>
      <div v-if="sheetProbe" class="alert" role="status">
        <Icon :name="sheetProbe.ok ? 'ok' : 'fail'" />
        <p class="alert-title">{{ u(sheetProbe.ok ? "testOk" : "testFail") }}</p>
        <p class="alert-desc">{{ sheetProbe.ok ? `${sourceName(editing.id, editing.label)} · ${sheetProbe.latency_ms ?? 0} ms` : uiError(sheetProbe.code || '') }}</p>
        <div class="alert-act"><button class="btn btn-ghost btn-sm" type="button" style="height: 28px" :disabled="busy || missingKey" @click="testSheet">{{ u("retest") }}</button></div>
      </div>
      <button v-else class="btn btn-outline btn-sm" type="button" style="align-self: flex-start" :disabled="busy || missingKey" @click="testSheet"><Icon v-if="busy" name="loader" />{{ u("testConnection") }}</button>
      <p v-if="sheetError" class="help danger-text" role="alert">{{ t(sheetError) === sheetError ? uiError(sheetError) : t(sheetError) }}</p>
    </form>
    <template #footer>
      <button class="btn btn-outline btn-sm" type="button" :disabled="busy" @click="editing = null">{{ u("cancel") }}</button>
      <button class="btn btn-sm" :class="{ 'btn-destructive': form.clear }" type="submit" form="source-form" :disabled="busy || (missingKey && !form.clear)">{{ u(form.clear ? "clearKey" : "save") }}</button>
    </template>
  </UiSheet>
</template>

<style scoped>
@media (max-width: 640px) {
  .source-note { display: none; }
}
</style>
