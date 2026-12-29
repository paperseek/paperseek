<script setup lang="ts">
import { useVerificationMessages } from "../verification/messages";
const tab = defineModel<string>({ required: true });
const m = useVerificationMessages();

const tasks = ["search", "review", "verify"];
function navigate(event: KeyboardEvent) {
  const index = tasks.indexOf(tab.value);
  const next = { ArrowLeft: (index + tasks.length - 1) % tasks.length, ArrowRight: (index + 1) % tasks.length,
    Home: 0, End: tasks.length - 1 }[event.key];
  if (next === undefined) return;
  event.preventDefault();
  tab.value = tasks[next];
  (event.currentTarget as HTMLElement).querySelectorAll("button")[next].focus();
}
</script>

<template>
  <div class="tabs" role="tablist" :aria-label="m('functionModel')" @keydown="navigate">
    <button v-for="id in tasks" :key="id" class="tab" type="button" role="tab"
      :class="{ active: tab === id }" :aria-selected="tab === id" :tabindex="tab === id ? 0 : -1"
      @click="tab = id">{{ m('tab_' + id) }}</button>
  </div>
</template>

<style scoped>
.tabs { align-self: flex-start; width: fit-content; }
@media (max-width: 480px) {
  .tab { padding-inline: 7px; font-size: 13px; }
}
</style>
