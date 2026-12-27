<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";

import { api } from "../api";
import { upload } from "../upload";
import TranscriptPanel from "./TranscriptPanel.vue";
import AudioRecorder from "./AudioRecorder.vue";

const props = defineProps<{ projectId: string }>();
const recordings = ref<{ id: string; title: string }[]>([]);
const form = reactive({ title: "", recorded_on: "", location: "", language: "Chichewa",
  speakers: 2, consent: false });
const tags = ref("");
const file = ref<File>();
const percent = ref<number>();
const message = ref("");
const recorder = ref<InstanceType<typeof AudioRecorder>>();
const recorded = ref(false);

function useRecording(audio: File | undefined): void {
  file.value = audio;
  recorded.value = !!audio;
  if (audio) {
    form.title ||= "New recording";
    form.recorded_on ||= new Date(audio.lastModified).toISOString().slice(0, 10);
  }
}

const load = async () => {
  recordings.value = await api(`/projects/${props.projectId}/recordings`);
};
function choose(event: Event): void {
  file.value = (event.target as HTMLInputElement).files?.[0];
  form.title ||= file.value?.name ?? "";
}
async function submit(): Promise<void> {
  if (!file.value) return;
  message.value = "";
  percent.value = 0;
  try {
    const list = tags.value.split(",").map((t) => t.trim()).filter(Boolean);
    const duplicate = await upload(props.projectId, file.value, { ...form, tags: list },
      (p) => (percent.value = p));
    message.value = duplicate ? "Uploaded. This audio is already in the project." : "Uploaded.";
    form.consent = false;
    if (recorded.value) await recorder.value?.clear();
    await load();
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Upload failed.";
    message.value = `${reason} Choose the same file and upload again to resume.`;
  } finally {
    percent.value = undefined;
  }
}
onMounted(load);
</script>

<template>
  <h2>Recordings</h2>
  <details :open="recorded || !recordings.length">
  <summary>Add a recording</summary>
  <form class="upload" @submit.prevent="submit">
    <AudioRecorder ref="recorder" :project-id="projectId" :consent="form.consent"
      @ready="useRecording" />
    <label v-if="!recorded">Audio file <input type="file" accept="audio/*,.m4a,.webm" required @change="choose"></label>
    <label>Title <input v-model="form.title" required maxlength="200"></label>
    <label>Date recorded <input v-model="form.recorded_on" type="date" required></label>
    <label>Location (optional) <input v-model="form.location" maxlength="200"></label>
    <label>Language <input v-model="form.language" required maxlength="50"></label>
    <label>Speakers <input v-model.number="form.speakers" type="number" min="1" max="20" required></label>
    <label>Tags, separated by commas <input v-model="tags"></label>
    <label><span><input v-model="form.consent" type="checkbox" required>
      I confirm that each participant was told what this recording will be used for, agreed to be
      recorded, and was told that it will be processed by an external transcription service that may
      be outside Malawi. I hold a record of that consent.</span></label>
    <button :disabled="percent !== undefined">Upload</button>
    <progress v-if="percent !== undefined" :value="percent" max="100"></progress>
    <p role="status">{{ message }}</p>
  </form>
  </details>
  <p v-if="!recordings.length">No recordings yet.</p>
  <div v-for="r in recordings" :key="r.id" class="panel">
    <h3>{{ r.title }}</h3>
    <TranscriptPanel :recording-id="r.id" />
  </div>

</template>

<style scoped>
.upload { display: grid; gap: 12px; margin-top: 12px; }
</style>
