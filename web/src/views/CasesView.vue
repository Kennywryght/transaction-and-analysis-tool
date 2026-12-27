<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useRoute } from "vue-router";

import { api } from "../api";

interface Link { recording_id: string; speaker: string }
interface Case { id?: string; pseudonym: string; attributes: Record<string, string>;
  links: Link[]; text?: string }

const base = `/projects/${String(useRoute().params.id)}`;
const cases = ref<Case[]>([]);
const recordings = ref<{ id: string; title: string }[]>([]);
const message = ref("");
const blank = (): Case => ({ pseudonym: "", attributes: {}, links: [], text: "" });
const added = ref(blank());

async function load(): Promise<void> {
  const found = await api<Case[]>(`${base}/cases`);
  cases.value = found.map((c) => ({ ...c,
    text: Object.entries(c.attributes).map(([k, v]) => `${k}: ${v}`).join("\n") }));
  recordings.value = await api(`${base}/recordings`);
}
async function save(c: Case): Promise<void> {
  message.value = "";
  const attributes = Object.fromEntries((c.text ?? "").split("\n").filter((l) => l.includes(":"))
    .map((l) => [l.slice(0, l.indexOf(":")).trim(), l.slice(l.indexOf(":") + 1).trim()]));
  try {
    await api(c.id ? `${base}/cases/${c.id}` : `${base}/cases`,
      { pseudonym: c.pseudonym, attributes, links: c.links }, c.id ? "PUT" : "POST");
    if (!c.id) added.value = blank();
    await load();
  } catch (error) {
    message.value = error instanceof Error ? error.message : "Something went wrong.";
  }
}
onMounted(() => load().catch((e) => (message.value = e.message)));
</script>

<template>
  <section class="card">
    <h1>Cases and participants</h1>
    <p role="status" class="error">{{ message }}</p>
    <details v-for="(c, i) in [added, ...cases]" :key="c.id ?? 'new'" :open="i === 0">
      <summary>{{ c.id ? c.pseudonym : "Add a case" }}</summary>
      <form @submit.prevent="save(c)">
        <label>Pseudonym (never a real name)
          <input v-model="c.pseudonym" required maxlength="80" placeholder="P01 or FGD-02"></label>
        <label>Attributes, one per line
          <textarea v-model="c.text" placeholder="district: Zomba"></textarea></label>
        <div v-for="(l, n) in c.links" :key="n" class="row">
          <select v-model="l.recording_id" required aria-label="Recording">
            <option v-for="r in recordings" :key="r.id" :value="r.id">{{ r.title }}</option></select>
          <input v-model="l.speaker" aria-label="Speaker" placeholder="Speaker (blank = all)">
          <button type="button" class="danger" @click="c.links.splice(n, 1)">Unlink</button>
        </div>
        <button type="button" @click="c.links.push({ recording_id: '', speaker: '' })">
          Link a recording</button>
        <button>Save case</button>
      </form>
    </details>
  </section>
</template>
