<script setup lang="ts">
import { useVerificationMessages } from "../verification/messages";
const tab = defineModel<string>({ required: true });
const m = useVerificationMessages();
</script>

<template>
  <div class="seg" role="radiogroup" :aria-label="m('functionModel')" style="flex-wrap: wrap">
    <label v-for="id in ['search', 'review', 'verify']" :key="id">
      <input v-model="tab" type="radio" :value="id" /><span>{{ m('tab_' + id) }}</span>
    </label>
  </div>
</template>
