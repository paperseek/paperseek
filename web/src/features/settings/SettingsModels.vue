<script setup lang="ts">
import { computed, reactive, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ApiError } from "../../api/client";
import AppDialog from "../../components/AppDialog.vue";
import Icon from "../../components/Icon.vue";
import ProviderIcon from "../../components/ProviderIcon.vue";
import UiMenu from "../../components/UiMenu.vue";
import UiSelect from "../../components/UiSelect.vue";
import { toast } from "../../components/toast";
import { useLocale } from "../../locales";
import { useUi, useUiError } from "../../locales/ui";
import { useDates } from "../workspace/format";
import FunctionDefaults from "./FunctionDefaults.vue";
import ConnectionSheet from "./ConnectionSheet.vue";
import { detectProviderSite, KIND_LABELS } from "./provider-sites";
import { connectionStatus, loadSettings, settingsApi, workspaceSettings, type Connection, type ConnectionKind, type Defaults } from "./store";

// Deployments can show personal connections below a separate set of managed defaults.
const props = defineProps<{ personal?: Connection[]; personalDefaults?: Defaults | null }>();
const emit = defineEmits<{ changed: [] }>();
const route = useRoute();
const router = useRouter();
const { providerName } = useLocale();
const u = useUi();
const uiError = useUiError();
const { ago } = useDates();
const kinds: Array<{ value: ConnectionKind; label: string }> = (
  ["llm", "embedding", "reranker", "decision", "search"] as const
).map((value) => ({ value, label: KIND_LABELS[value] }));
const kind = ref<ConnectionKind>((kinds.some((item) => item.value === route.query.kind) ? route.query.kind : "llm") as ConnectionKind);
const sheet = ref<{ kind: ConnectionKind; connection?: Connection } | null>(null);
const onboardingReturn = ref(false);
const testing = reactive(new Set<string>());
const removing = ref<Connection | null>(null);
const replacement = ref("");
const removeBusy = ref(false);
const removeError = ref("");
const defaults = computed(() => props.personal ? null : workspaceSettings.defaults);
const removalDefaults = computed(() => props.personal ? (props.personalDefaults ?? null) : workspaceSettings.defaults);
const connectionsOf = (type: ConnectionKind) => (props.personal ?? workspaceSettings.connections).filter(item => item.kind === type);
const rows = computed(() => connectionsOf(kind.value));
async function refresh() {
  if (props.personal) emit("changed");
  else await loadSettings(true);
}
watch(kind, (value) => void router.replace({ query: { ...route.query, kind: value === "llm" ? undefined : value } }));
watch(() => route.query.add, (value) => {
  if (kinds.some((item) => item.value === value)) {
    const cameFromSearch = typeof window !== "undefined" && window.history.state?.back === "/search";
    onboardingReturn.value = value === "llm" && cameFromSearch && connectionsOf("llm").length === 0;
    kind.value = value as ConnectionKind;
    sheet.value = { kind: value as ConnectionKind };
    void router.replace({ query: { ...route.query, add: undefined } });
  }
}, { immediate: true });

function providerWithSite(item: Connection): string {
  const name = providerName(item.provider);
  const site = detectProviderSite(item.provider, item.kind, item.base_url);
  return site ? `${name} · ${u(site === "cn" ? "siteCn" : "siteIntl")}` : name;
}

async function saveDefault(patch: Partial<Defaults>) {
  try {
    workspaceSettings.defaults = await settingsApi.saveDefaults(patch);
    toast(u("savedToast"), { tone: "ok" });
  } catch (e) {
    toast(uiError(e instanceof ApiError ? e.code : "generic"), { tone: "fail" });
  }
}
function roles(item: Connection): string[] {
  const value = defaults.value;
  if (!value) return [];
  if (item.kind === "llm") return [
    value.search_llm === item.id ? u("useSearch") : "",
    value.review_llm === item.id ? u("useReview") : "",
    value.verification_llm === item.id ? u("useVerification") : "",
    value.search === item.id ? u("useWebVerification") : "",
  ].filter(Boolean);
  return value[item.kind] === item.id ? [u("useDefault")] : [];
}
function apiLabel(item: Connection) {
  if (item.kind === "search") return providerName(item.provider) + " · Search";
  if (item.kind !== "llm") return item.kind === "decision" ? "Decision" : item.kind === "embedding" ? "Embeddings" : "Rerank";
  return { openai_chat: "OpenAI Chat Completions", openai_responses: "OpenAI Responses", anthropic_messages: "Anthropic Messages" }[item.api_type] || item.api_type;
}
async function test(item: Connection, reload = true) {
  testing.add(item.id);
  try {
    await settingsApi.test(item.id);
  } catch {
    /* The row shows the recorded failure after reload. */
  } finally {
    testing.delete(item.id);
    if (reload) await refresh();
  }
}
async function testAll(rows: Connection[]) {
  // One reload after every test has recorded its result, so no row shows an earlier snapshot.
  await Promise.all(rows.map((item) => test(item, false)));
  await refresh();
}
async function setDefault(item: Connection, role: "search_llm" | "review_llm" | "verification_llm" | ConnectionKind) {
  await saveDefault({ [role === "llm" ? "search_llm" : role]: item.id });
}
function askRemove(item: Connection) {
  removing.value = item;
  replacement.value = "";
  removeError.value = "";
}
function needsReplacement(item: Connection): boolean {
  const value = removalDefaults.value;
  if (!value) return false;
  if (item.kind === "llm") return [value.search_llm, value.review_llm, value.verification_llm].includes(item.id);
  return value[item.kind] === item.id;
}
const inUse = computed(() => Boolean(removing.value && needsReplacement(removing.value)));
const replacements = computed(() => connectionsOf(removing.value?.kind || "llm")
  .filter((item) => item.id !== removing.value?.id)
  .map((item) => ({
    value: item.id,
    label: item.model,
    desc: item.base_url.replace(/^https?:\/\//, ""),
    status: connectionStatus(item),
  })));
async function remove() {
  if (!removing.value || removeBusy.value) return;
  removeBusy.value = true;
  removeError.value = "";
  try {
    await settingsApi.remove(removing.value.id, inUse.value ? replacement.value : "");
    removing.value = null;
    toast(u("deletedToast"), { tone: "ok" });
    await refresh();
  } catch (e) {
    removeError.value = e instanceof ApiError ? e.code : "generic";
  } finally {
    removeBusy.value = false;
  }
}
async function saved(created: Connection) {
  const shouldReturn = onboardingReturn.value && created.kind === "llm";
  onboardingReturn.value = false;
  sheet.value = null;
  toast(u("savedToast"), { tone: "ok" });
  await refresh();
  if (shouldReturn) await router.push("/search");
}
</script>

<template>
  <slot><FunctionDefaults /></slot>

  <section class="stack" style="gap: 12px; min-width: 0" :aria-label="u('modelConnections')">
    <div class="toolbar">
      <div class="stack" style="gap: 2px">
        <h2 class="card-title">{{ u("modelConnections") }}</h2>
        <p v-if="kind === 'search'" class="help">{{ u("webConnectionsHelp") }}</p>
      </div>
      <div class="row end" style="gap: 8px">
        <button v-if="rows.length" class="btn btn-outline btn-sm" type="button" :disabled="testing.size > 0" @click="testAll(rows)">
          <Icon v-if="rows.some(row => testing.has(row.id))" name="loader" />{{ u("testAll") }}
        </button>
        <button class="btn btn-sm" type="button" @click="sheet = { kind }">
          <Icon name="plus" />{{ u("addConnection") }}
        </button>
      </div>
    </div>
    <div class="seg" style="align-self: flex-start; max-width: 100%" role="radiogroup" :aria-label="u('modelKinds')">
      <label v-for="item in kinds" :key="item.value"><input v-model="kind" type="radio" name="model-kind" :value="item.value" /><span style="white-space: nowrap">{{ item.label }}<small style="font: inherit; white-space: pre"> · {{ connectionsOf(item.value).length }}</small></span></label>
    </div>
    <div v-if="workspaceSettings.loaded && !rows.length" class="empty">
      <span class="empty-media"><Icon name="sliders" size="lg" /></span>
      <p class="empty-title">{{ u("noConnections", { kind: KIND_LABELS[kind] }) }}</p>
      <p class="empty-desc">{{ u(`noConnectionsDesc_${kind}`) }}</p>
    </div>
    <div v-else class="table-wrap settings-table">
      <table class="table">
        <thead>
          <tr><th>{{ u("colConnection") }}</th><th>{{ u("colEndpoint") }}</th><th v-if="!personal" class="shrink">{{ u("colUse") }}</th><th class="shrink">{{ u("colConnectivity") }}</th><th class="shrink"><span class="sr-only">{{ u("colActions") }}</span></th></tr>
        </thead>
        <tbody v-if="!workspaceSettings.loaded">
          <tr v-for="index in 2" :key="index"><td style="min-width: 200px"><span class="skeleton" style="height: 28px; width: 70%"></span></td><td><span class="skeleton" style="height: 14px; width: 60%"></span></td><td v-if="!personal"></td><td></td><td></td></tr>
        </tbody>
        <tbody v-else>
          <tr v-for="item in rows" :key="item.id">
            <td style="min-width: 200px"><div class="row" style="gap: 10px; flex-wrap: nowrap"><span class="prov" style="font-size: 12px"><ProviderIcon :provider="item.provider" :site="detectProviderSite(item.provider, item.kind, item.base_url)" :fallback-text="item.model" /></span><span class="stack" style="min-width: 0"><span class="medium truncate">{{ item.kind === "search" && item.model === "search" ? providerWithSite(item) : item.model }}</span><span class="xs muted">{{ providerWithSite(item) }} · {{ item.kind === "search" ? u("webConnections") : KIND_LABELS[item.kind] }}<span v-if="item.key_hint" class="mono"> · ••••{{ item.key_hint }}</span></span></span></div></td>
            <td class="wrap endpoint" style="min-width: 180px"><span class="sm mono muted">{{ item.base_url.replace(/^https?:\/\//, "").split("/")[0] }}</span><p class="xs muted">{{ apiLabel(item) }}</p></td>
            <td v-if="!personal" class="connection-roles"><div v-if="roles(item).length" class="row" style="gap: 4px; flex-wrap: wrap"><span v-for="role in roles(item)" :key="role" class="badge badge-secondary">{{ role }}</span></div><span v-else class="xs muted">—</span></td>
            <td>
              <span v-if="testing.has(item.id)" class="row sm muted" style="gap: 6px; flex-wrap: nowrap"><Icon name="loader" />{{ u("testing") }}</span>
              <div v-else-if="item.test.status !== 'untested'" class="stack" style="gap: 2px">
                <span class="row sm" style="gap: 6px; flex-wrap: nowrap" :style="item.test.status === 'failed' ? 'color: var(--destructive)' : undefined"><Icon :name="item.test.status === 'ok' ? 'ok' : 'fail'" />{{ u(item.test.status === "ok" ? "connOk" : "connFailed") }}</span>
                <span class="xs muted num" style="padding-left: 22px">{{ item.test.status === "ok" ? `${item.test.latency_ms ?? 0} ms` : uiError(item.test.code || '') }} · {{ ago(item.test.tested_at) }}</span>
              </div>
              <span v-else class="row sm muted" style="gap: 6px; flex-wrap: nowrap"><Icon name="circle-minus" />{{ u("untested") }}</span>
            </td>
            <td>
              <div class="row" style="gap: 2px; flex-wrap: nowrap">
                <button class="btn btn-ghost btn-sm" type="button" style="height: 28px" :disabled="testing.has(item.id)" @click="test(item)">{{ u("test") }}</button>
                <UiMenu :label="u('connMenu')" align="end" :min-width="176">
                  <template #trigger><Icon name="ellipsis" /></template>
                  <button class="opt" role="menuitem" data-menu-item type="button" @click="sheet = { kind: item.kind, connection: item }"><Icon name="pencil" />{{ u("edit") }}</button>
                  <template v-if="!personal && item.kind === 'llm'">
                    <button class="opt" role="menuitem" data-menu-item type="button" :disabled="defaults?.search_llm === item.id" @click="setDefault(item, 'search_llm')"><Icon name="search" />{{ u("setSearchDefault") }}</button>
                    <button class="opt" role="menuitem" data-menu-item type="button" :disabled="defaults?.verification_llm === item.id" @click="setDefault(item, 'verification_llm')"><Icon name="check" />{{ u("setVerificationDefault") }}</button>
                    <button class="opt" role="menuitem" data-menu-item type="button" :disabled="defaults?.review_llm === item.id" @click="setDefault(item, 'review_llm')"><Icon name="file-text" />{{ u("setReviewDefault") }}</button>
                  </template>
                  <button v-else-if="!personal && item.kind !== 'llm'" class="opt" role="menuitem" data-menu-item type="button" :disabled="defaults?.[item.kind] === item.id" @click="setDefault(item, item.kind)"><Icon name="check" />{{ u("setDefault") }}</button>
                  <div class="opt-sep" role="separator"></div>
                  <button class="opt danger" role="menuitem" data-menu-item type="button" @click="askRemove(item)"><Icon name="trash" />{{ u("remove") }}</button>
                </UiMenu>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
  <p class="xs muted row" style="gap: 6px; flex-wrap: nowrap; align-items: baseline"><Icon name="lock" size="xs" />{{ u("keyNote") }}</p>

  <ConnectionSheet v-if="sheet" :connections="personal" :kind="sheet.kind" :connection="sheet.connection" @close="sheet = null; onboardingReturn = false" @saved="saved" />
  <AppDialog v-if="removing" :title="u('deleteConnTitle')" :description="inUse && replacements.length ? u('deleteConnInUse') : u('deleteConnDesc')" :busy="removeBusy" @close="removing = null">
    <p class="sm medium">{{ removing.model }} <span class="muted" style="font-weight: 400">· {{ providerWithSite(removing) }}</span></p>
    <div v-if="inUse && replacements.length" class="field"><span class="label">{{ u("replacement") }}</span><UiSelect v-model="replacement" :options="replacements" :label="u('replacement')" :placeholder="u('replacement')" /></div>
    <p v-if="removeError" class="help danger-text" role="alert">{{ uiError(removeError) }}</p>
    <template #footer>
      <button class="btn btn-outline btn-sm" type="button" :disabled="removeBusy" @click="removing = null">{{ u("cancel") }}</button>
      <button class="btn btn-destructive btn-sm" type="button" :disabled="removeBusy || (inUse && replacements.length > 0 && !replacement)" @click="remove">{{ u("remove") }}</button>
    </template>
  </AppDialog>
</template>

<style scoped>
@media (max-width: 560px) {
  .seg { overflow-x: auto; }
  .seg span { font-size: 13px; padding-inline: 8px; }
  .seg small { display: none; }
}
</style>
