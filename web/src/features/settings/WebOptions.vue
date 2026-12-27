<script setup lang="ts">
import { computed } from "vue";
import { useLocale } from "../../locales";
import Icon from "../../components/Icon.vue";
import UiSelect from "../../components/UiSelect.vue";
import { useVerificationMessages } from "../verification/messages";
import type { Defaults } from "./store";
const m = useVerificationMessages();
const { providerName } = useLocale();
const props = defineProps<{
  defaults: Pick<Defaults, "web_scope" | "search">;
  personal?: boolean;
  options: { id: string; provider: string; model: string; kind?: string; base_url?: string }[];
}>();
const emit = defineEmits<{ add: []; save: [patch: Partial<Defaults>] }>();
const names: Record<string, string> = { openai: "OpenAI Web Search", deepseek: "DeepSeek Web Search", tavily: "Tavily", brave: "Brave Search" };
const connections = computed(() => props.options.map(item => ({
  value: item.id,
  label: [item.kind === "llm" ? m("reuseLlm") : "", names[item.provider] || providerName(item.provider),
    item.model === "search" ? "" : item.model,
    props.options.filter(other => other.provider === item.provider && other.model === item.model).length > 1
      ? (item.base_url?.replace(/^https?:\/\//, "").split(/[/?#]/)[0] || item.id) : ""].filter(Boolean).join(" · "),
})));
const providers = computed(() => [...new Set(props.options.map(x => x.provider))].map(value => ({ value, label: names[value] || providerName(value) })));
const selected = computed(() => props.options.find(x => x.id === props.defaults.search));
const provider = computed({
  get: () => selected.value?.provider || "",
  set: (value: string) => emit("save", { search: props.options.find(x => x.provider === value)?.id }),
});
const models = computed(() => props.options.filter(x => x.provider === provider.value).map(x => ({ value: x.id, label: x.model })));
</script>
<template>
  <div v-if="personal" class="field">
    <span class="label">{{ m("webProvider") }}</span>
    <div class="search-choice">
      <UiSelect v-if="connections.length" :model-value="defaults.search || ''" :options="connections" size="sm"
        :label="m('webProvider')" :placeholder="m('chooseSearch')" @update:model-value="emit('save', { search: $event })" />
      <button class="btn btn-outline btn-sm" type="button" @click="emit('add')"><Icon name="plus" />{{ m("addConfig") }}</button>
    </div>
  </div>
  <p v-else-if="!providers.length" class="help">{{ m("webMissing") }}</p>
  <div v-else class="field"><span class="label">{{ m("webProvider") }}</span>
    <UiSelect v-model="provider" :options="providers" :placeholder="m('webMissing')" :label="m('webProvider')" size="sm" /></div>
  <div v-if="!personal && selected && (selected.model !== 'search' || models.length > 1)" class="field">
    <span class="label">{{ m("webModel") }}</span>
    <UiSelect :model-value="selected.id" :options="models" :label="m('webModel')" size="sm" @update:model-value="emit('save', { search: $event })" /></div>
  <div v-if="selected" class="field"><span class="label">{{ m("scope") }}</span>
    <UiSelect :model-value="defaults.web_scope || 'academic'" :options="[{ value: 'academic', label: m('academic') }, { value: 'all', label: m('allWeb') }]"
      :label="m('scope')" size="sm" @update:model-value="emit('save', { web_scope: $event })" /></div>
</template>

<style scoped>
.search-choice { display: flex; gap: 8px; }
.search-choice > :first-child { min-width: 0; flex: 1; }
@media (max-width: 540px) {
  .search-choice { flex-direction: column; }
}
</style>
