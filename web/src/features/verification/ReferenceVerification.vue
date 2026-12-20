<script setup lang="ts">
import { computed, ref, watch, watchEffect } from "vue";
import { useLocale } from "../../locales";
import { useUi } from "../../locales/ui";
import { setHeader } from "../workspace/state";
import { download, fields, useBatch, type Row } from "./batch";
import { label, sources } from "./messages";

const { language } = useLocale();
const zh = computed(() => language.value === "zh");
const u = useUi();
const message = (key: string) => label(key, zh.value);
watchEffect(() => setHeader(u("verification")));
const { input, file, style, sheet, column, sheets, columns, rows, useModel, error, importing, active, running,
  completed, reset, preview, pause, run } = useBatch();
const filter = ref("");
const page = ref(1);
const pageSize = 25;
const retryable = computed(() => rows.value.some(row => row.error || row.result?.verdict === "inconclusive"));
const started = computed(() => completed.value > 0 || running.value);
function state(row: Row) {
  return row.result?.verdict || (row.error ? "error" : row === rows.value[active.value] ? "checking" : "pending");
}
const counts = computed(() => {
  const totals: Record<string, number> = {};
  for (const row of rows.value) {
    const key = state(row);
    totals[key] = (totals[key] || 0) + 1;
  }
  return totals;
});
const filtered = computed(() => filter.value ? rows.value.filter(row => state(row) === filter.value) : rows.value);
const lastPage = computed(() => Math.max(1, Math.ceil(filtered.value.length / pageSize)));
const visible = computed(() => filtered.value.slice((page.value - 1) * pageSize, page.value * pageSize));
watch([filter, rows], () => { page.value = 1; });
watch(lastPage, limit => { page.value = Math.min(page.value, limit); });
watch(counts, totals => { if (!totals[filter.value]) filter.value = ""; });

function chooseFile(event: Event) {
  const picker = event.target as HTMLInputElement;
  file.value = picker.files?.[0];
  picker.value = "";  // Lets the same file be chosen again after it is removed.
  reset();
}
function clear() {
  file.value = undefined;
  input.value = "";
  reset();
}
function edit(row: Row) {
  row.citation.uncertain = false;
  row.result = undefined;
  row.duplicate = undefined;
  row.error = false;
}
</script>

<template>
  <main class="page verification">
    <form v-if="!rows.length" class="card create-card" @submit.prevent="preview">
      <div class="ch">
        <h2>{{ zh ? "导入参考文献" : "Import references" }}</h2>
      </div>
      <div class="cc">
        <label class="field">
          <span class="label">{{ zh ? "引文格式" : "Citation style" }}</span>
          <select v-model="style" class="select" :disabled="importing">
            <option value="auto">{{ zh ? "自动识别 · 可混合格式" : "Auto-detect mixed styles" }}</option>
            <option value="apa">APA</option><option value="mla">MLA</option>
            <option value="chicago">Chicago</option><option value="gb">GB/T 7714</option>
          </select>
        </label>
        <label v-if="!file" class="field">
          <span class="label">{{ zh ? "每行一条引文，或直接粘贴 BibTeX" : "One reference per line, or paste BibTeX" }}</span>
          <textarea v-model="input" class="input textarea" rows="7" :disabled="importing"
            placeholder="LeCun, Y., Bengio, Y., & Hinton, G. (2015). Deep learning. Nature, 521, 436–444. https://doi.org/10.1038/nature14539&#10;arXiv:1706.03762"></textarea>
        </label>
        <div class="field">
          <div class="row">
            <label class="file-picker btn btn-outline btn-sm">
              {{ zh ? "选择文件" : "Choose file" }}
              <input type="file" :disabled="importing" accept=".bib,.bibtex,.ris,.xlsx,.csv,.tsv,.txt" @change="chooseFile" />
            </label>
            <template v-if="file">
              <span>{{ file.name }}</span>
              <button class="btn btn-ghost btn-sm" type="button" :disabled="importing" @click="file = undefined">{{ zh ? "移除" : "Remove" }}</button>
            </template>
            <span v-else class="muted">BibTeX · Excel (.xlsx) · CSV · TSV · RIS · TXT</span>
          </div>
          <p class="help">{{ zh ? "每批最多 500 条，文件不超过 5 MiB。表格每行一条，可用“引文”列或题名、作者、年份、DOI 等分列。" : "Up to 500 entries and 5 MiB. Use one row per reference with a citation column or separate title, authors, year and DOI columns." }}</p>
        </div>
        <p v-if="error" class="failure" role="alert">{{ message(error) }}</p>
      </div>
      <div class="cf">
        <span class="muted">{{ zh ? "也可直接输入 DOI、arXiv 编号或 PMID" : "You can also enter a DOI, arXiv ID or PMID" }}</span>
        <button class="btn" :disabled="importing || (!file && !input.trim())">{{ importing ? (zh ? "解析中…" : "Parsing…") : (zh ? "预览引文" : "Preview references") }}</button>
      </div>
    </form>
    <template v-else>
      <section class="card overview">
        <div class="row spread">
          <h2 v-if="started" aria-live="polite">{{ zh ? "已核验" : "Checked" }} {{ completed }} / {{ rows.length }}</h2>
          <h2 v-else>{{ zh ? "引文预览" : "Preview" }} ({{ rows.length }})</h2>
          <div class="row">
            <button v-if="!started" class="btn btn-ghost btn-sm" :disabled="importing" @click="reset">{{ zh ? "返回导入" : "Back to import" }}</button>
            <button v-else-if="!running" class="btn btn-ghost btn-sm" @click="clear">{{ zh ? "清空并新建" : "Clear and restart" }}</button>
            <template v-if="completed">
              <button class="btn btn-outline btn-sm" @click="download(rows, 'csv')">{{ zh ? "导出 CSV" : "Export CSV" }}</button>
              <button class="btn btn-outline btn-sm" @click="download(rows, 'json')">JSON</button>
            </template>
          </div>
        </div>
        <progress v-if="started" :value="completed" :max="rows.length"></progress>
        <div v-if="!started && columns.length" class="row">
          <label v-if="sheets.length" class="field">{{ zh ? "工作表" : "Sheet" }}
            <select v-model="sheet" class="select" :disabled="importing" @change="column = -1; preview()">
              <option v-for="(name, index) in sheets" :key="index" :value="index">{{ name }}</option>
            </select>
          </label>
          <label class="field">{{ zh ? "引文列" : "Citation column" }}
            <select v-model="column" class="select" :disabled="importing" @change="preview">
              <option :value="-1">{{ zh ? "按表头识别，无表头取第一列" : "Use headers or first column" }}</option>
              <option v-for="(name, index) in columns" :key="index" :value="index">{{ index + 1 }} · {{ name }}</option>
            </select>
          </label>
        </div>
        <label v-if="!started" class="row">
          <input v-model="useModel" type="checkbox" />
          {{ zh ? "将难以识别的引文原文交给默认模型解析" : "Send hard-to-read citations to my default model for parsing" }}
        </label>
        <div class="row spread">
          <span v-if="!started" class="muted">{{ zh ? "展开引文可修改题名、作者等信息" : "Expand a reference to edit its details" }}</span>
          <select v-else v-model="filter" class="select inline" :aria-label="zh ? '筛选结果' : 'Filter results'">
            <option value="">{{ zh ? "全部" : "All" }} ({{ rows.length }})</option>
            <option v-for="(count, key) in counts" :key="key" :value="key">{{ message(key) }} ({{ count }})</option>
          </select>
          <button v-if="running" class="btn btn-outline" @click="pause">{{ zh ? "暂停" : "Pause" }}</button>
          <button v-else-if="completed < rows.length" class="btn" :disabled="importing" @click="run()">
            {{ completed ? (zh ? "继续核验" : "Resume") : (zh ? "开始核验" : "Start verification") }}
          </button>
          <button v-else-if="retryable" class="btn btn-outline" @click="run(true)">{{ zh ? "重试证据不足和失败项" : "Retry inconclusive and failed" }}</button>
        </div>
        <p v-if="completed" class="help">{{ zh ? "离开前请导出结果。" : "Export your results before leaving." }}</p>
      </section>
      <section class="entries">
        <details v-for="row in visible" :key="rows.indexOf(row)" class="entry">
          <summary>
            <span class="muted">#{{ row.citation.row }}</span>
            <span class="headline">{{ row.result?.reference.title || row.citation.title || row.citation.raw }}</span>
            <span class="status" :class="state(row)">{{ message(state(row)) }}</span>
          </summary>
          <div class="body stack">
            <p class="raw">{{ row.citation.raw }}</p>
            <p v-if="row.duplicate" class="muted">{{ zh ? "与第 " + row.duplicate + " 行重复" : "Duplicate of row " + row.duplicate }}</p>
            <p v-if="row.error" role="alert">{{ zh ? "本条核验失败，请检查连接并重试。" : "Check the connection and retry this entry." }}</p>
            <template v-if="row.result">
              <p v-if="row.result.model !== 'off'">{{ message('model_' + row.result.model) }}</p>
              <p v-if="row.result.issues.length && row.result.verdict !== 'identifier_only'">{{ row.result.issues.map(message).join(" · ") }}</p>
              <div class="row">
                <span v-for="(check, index) in row.result.checks" :key="index" class="attempt">
                  {{ sources[check.source] }} · {{ message(check.via) }} · {{ message(check.status) }} ({{ check.count }})
                </span>
              </div>
              <article v-for="(item, index) in row.result.candidates" :key="index" class="candidate">
                <div class="row spread">
                  <strong>{{ sources[item.source] }} · {{ message(item.via) }}</strong>
                  <a v-if="item.link" :href="item.link" target="_blank" rel="noopener noreferrer">{{ zh ? "查看来源" : "View source" }} ↗</a>
                </div>
                <div class="comparison">
                  <span></span><b>{{ zh ? "引文" : "Cited" }}</b><b>{{ zh ? "来源记录" : "Source record" }}</b>
                  <template v-for="field in fields" :key="field">
                    <template v-if="row.result.reference[field] || item[field]">
                      <span :class="item.differences.includes(field) ? 'failure' : 'muted'">{{ message(field) }}{{ item.differences.includes(field) ? ' ≠' : '' }}</span>
                      <span>{{ row.result.reference[field] || '—' }}</span><span>{{ item[field] || '—' }}</span>
                    </template>
                  </template>
                </div>
              </article>
            </template>
            <div v-else class="fields">
              <label v-for="field in fields" :key="field" class="field">{{ message(field) }}
                <input v-model="row.citation[field]" class="input input-sm" :disabled="running || importing" @input="edit(row)" />
              </label>
            </div>
          </div>
        </details>
      </section>
      <div v-if="lastPage > 1" class="row spread">
        <button class="btn btn-outline" :disabled="page === 1" @click="page--">{{ zh ? "上一页" : "Previous" }}</button>
        <span>{{ page }} / {{ lastPage }}</span>
        <button class="btn btn-outline" :disabled="page === lastPage" @click="page++">{{ zh ? "下一页" : "Next" }}</button>
      </div>
    </template>
  </main>
</template>

<style scoped>
.verification { max-width: 920px; margin: 0 auto; padding-block: 36px; overflow-wrap: anywhere; }
.create-card { max-width: 730px; width: 100%; margin: 0 auto; }
.file-picker { position: relative; overflow: hidden; }
.file-picker input { position: absolute; inset: 0; width: 100%; opacity: 0; cursor: pointer; }
.file-picker:focus-within { outline: 2px solid var(--ring); }
.overview { padding: 20px; gap: 12px; }
h2 { font-size: 18px; }
.spread { justify-content: space-between; }
.field, .select { min-width: 0; max-width: 100%; }
progress { width: 100%; height: 6px; accent-color: var(--primary); }
.entries { border: 1px solid var(--border); border-radius: var(--radius-lg); }
.entry + .entry, .candidate { border-top: 1px solid var(--border); }
summary { cursor: pointer; display: grid; grid-template-columns: auto 1fr auto auto; align-items: center; gap: 12px; padding: 16px; }
summary::after { content: "⌄"; color: var(--muted-foreground); }
details[open] summary::after { transform: rotate(180deg); }
.headline { font-weight: 500; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.body { padding: 0 16px 16px; gap: 12px; }
.raw { white-space: pre-wrap; background: var(--muted); padding: 12px; border-radius: var(--radius-md); }
.fields { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; }
.fields .field:first-child { grid-column: 1 / -1; }
.status, .attempt { font-size: 12px; font-weight: 500; border-radius: var(--radius-sm); padding: 3px 8px; background: var(--muted); }
.verified, .identifier_only { color: #166534; background: #dcfce7; }
.metadata_mismatch, .inconclusive { color: #854d0e; background: #fef3c7; }
.identifier_conflict, .suspected_not_found, .error, .parse_failed { color: #991b1b; background: #fee2e2; }
.failure { color: var(--destructive); }
.candidate { padding-top: 12px; }
.candidate a { text-decoration: underline; }
.comparison { display: grid; grid-template-columns: minmax(58px, 14%) 1fr 1fr; gap: 8px; margin-top: 12px; font-size: 13px; }
@media (max-width: 640px) {
  .verification { padding-block: 16px; }
  .fields { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  summary { grid-template-columns: auto 1fr auto; padding: 12px; gap: 8px; }
  summary::after { grid-area: 1 / 3; }
  .status { grid-column: 2; width: fit-content; }
}
</style>
