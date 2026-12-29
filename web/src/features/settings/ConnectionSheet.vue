<script setup lang="ts">
import { computed, reactive, ref, watch } from "vue";
import { ApiError } from "../../api/client";
import Icon from "../../components/Icon.vue";
import UiSelect from "../../components/UiSelect.vue";
import UiSheet from "../../components/UiSheet.vue";
import { useLocale } from "../../locales";
import { useUi, useUiError } from "../../locales/ui";
import { pasteApiKeys } from "./key-paste";
import { searchProviderDefaults, decisionModelOptions, decisionProviderDefaults, providerDefaults, rerankerProviderDefaults, retrievalProviderDefaults } from "../search/provider-presets";
import {
  defaultSiteForLanguage,
  detectProviderSite,
  hasDualSites,
  KIND_LABELS,
  officialEndpointSite,
  providerKeyLink,
  sitePreset,
  type ProviderSite,
} from "./provider-sites";
import { workspaceSettings, settingsApi, type Connection, type ConnectionKind, type Probe } from "./store";

const props = defineProps<{ kind: ConnectionKind; connection?: Connection; connections?: Connection[] }>();
const emit = defineEmits<{ close: []; saved: [connection: Connection] }>();
const { providerName, language } = useLocale();
const u = useUi();
const uiError = useUiError();
const kinds: Array<{ value: ConnectionKind; label: string }> = (
  ["llm", "embedding", "reranker", "decision", "search"] as const
).map((value) => ({ value, label: KIND_LABELS[value] }));
const tables: Record<ConnectionKind, Record<string, readonly string[]>> = {
  llm: providerDefaults,
  embedding: Object.fromEntries(Object.entries(retrievalProviderDefaults).filter(([key]) => key !== "local")),
  reranker: Object.fromEntries(Object.entries(rerankerProviderDefaults).filter(([key]) => key)),
  decision: decisionProviderDefaults,
  search: searchProviderDefaults,
};
const form = reactive({
  kind: props.connection?.kind || props.kind,
  provider: props.connection?.provider || "",
  model: props.connection?.model || "",
  base_url: props.connection?.base_url || "",
  api_type: props.connection?.api_type || "",
  api_key: "",
  key_source: props.connection?.key_source || "",
});
const showKey = ref(false);
const busy = ref(false);
const testing = ref(false);
const probe = ref<Probe | null>(null);
const error = ref("");
const editing = computed(() => Boolean(props.connection));
const draftKeys = reactive<Record<ProviderSite, string>>({ cn: "", intl: "" });

function resetDraftKeys() {
  draftKeys.cn = "";
  draftKeys.intl = "";
}
function preset(provider: string, kind = form.kind) {
  const row = tables[kind][provider] || [];
  return kind === "llm"
    ? { model: row[0] || "", api_type: row[1] || "openai_chat", base_url: row[2] || "" }
    : { model: row[0] || (kind === "search" && provider === "custom" ? "tavily" : ""), api_type: "", base_url: row[1] || "" };
}
function applyProvider(provider: string) {
  resetDraftKeys();
  const base = preset(provider);
  if (hasDualSites(provider, form.kind)) {
    const initialSite = defaultSiteForLanguage(language.value);
    const regional = sitePreset(provider, form.kind, initialSite);
    if (regional.base_url) base.base_url = regional.base_url;
    if (regional.model) base.model = regional.model;
  }
  Object.assign(form, base, { key_source: "" });
}
const dualSite = computed(() => hasDualSites(form.provider, form.kind));
const activeSite = computed(() => detectProviderSite(form.provider, form.kind, form.base_url));
// Manual endpoint edits and the site buttons must isolate credentials identically.
watch(() => form.base_url.trim().replace(/\/+$/, ""), (url, previous) => {
  if (!dualSite.value) return;
  const before = detectProviderSite(form.provider, form.kind, previous);
  const after = detectProviderSite(form.provider, form.kind, url);
  if (before) draftKeys[before] = form.api_key;
  form.key_source = "";
  form.api_key = after ? draftKeys[after] || "" : "";
}, { flush: "sync" });
function selectSite(site: ProviderSite) {
  if (activeSite.value === site) return;
  const previousPresetModel = activeSite.value
    ? sitePreset(form.provider, form.kind, activeSite.value).model
    : preset(form.provider).model;
  const target = sitePreset(form.provider, form.kind, site);
  if (target.base_url) form.base_url = target.base_url;
  if (target.model && (!form.model.trim() || form.model.trim() === previousPresetModel)) {
    form.model = target.model;
  }
}
watch(() => form.kind, (kind, previous) => {
  if (previous === undefined || editing.value) return;
  form.api_key = "";
  form.provider = Object.keys(tables[kind])[0];
  applyProvider(form.provider);
}, { immediate: true });
if (!form.provider) {
  form.provider = Object.keys(tables[form.kind])[0];
  applyProvider(form.provider);
}
watch(() => form.provider, (provider, previous) => {
  if (previous && provider !== previous) {
    form.api_key = "";
    applyProvider(provider);
  }
});
watch(() => [form.provider, form.model, form.base_url, form.api_type, form.api_key, form.key_source, form.kind], () => (probe.value = null));

const providerOptions = computed(() => {
  const keys = [...Object.keys(tables[form.kind])];
  if (props.connection && props.connection.kind === form.kind && !keys.includes(props.connection.provider)) {
    keys.unshift(props.connection.provider);
  }
  return keys.map((value) => ({ value, label: providerName(value) }));
});
const isProtocol = computed(() => form.kind === "search" && form.provider === "custom");
const hasModel = computed(() => form.kind !== "search" || ["openai", "zhipu"].includes(form.provider));
const protocols = ["tavily", "brave", "searxng"].map(value => ({ value, label: providerName(value) }));
const catalog = ref<string[]>([]);
const fetching = ref(false);
const canList = computed(() => hasModel.value && (
  (form.kind === "llm" && !["custom", "hunyuan", "qianfan"].includes(form.provider)) ||
  ["openrouter", "ollama", "typesafe", "siliconflow"].includes(form.provider) ||
  (["openai", "nvidia"].includes(form.provider) && form.kind !== "reranker")
));
const modelSuggestions = computed(() => {
  const values = form.kind === "decision" ? decisionModelOptions[form.provider as keyof typeof decisionModelOptions] : null;
  const siteModel = activeSite.value ? sitePreset(form.provider, form.kind, activeSite.value).model : "";
  return [...new Set([siteModel, preset(form.provider).model, ...(values || []), ...catalog.value].filter(Boolean))];
});
const needsKey = computed(() => form.provider !== "ollama" && form.provider !== "searxng" && !(isProtocol.value && form.model === "searxng"));
const sameEndpoint = computed(() => props.connection?.provider === form.provider && props.connection?.base_url.replace(/\/$/, "") === form.base_url.trim().replace(/\/$/, ""));
const canKeep = computed(() => props.connection?.has_key && !props.connection.key_source && sameEndpoint.value);
const keyMissing = computed(() => needsKey.value && !form.api_key.trim() && !form.key_source && !canKeep.value);
const endpointSite = (item: { provider: string; kind: ConnectionKind; base_url: string }) =>
  officialEndpointSite(item, preset(item.provider, item.kind).base_url);
const keyOptions = computed(() => {
  const currentSite = endpointSite(form);
  if (!needsKey.value || form.provider === "custom" || !currentSite) return [];
  const sources = (props.connections || workspaceSettings.connections).filter(c =>
    c.has_key && !c.key_source && c.id !== props.connection?.id && c.provider === form.provider && endpointSite(c) === currentSite);
  return [{ value: "", label: u(canKeep.value ? "keyStored" : "keyManual") }, ...sources.map(c => ({
    value: c.id, label: [u("keyFrom"), kinds.find(k => k.value === c.kind)?.label, c.model].join(" · "),
    hint: c.key_hint ? "••••" + c.key_hint : "",
  }))];
});
watch(keyOptions, options => {
  if (form.key_source && !options.some(o => o.value === form.key_source)) form.key_source = "";
});
watch(() => form.key_source, () => { form.api_key = ""; });
watch(() => [form.provider, form.base_url, form.api_key, form.key_source, form.kind], () => {
  catalog.value = [];
  error.value = "";
});
const host = computed(() => form.base_url.replace(/^https?:\/\//, "").split("/")[0]);
const siteHelpText = computed(() => {
  if (activeSite.value === "cn") return u("siteHintCn", { host: host.value });
  if (activeSite.value === "intl") return u("siteHintIntl", { host: host.value });
  return u("siteHintCustom", { host: host.value || "—" });
});
const keyLink = computed(() => providerKeyLink(form.provider, form.kind, form.base_url));
const keyLinkLabel = computed(() => {
  if (keyLink.value.site === "cn") return u("getKeyCn");
  if (keyLink.value.site === "intl") return u("getKeyIntl");
  return u("getKey");
});
const apiTypes = [
  { value: "openai_chat", label: "OpenAI Chat Completions" },
  { value: "openai_responses", label: "OpenAI Responses" },
  { value: "anthropic_messages", label: "Anthropic Messages" },
];
const apiTypeLabel = computed(() => apiTypes.find((item) => item.value === form.api_type)?.label.replace(" Completions", "") || "");

const activePreset = computed(() => {
  const base = preset(form.provider, form.kind);
  if (hasDualSites(form.provider, form.kind)) {
    const site = activeSite.value || defaultSiteForLanguage(language.value);
    const regional = sitePreset(form.provider, form.kind, site);
    return {
      model: regional.model || base.model,
      base_url: regional.base_url || base.base_url,
      api_type: base.api_type,
    };
  }
  return base;
});
const dirty = computed(() => {
  if (form.api_key.trim()) return true;
  if (props.connection) {
    return (
      form.provider !== props.connection.provider ||
      form.model.trim() !== props.connection.model ||
      form.base_url.trim() !== props.connection.base_url ||
      (form.kind === "llm" && form.api_type !== props.connection.api_type) ||
      form.key_source !== (props.connection.key_source || "")
    );
  }
  return (
    Boolean(form.key_source) ||
    form.model.trim() !== activePreset.value.model ||
    form.base_url.trim() !== activePreset.value.base_url
  );
});

function normalizeBaseUrlInput() {
  const trimmed = form.base_url.trim();
  if (!/^https?:\/\//i.test(trimmed)) return;
  const cleaned = form.kind === "llm" && form.api_type === "anthropic_messages"
    ? trimmed.replace(/\/v1\/messages\/?$/i, "").replace(/\/messages\/?$/i, "")
    : trimmed.replace(/\/(?:chat\/completions|responses|embeddings|reranks?)\/?$/i, "");
  if (cleaned !== form.base_url) form.base_url = cleaned;
}

function body() {
  normalizeBaseUrlInput();
  return {
    kind: form.kind, provider: form.provider, model: form.model.trim(), base_url: form.base_url.trim(),
    api_type: form.kind === "llm" ? form.api_type : "",
    key_source: form.key_source,
    api_key: form.key_source ? null : form.api_key.trim() || (canKeep.value ? null : ""),
  };
}
async function fetchModels() {
  fetching.value = true;
  error.value = "";
  const query = { ...body(), id: props.connection?.id || "" };
  try {
    const models = await settingsApi.models(query);
    if (form.provider === query.provider && form.kind === query.kind && body().base_url === query.base_url) {
      catalog.value = models;
      if (!models.length) error.value = "model_catalog_unavailable";
    }
  } catch {
    error.value = "model_catalog_unavailable";
  } finally {
    fetching.value = false;
  }
}
async function test() {
  testing.value = true;
  error.value = "";
  try {
    probe.value = await settingsApi.testDraft({ ...body(), id: props.connection?.id || "" });
  } catch (e) {
    error.value = e instanceof ApiError ? e.code : "generic";
  } finally {
    testing.value = false;
  }
}
async function save() {
  if (busy.value || keyMissing.value || !form.base_url.trim() || !form.model.trim()) return;
  busy.value = true;
  error.value = "";
  try {
    const saved = props.connection ? await settingsApi.update(props.connection.id, body()) : await settingsApi.create(body());
    if (probe.value) await settingsApi.test(saved.id).catch(() => undefined);
    emit("saved", saved);
  } catch (e) {
    error.value = e instanceof ApiError ? e.code : "generic";
  } finally {
    busy.value = false;
  }
}
</script>

<template>
  <UiSheet :title="u(editing ? 'editConnection' : 'addConnection')" :description="u('addConnectionDesc')" :busy="busy" :close-on-backdrop="!dirty" @close="emit('close')">
    <form id="connection-form" class="stack" style="gap: 16px" autocomplete="off" @submit.prevent="save">
      <div class="field">
        <span class="label">{{ u("kind") }}</span>
        <div class="seg" role="radiogroup" :aria-label="u('kind')" style="width: 100%">
          <label v-for="item in kinds" :key="item.value" style="flex: 1 0 auto"><input v-model="form.kind" type="radio" name="connection-kind" :value="item.value" :disabled="editing" /><span class="kind-label">{{ item.label }}</span></label>
        </div>
        <p class="help">{{ u(`noConnectionsDesc_${form.kind}`) }}</p>
      </div>
      <div class="field">
        <span class="label">{{ u("providerLabel") }}</span>
        <UiSelect v-model="form.provider" :options="providerOptions" :label="u('providerLabel')" />
      </div>
      <div v-if="dualSite" class="field">
        <span class="label">{{ u("providerSite") }}</span>
        <div class="seg" role="radiogroup" :aria-label="u('providerSite')" style="width: 100%">
          <label v-for="site in (['cn', 'intl'] as const)" :key="site" style="flex: 1 0 0">
            <input type="radio" name="connection-site" :value="site" :checked="activeSite === site" @change="selectSite(site)" />
            <span class="kind-label">{{ u(site === "cn" ? "siteCn" : "siteIntl") }}</span>
          </label>
        </div>
        <p class="help">{{ siteHelpText }}</p>
      </div>
      <div v-if="isProtocol" class="field">
        <span class="label">{{ u("searchProtocol") }}</span>
        <UiSelect v-model="form.model" :options="protocols" :label="u('searchProtocol')" />
      </div>
      <div v-if="hasModel" class="field">
        <div class="row" style="justify-content: space-between">
          <label class="label" for="connection-model">{{ u("model") }}</label>
          <button v-if="canList" class="btn btn-ghost btn-xs" type="button"
            :disabled="fetching || !form.base_url || !form.model || (keyMissing && !['openrouter', 'nvidia'].includes(form.provider))"
            @click="fetchModels"><Icon v-if="fetching" name="loader" />{{ u("loadModels") }}</button>
        </div>
        <UiSelect v-if="catalog.length" v-model="form.model" :label="u('chooseModel')" :placeholder="u('chooseModel')"
          :options="catalog.map(value => ({ value, label: value }))" />
        <div class="ig"><input id="connection-model" v-model="form.model" list="connection-models" required maxlength="256" aria-describedby="connection-model-help" /><Icon name="chevron-down" class="muted" style="margin-right: 12px" /></div>
        <datalist id="connection-models"><option v-for="model in modelSuggestions" :key="model" :value="model" /></datalist>
        <p id="connection-model-help" class="help">{{ u("modelHelp") }}</p>
      </div>
      <div v-if="keyOptions.length > 1" class="field">
        <span class="label">{{ u("keySource") }}</span>
        <UiSelect v-model="form.key_source" :options="keyOptions" :label="u('keySource')" />
      </div>
      <div v-if="!form.key_source" class="field">
        <label class="label" for="connection-key">{{ u("apiKey") }} <span v-if="!needsKey" class="muted">· {{ u("req_optional") }}</span></label>
        <div class="ig">
          <input id="connection-key" v-model="form.api_key" @paste="pasteApiKeys" :type="showKey ? 'text' : 'password'" autocomplete="off" spellcheck="false" :placeholder="canKeep ? '••••••••' : ''" />
          <button class="btn btn-ghost btn-icon btn-xs" type="button" :aria-label="u(showKey ? 'hideKey' : 'showKey')" style="margin-right: 4px" @click="showKey = !showKey"><Icon :name="showKey ? 'eye-off' : 'eye'" /></button>
        </div>
        <p class="help">{{ u("apiKeyPool") }}</p>
        <p v-if="canKeep || keyLink.url" class="help">
          <template v-if="canKeep">{{ u("apiKeyKeep") }}<template v-if="keyLink.url"> · </template></template>
          <a v-if="keyLink.url" class="link" :href="keyLink.url" target="_blank" rel="noopener">{{ keyLinkLabel }} ↗</a>
        </p>
      </div>
      <details style="border: 1px solid var(--border); border-radius: 10px" :open="form.provider === 'custom' || !form.base_url">
        <summary class="row" style="cursor: pointer; padding: 8px 12px; justify-content: space-between; flex-wrap: nowrap"><span class="sm medium">{{ u("advanced") }}</span><span class="xs muted row" style="gap: 4px; flex-wrap: nowrap; min-width: 0"><span class="truncate">{{ [host, form.kind === "llm" ? apiTypeLabel : ""].filter(Boolean).join(" · ") }}</span><Icon name="chevron-down" /></span></summary>
        <div class="stack" style="gap: 12px; padding: 4px 12px 12px">
          <div class="field"><label class="label" for="connection-url">{{ u("baseUrl") }}</label><input id="connection-url" v-model="form.base_url" class="input" type="url" required maxlength="2048" placeholder="https://" @blur="normalizeBaseUrlInput" /></div>
          <div v-if="form.kind === 'llm'" class="field"><span class="label">{{ u("apiType") }}</span><UiSelect v-model="form.api_type" :options="apiTypes" :label="u('apiType')" /></div>
        </div>
      </details>
      <div v-if="probe" class="alert" role="status">
        <Icon :name="probe.ok ? 'ok' : 'fail'" />
        <p class="alert-title">{{ u(probe.ok ? "testOk" : "testFail") }}</p>
        <p class="alert-desc">{{ probe.ok ? u("testOkDesc", { model: form.model, ms: probe.latency_ms ?? 0 }) : uiError(probe.code || '') }}</p>
        <div class="alert-act"><button class="btn btn-ghost btn-sm" type="button" style="height: 28px" :disabled="testing" @click="test">{{ u("retest") }}</button></div>
      </div>
      <button v-else class="btn btn-outline btn-sm" type="button" style="align-self: flex-start" :disabled="testing || keyMissing || !form.base_url.trim() || !form.model.trim()" @click="test"><Icon v-if="testing" name="loader" />{{ testing ? u("testing") : u("testConnection") }}</button>
      <p v-if="error" class="help danger-text" role="alert">{{ uiError(error) }}</p>
    </form>
    <template #footer>
      <button class="btn btn-outline btn-sm" type="button" :disabled="busy" @click="emit('close')">{{ u("cancel") }}</button>
      <button class="btn btn-sm" type="submit" form="connection-form" :disabled="busy || keyMissing || !form.base_url.trim() || !form.model.trim()"><Icon v-if="busy" name="loader" />{{ u("save") }}</button>
    </template>
  </UiSheet>
</template>

<style scoped>
.seg .kind-label { width: 100%; padding-inline: 8px; white-space: nowrap; }
@media (max-width: 420px) {
  .seg .kind-label { padding-inline: 3px; font-size: 12px; }
}
</style>
