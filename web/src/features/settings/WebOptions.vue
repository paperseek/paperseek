<script setup lang="ts">
import { computed } from "vue";
import UiSelect from "../../components/UiSelect.vue";
import { useVerificationMessages } from "../verification/messages";
import type { Defaults } from "./store";
const m = useVerificationMessages();
const props = defineProps<{
  defaults: Pick<Defaults, "web_mode" | "web_scope" | "search">;
  options: { id: string; provider: string; model: string }[];
}>();
const emit = defineEmits<{ save: [patch: Partial<Defaults>] }>();
const names: Record<string, string> = { openai: "OpenAI Web Search", deepseek: "DeepSeek Web Search", tavily: "Tavily", brave: "Brave Search" };
const providers = computed(() => [...new Set(props.options.map(x => x.provider))].map(value => ({ value, label: names[value] || value })));
const selected = computed(() => props.options.find(x => x.id === props.defaults.search));
const provider = computed({
  get: () => selected.value?.provider || "",
  set: (value: string) => emit("save", { search: props.options.find(x => x.provider === value)?.id }),
});
const models = computed(() => props.options.filter(x => x.provider === provider.value).map(x => ({ value: x.id, label: x.model })));
</script>
<template>
  <div class="field"><span class="label">{{ m("webMode") }}</span>
    <UiSelect :model-value="defaults.web_mode || 'manual'" :options="[{ value: 'manual', label: m('manual') }, { value: 'automatic', label: m('automatic') }]"
      :label="m('webMode')" size="sm" @update:model-value="emit('save', { web_mode: $event })" /></div>
  <p class="help">{{ m("privacy") }}</p>
  <div class="field"><span class="label">{{ m("webProvider") }}</span>
    <UiSelect v-model="provider" :options="providers" :placeholder="m('webMissing')" :label="m('webProvider')" size="sm" /></div>
  <div v-if="selected && (!['brave', 'tavily'].includes(provider) || models.length > 1)" class="field">
    <span class="label">{{ m("webModel") }}</span>
    <UiSelect :model-value="selected.id" :options="models" :label="m('webModel')" size="sm" @update:model-value="emit('save', { search: $event })" /></div>
  <div class="field"><span class="label">{{ m("scope") }}</span>
    <UiSelect :model-value="defaults.web_scope || 'academic'" :options="[{ value: 'academic', label: m('academic') }, { value: 'all', label: m('allWeb') }]"
      :label="m('scope')" size="sm" @update:model-value="emit('save', { web_scope: $event })" /></div>
</template>
