<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import { useRoute } from "vue-router";

import { api } from "../api";

interface Theme { id: string; name: string; description: string; code_ids: string[] }
interface Hit { id: string; title: string; recording_id: string; start_ms: number; text?: string;
  quote?: string; code?: string; flagged?: boolean }
interface Memo { id: string; body: string; target_id: string | null; target_type: string }

const base = `/projects/${String(useRoute().params.id)}`;
const themes = ref<Theme[]>([]);
const codes = ref<{ id: string; name: string; deleted_at: string | null }[]>([]);
const memos = ref<Memo[]>([]);
const passages = ref<Record<string, Hit[]>>({});
const results = ref<Hit[]>();
const search = reactive({ q: "", code_id: "", language: "", since: "", until: "" });
const themeName = ref("");
const bars = ref<{ id: string; name: string; colour: string; references: number;
  recordings: number; cases: number }[]>([]);
const coded = ref<Hit[]>([]);
const drill = (id: string) => run(async () => {
  coded.value = await api(`${base}/codes/${id}/passages`);
});
const note = ref("");
const message = ref("");

async function run(action?: () => Promise<unknown>): Promise<void> {
  message.value = "";
  try {
    await action?.();
    bars.value = await api(`${base}/frequency`);
    [themes.value, codes.value, memos.value] = await Promise.all(
      [api<Theme[]>(`${base}/themes`), api<typeof codes.value>(`${base}/codes`),
        api<Memo[]>(`${base}/memos`)]);
  } catch (error) {
    message.value = error instanceof Error ? error.message : "Something went wrong.";
  }
}
const find = () => run(async () => {
  const query = new URLSearchParams(Object.entries(search).filter(([, v]) => v));
  results.value = await api(`${base}/search?${query}`);
});
const create = () => run(async () => {
  await api(`${base}/themes`, { name: themeName.value });
  themeName.value = "";
});
const save = (t: Theme) => run(() => api(`${base}/themes/${t.id}`, t, "PUT"));
const show = (t: Theme) => run(async () => {
  passages.value[t.id] = await api(`${base}/themes/${t.id}/passages`);
});
function remove(path: string): void {
  if (confirm("Delete this permanently?")) void run(() => api(`${base}${path}`, undefined, "DELETE"));
}
const addMemo = (target_type: string, target_id: string | null, body: string) =>
  run(() => api(`${base}/memos`, { target_type, target_id, body }));
function themeMemo(t: Theme): void {
  const body = prompt(`Memo on "${t.name}"`)?.trim();
  if (body) void addMemo("theme", t.id, body);
}
const projectMemo = async () => {
  await addMemo("project", null, note.value);
  if (!message.value) note.value = "";
};
const link = (h: Hit) => ({ path: `/recordings/${h.recording_id}/transcript`,
  query: { t: h.start_ms } });
onMounted(() => run());
</script>

<template>
  <section class="card">
    <h1>Analysis</h1>
    <p role="status" class="error">{{ message }}</p>
    <h2>Search</h2>
    <form @submit.prevent="find">
      <label>Words or phrase <input v-model="search.q" required minlength="2"></label>
      <label>Code <select v-model="search.code_id"><option value="">Any</option>
        <option v-for="c in codes.filter((x) => !x.deleted_at)" :key="c.id" :value="c.id">
          {{ c.name }}</option></select></label>
      <label>Language <input v-model="search.language"></label>
      <label>Recorded from <input v-model="search.since" type="date"></label>
      <label>Recorded to <input v-model="search.until" type="date"></label>
      <button>Search</button>
    </form>
    <p v-if="results && !results.length">No matches.</p>
    <p v-for="h in results" :key="h.id">
      <RouterLink :to="link(h)">{{ h.title }}, {{ Math.floor(h.start_ms / 1000) }} s</RouterLink>:
      {{ h.text }}</p>

    <h2>Code frequency</h2>
    <p v-if="!bars.length">Nothing coded yet.</p>
    <button v-for="b in bars" :key="b.id" type="button" class="bar" @click="drill(b.id)">
      <span>{{ b.name }}: {{ b.references }} passages in {{ b.recordings }} recordings, {{ b.cases }} cases</span>
      <span :style="{ display: 'block', height: '8px', background: b.colour,
        width: `${(100 * b.references) / bars[0].references}%` }"></span>
    </button>
    <p v-for="h in coded" :key="h.id">“{{ h.quote }}”
      <RouterLink :to="link(h)">{{ Math.floor(h.start_ms / 1000) }} s</RouterLink></p>

    <h2>Themes</h2>
    <form @submit.prevent="create">
      <input v-model="themeName" required maxlength="120" aria-label="Theme name"
        placeholder="New theme"><button>Create</button>
    </form>
    <details v-for="t in themes" :key="t.id">
      <summary>{{ t.name }}</summary>
      <label>Name <input v-model="t.name" maxlength="120"></label>
      <label>Description <textarea v-model="t.description"></textarea></label>
      <label v-for="c in codes.filter((x) => !x.deleted_at)" :key="c.id">
        <span><input v-model="t.code_ids" type="checkbox" :value="c.id"> {{ c.name }}</span></label>
      <button type="button" @click="save(t)">Save</button>
      <button type="button" @click="show(t)">Show passages</button>
      <button type="button" @click="themeMemo(t)">Add memo</button>
      <button type="button" @click="remove(`/themes/${t.id}`)">Delete</button>
      <p v-for="m in memos.filter((x) => x.target_id === t.id)" :key="m.id">
        <em>{{ m.body }}</em></p>
      <p v-for="h in passages[t.id]" :key="h.id">
        <strong>{{ h.code }}</strong>: “{{ h.quote }}”
        <RouterLink :to="link(h)">{{ h.title }}</RouterLink>
        <span v-if="h.flagged">⚠ needs review</span></p>
    </details>

    <h2>Project memos</h2>
    <form @submit.prevent="projectMemo">
      <textarea v-model="note" required aria-label="Memo"></textarea><button>Add memo</button>
    </form>
    <p v-for="m in memos.filter((x) => x.target_type === 'project')" :key="m.id">
      {{ m.body }} <button type="button" @click="remove(`/memos/${m.id}`)">Delete</button></p>
  </section>
</template>

<style scoped>
.bar { display: block; width: 100%; text-align: left; margin-bottom: 4px; }
</style>
