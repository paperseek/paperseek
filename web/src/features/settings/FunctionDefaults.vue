<script setup lang="ts">
import { computed, ref } from "vue";
import { useRoute } from "vue-router";
import Icon from "../../components/Icon.vue";
import ConnectionSheet from "./ConnectionSheet.vue";
import UiSelect from "../../components/UiSelect.vue";
import { toast } from "../../components/toast";
import { useLocale } from "../../locales";
import { useUi } from "../../locales/ui";
import { connectionOptions, connectionsOf, loadSettings, settingsApi, workspaceSettings, type Connection, type ConnectionKind, type Defaults } from "./store";
import { KIND_LABELS } from "./provider-sites";
import WebOptions from "./WebOptions.vue";
import FunctionTabs from "./FunctionTabs.vue";
import { useVerificationMessages } from "../verification/messages";

const { t } = useLocale();
const u = useUi();
const m = useVerificationMessages();
const emit = defineEmits<{ changed: [] }>();
const adding = ref<ConnectionKind>();
const task = useRoute().query.task;
const tab = ref(task === "verify" || task === "review" ? task : "search");
const searchOptions = computed(() => [
  ...connectionsOf("search"),
  ...connectionsOf("llm").filter(c => c.has_key && (
    (c.provider === "openai" && c.base_url === "https://api.openai.com/v1") ||
    (c.provider === "deepseek" && ["https://api.deepseek.com", "https://api.deepseek.com/v1"].includes(c.base_url)))),
]);
async function added(item: Connection) {
  adding.value = undefined;
  await loadSettings(true);
  emit("changed");
  if (item.kind === "search") await save({ search: item.id });
}
const defaults = computed(() => workspaceSettings.defaults);
const preOptions = computed(() => (["local_fusion", "embedding_rerank", "decision"] as const).map((mode) => {
  const missing = mode === "embedding_rerank" ? !connectionsOf("embedding").length : mode === "decision" ? !connectionsOf("decision").length : false;
  return { value: mode, label: u(`pre_${mode}`), desc: missing ? u("needsConnection") : t(`preRanking_${mode}_help`), disabled: missing };
}));

async function save(patch: Partial<Defaults>) {
  try {
    workspaceSettings.defaults = await settingsApi.saveDefaults(patch);
    toast(u("savedToast"), { tone: "ok" });
  } catch {
    toast(u("actionFailed"), { tone: "fail" });
  }
}
const llm = computed(() => tab.value === "review" ? "review_llm" : tab.value === "verify" ? "verification_llm" : "search_llm");
const label = computed(() => tab.value === "review" ? u("defaultReviewModel") : tab.value === "verify" ? m("assistantModel") : u("defaultSearchModel"));
const ranking = computed({ get: () => defaults.value?.pre_ranking || "local_fusion", set: (pre_ranking) => void save({ pre_ranking }) });
const rankKinds = computed(() => ranking.value === "decision" ? ["decision"] as const :
  ranking.value === "embedding_rerank" ? ["embedding", "reranker"] as const : []);
</script>

<template>
  <section class="card c" aria-labelledby="defaults-title">
    <div class="card-header"><h2 id="defaults-title" class="card-title">{{ u("defaultsTitle") }}</h2></div>
    <div v-if="defaults" class="card-content stack" style="gap: 14px">
      <FunctionTabs v-model="tab" />
      <div class="field"><span class="label">{{ label }}</span>
        <button v-if="!connectionsOf('llm').length" class="btn btn-outline btn-sm" type="button" @click="adding = 'llm'">
          <Icon name="plus" />{{ m("addConfig") }}
        </button>
        <UiSelect v-else :model-value="defaults[llm] || ''" :options="connectionOptions('llm')" :label="label" size="sm"
          :placeholder="u('needsConnection')" @update:model-value="save({ [llm]: $event })" />
      </div>
      <template v-if="tab === 'search'">
        <div class="field"><span class="label">{{ u("preRanking") }}</span>
          <UiSelect v-model="ranking" :options="preOptions" :label="u('preRanking')" size="sm" /></div>
        <div v-for="kind in rankKinds" :key="kind" class="field"><span class="label">{{ KIND_LABELS[kind] }}</span>
          <button v-if="!connectionsOf(kind).length" class="btn btn-outline btn-sm" type="button" @click="adding = kind">
            <Icon name="plus" />{{ m("addConfig") }}
          </button>
          <UiSelect v-else :model-value="defaults[kind]" :options="connectionOptions(kind)" :label="KIND_LABELS[kind]" size="sm"
            :placeholder="u('needsConnection')" @update:model-value="save({ [kind]: $event })" /></div>
      </template>
      <WebOptions v-if="tab === 'verify'" :defaults="defaults" :options="searchOptions" personal @save="save" @add="adding = 'search'" />
    </div>
    <ConnectionSheet v-if="adding" :kind="adding" @close="adding = undefined" @saved="added" />
  </section>
</template>
