<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useRoute } from "vue-router";

import { api } from "../api";

interface Code { id: string; name: string; parent_id: string | null; colour: string;
  definition: string; inclusion: string; exclusion: string; example: string;
  deleted_at: string | null; count: number }
interface Passage { id: string; quote: string; title: string; recording_id: string;
  flagged: boolean; start_ms: number }

const base = `/projects/${String(useRoute().params.id)}/codes`;
const codes = ref<Code[]>([]);
const passages = ref<Record<string, Passage[]>>({});
const message = ref("");
const live = () => codes.value.filter((c) => !c.deleted_at);

async function run(path: string, body?: object, method = "POST"): Promise<void> {
  message.value = "";
  try {
    if (path) await api(path, body, method);
    codes.value = await api(base);
  } catch (error) {
    message.value = error instanceof Error ? error.message : "Something went wrong.";
  }
}
function remove(c: Code): void {
  if (confirm(`Delete "${c.name}"? It is used ${c.count} times. You can restore it.`))
    void run(`${base}/${c.id}`, undefined, "DELETE");
}
function merge(c: Code, event: Event): void {
  const into = (event.target as HTMLSelectElement).value;
  if (into) void run(`${base}/${c.id}/merge/${into}`);
}
const open = async (c: Code) => { passages.value[c.id] = await api(`${base}/${c.id}/passages`); };
onMounted(() => run(""));
</script>

<template>
  <section class="card">
    <h1>Codebook</h1>
    <p role="status" class="error">{{ message }}</p>
    <p v-if="!live().length">No codes yet. Select text in a transcript to create one.</p>
    <details v-for="c in live()" :key="c.id">
      <summary :style="{ borderLeft: `8px solid ${c.colour}`, paddingLeft: '8px' }">
        {{ c.name }} ({{ c.count }})</summary>
      <form @submit.prevent="run(`${base}/${c.id}`, c, 'PUT')">
        <label>Name <input v-model="c.name" required maxlength="80"></label>
        <label>Colour <input v-model="c.colour" type="color"></label>
        <label>Parent <select v-model="c.parent_id"><option :value="null">None</option>
          <option v-for="o in live().filter((x) => x.id !== c.id)" :key="o.id" :value="o.id">
            {{ o.name }}</option></select></label>
        <label>Definition <textarea v-model="c.definition"></textarea></label>
        <label>Include when <textarea v-model="c.inclusion"></textarea></label>
        <label>Exclude when <textarea v-model="c.exclusion"></textarea></label>
        <label>Example <textarea v-model="c.example"></textarea></label>
        <button>Save</button>
      </form>
      <label>Merge into <select @change="merge(c, $event)"><option value="">Choose</option>
        <option v-for="o in live().filter((x) => x.id !== c.id)" :key="o.id" :value="o.id">
          {{ o.name }}</option></select></label>
      <button type="button" @click="open(c)">Show passages</button>
      <button type="button" @click="remove(c)">Delete</button>
      <p v-for="p in passages[c.id]" :key="p.id">
        “{{ p.quote }}” <RouterLink :to="{ path: `/recordings/${p.recording_id}/transcript`, query: { t: p.start_ms } }">
          {{ p.title }}</RouterLink> <span v-if="p.flagged">⚠ needs review</span></p>
    </details>
    <p v-for="c in codes.filter((x) => x.deleted_at)" :key="c.id">
      {{ c.name }} (deleted or merged)
      <button type="button" @click="run(`${base}/${c.id}/restore`)">Restore</button></p>
  </section>
</template>
