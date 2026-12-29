<script setup lang="ts">
import { computed } from "vue";
import type { WebEvidence } from "../../api/generated";
import Disclosure from "../../components/Disclosure.vue";
import Icon from "../../components/Icon.vue";
import { useDates } from "../workspace/format";
import { useVerificationMessages } from "./messages";

const props = defineProps<{ web: WebEvidence }>();
const message = useVerificationMessages();
const { short } = useDates();
const evidence = computed(() => props.web.sources.filter(source => source.fields?.length));
const leads = computed(() => props.web.sources.filter(source => !source.fields?.length));
</script>

<template>
  <article class="candidate stack web-sources">
    <div class="row">
      <strong>{{ message("webChecked") }}</strong>
      <small class="muted">{{ web.provider }} · {{ web.model }}</small>
      <time class="muted num" :datetime="web.checked_at" :title="new Date(web.checked_at).toLocaleString()">{{ short(web.checked_at) }}</time>
    </div>
    <p v-if="!evidence.length" class="muted">{{ message(leads.length ? "webUnconfirmed" : "no_evidence") }}</p>
    <div v-for="source in evidence" :key="source.url">
      <a :href="source.url" target="_blank" rel="noopener noreferrer">
        <span>{{ source.title }}</span><Icon name="arrow-up-right" size="sm" />
      </a>
      <small class="muted">{{ message("webFields") }} · {{ source.fields?.map(k => message(k)).join(" · ") }}</small>
    </div>
    <Disclosure v-if="leads.length" :items="[{ key: 'links', label: message('webLead', leads.length) }]">
      <template #links>
        <a v-for="source in leads" :key="source.url" :href="source.url" target="_blank" rel="noopener noreferrer">
          <span>{{ source.title }}</span><Icon name="arrow-up-right" size="sm" />
        </a>
      </template>
    </Disclosure>
  </article>
</template>

<style scoped>
.web-sources { gap: 8px; font-size: 13px; line-height: 1.5; }
time { margin-left: auto; font-size: 12px; }
a { display: flex; align-items: baseline; gap: 4px; text-decoration: underline; text-underline-offset: 3px; }
a:hover { text-decoration-thickness: 2px; }
</style>
