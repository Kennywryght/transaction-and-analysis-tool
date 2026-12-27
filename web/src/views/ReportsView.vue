<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useRoute } from "vue-router";

import { api } from "../api";

interface Section { heading: string; text: string; quotes: string[] }
interface Quote { reference_id: string; problem: boolean; text: string; speaker?: string;
  source?: string; start_ms?: number; recording_id?: string }
interface Report { role: string; version: number; title: string; sections: Section[];
  approved_at: string | null;
  content: { title: string; sections: (Omit<Section, "quotes"> & { quotes: Quote[] })[] } }
interface Summary { id: string; title: string; approved_at: string | null }

const project = `/projects/${String(useRoute().params.id)}`;
const reports = ref<Summary[]>([]);
const report = ref<Report>();
const themes = ref<{ id: string; name: string }[]>([]);
const current = ref("");
const title = ref("");
const role = ref("");
const dirty = ref(false);
const message = ref("");
const url = () => `${project}/reports/${current.value}`;

async function run(action: () => Promise<unknown>): Promise<void> {
  message.value = "";
  try {
    await action();
  } catch (error) {
    message.value = error instanceof Error ? error.message : "Something went wrong.";
  }
}
async function load(): Promise<void> {
  reports.value = await api(`${project}/reports`);
  if (current.value) report.value = await api(url());
  dirty.value = false;
}
function open(id: string): void {
  if (dirty.value && !confirm("Discard unsaved changes?")) return;
  current.value = id;
  void run(load);
}
const create = () => run(async () => {
  current.value = (await api<Summary>(`${project}/reports`, { title: title.value })).id;
  title.value = "";
  await load();
});
const save = () => run(async () => {
  const r = report.value;
  await api(url(), { title: r?.title, version: r?.version, sections: r?.sections }, "PUT");
  await load();
});
const approve = () => run(async () => {
  await api(`${url()}/approve`, undefined, "POST");
  await load();
});
function addTheme(s: Section, event: Event): void {
  const select = event.target as HTMLSelectElement;
  const id = select.value;
  select.value = "";
  if (id) void run(async () => {
    const found = await api<{ id: string }[]>(`${project}/themes/${id}/passages`);
    s.quotes = [...new Set([...s.quotes, ...found.map((p) => p.id)])];
    await save();
  });
}
function move(index: number): void {
  const list = report.value?.sections;
  if (list && index > 0) list.splice(index - 1, 2, list[index], list[index - 1]);
  dirty.value = true;
}
onMounted(() => run(async () => {
  role.value = (await api<{ role: string }>(project)).role;
  if (role.value !== "viewer") themes.value = await api(`${project}/themes`);
  await load();
}));
</script>

<template>
  <section class="card">
    <h1>Reports</h1>
    <p role="status" class="error">{{ message }}</p>
    <form v-if="role && role !== 'viewer'" @submit.prevent="create">
      <label>New report <input v-model="title" required maxlength="200"></label>
      <button>Create from template</button>
    </form>
    <p v-if="!reports.length">{{ role === "viewer" ? "No approved reports yet." : "No reports yet." }}</p>
    <p class="row"><button v-for="r in reports" :key="r.id" type="button" @click="open(r.id)">
      {{ r.title }}{{ r.approved_at ? " ✓ approved" : "" }}</button></p>

    <template v-if="report && report.role !== 'viewer'">
      <div class="panel" @input="dirty = true">
        <label>Title <input v-model="report.title" maxlength="200"></label>
        <div v-for="(s, i) in report.sections" :key="i">
          <h3><input v-model="s.heading" aria-label="Section heading" maxlength="200"></h3>
          <textarea v-model="s.text" aria-label="Narrative" style="width: 100%"></textarea>
          <p v-for="id in s.quotes" :key="id" class="row">
            <small>{{ report.content.sections.flatMap((x) => x.quotes)
              .find((q) => q.reference_id === id)?.text }}</small>
            <button type="button" class="danger"
              @click="s.quotes = s.quotes.filter((q) => q !== id); dirty = true">Remove</button></p>
          <select aria-label="Add quotations from a theme" @change="addTheme(s, $event)">
            <option value="">Add quotations from theme…</option>
            <option v-for="t in themes" :key="t.id" :value="t.id">{{ t.name }}</option>
          </select>
          <button type="button" @click="move(i)">Move up</button>
        </div>
      </div>
      <div class="row">
        <button type="button" @click="save">{{ dirty ? "Save changes" : "Saved" }}</button>
        <button v-if="report.role === 'owner'" type="button" :disabled="dirty" @click="approve">
          Approve for viewers</button>
        <a v-if="!dirty" :href="`/api/v1${url()}/export.docx`">Download DOCX</a>
        <a v-if="!dirty" :href="`/api/v1${url()}/export.pdf`">Download PDF</a>
      </div>
      <h2>Preview (redacted)</h2>
    </template>
    <article v-if="report" class="panel">
      <h2>{{ report.content.title }}</h2>
      <div v-for="(s, i) in report.content.sections" :key="i">
        <h3>{{ s.heading }}</h3>
        <p style="white-space: pre-wrap">{{ s.text }}</p>
        <blockquote v-for="q in s.quotes" :key="q.reference_id">
          “{{ q.text }}” <small v-if="!q.problem">{{ q.speaker }},
            <RouterLink v-if="report.role !== 'viewer'"
              :to="{ path: `/recordings/${q.recording_id}/transcript`, query: { t: q.start_ms } }">
              {{ q.source }}</RouterLink><template v-else>{{ q.source }}</template>,
            {{ Math.floor((q.start_ms ?? 0) / 1000) }} s</small></blockquote>
      </div>
    </article>
  </section>
</template>
