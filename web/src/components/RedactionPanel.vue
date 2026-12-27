<script setup lang="ts">
import { onMounted, ref } from "vue";

import { api, ApiError } from "../api";

const props = defineProps<{ transcriptId: string }>();
const base = `/transcripts/${props.transcriptId}`;
const original = ref("");
const replacement = ref("");
const records = ref<{ id: string; original: string; replacement: string }[]>([]);
const preview = ref<{ start_ms: number; speaker: string; text: string }[]>();
const message = ref("");

async function run(action: () => Promise<unknown>): Promise<void> {
  message.value = "";
  try {
    await action();
  } catch (error) {
    message.value = error instanceof Error ? error.message : "Something went wrong.";
  }
}
async function load(): Promise<void> {
  try {
    records.value = await api(`${base}/redactions`);
  } catch (error) {
    if (!(error instanceof ApiError && error.status === 403)) throw error;
  }
}
const add = () => run(async () => {
  await api(`${base}/redactions`, { original: original.value, replacement: replacement.value });
  original.value = replacement.value = "";
  preview.value = undefined;
  await load();
});
const remove = (id: string) => run(async () => {
  await api(`${base}/redactions/${id}`, undefined, "DELETE");
  preview.value = undefined;
  await load();
});
const show = () => run(async () => { preview.value = await api(`${base}/redacted`); });
onMounted(() => run(load));
</script>

<template>
  <details>
    <summary>Redaction and export</summary>
    <p>Replacements apply to every transcript in this project. The text you edit stays unchanged.</p>
    <form @submit.prevent="add">
      <input v-model="original" required minlength="2" maxlength="100" placeholder="Name or place"
        aria-label="Name or place to hide">
      <input v-model="replacement" required maxlength="100" placeholder="Replace with, e.g. P01"
        aria-label="Replacement">
      <button>Add</button>
    </form>
    <p v-for="r in records" :key="r.id">
      {{ r.original }} → {{ r.replacement }}
      <button type="button" @click="remove(r.id)">Remove</button>
    </p>
    <button type="button" @click="show">Preview redacted text</button>
    <a :href="`/api/v1${base}/export.txt`">Download redacted TXT</a>
    <p role="status" class="error">{{ message }}</p>
    <p v-for="s in preview" :key="s.start_ms"><strong>{{ s.speaker }}:</strong> {{ s.text }}</p>
  </details>
</template>
