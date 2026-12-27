<script setup lang="ts">
import { onBeforeUnmount, ref } from "vue";

import { api } from "../api";

const props = defineProps<{ recordingId: string }>();
interface Result { provider: string; location: string; status: string | null; error: string | null;
  segments: { id: string; start_ms: number; speaker: string; text: string }[] }

const url = `/recordings/${props.recordingId}`;
const result = ref<Result>();
const player = ref<HTMLAudioElement>();
const message = ref("");
let timer: number | undefined;

async function load(): Promise<void> {
  window.clearTimeout(timer);
  try {
    result.value = await api<Result>(`${url}/transcription`);
    message.value = "";
    if (["queued", "submitted", "processing"].includes(result.value.status ?? "")) {
      timer = window.setTimeout(load, 3000);
    }
  } catch (error) {
    message.value = error instanceof Error ? error.message : "Cannot load the transcript.";
  }
}
async function transcribe(): Promise<void> {
  try {
    await api(`${url}/transcriptions`, undefined, "POST");
    await load();
  } catch (error) {
    message.value = error instanceof Error ? error.message : "Cannot start transcription.";
  }
}
function play(ms: number): void {
  if (!player.value) return;
  player.value.currentTime = ms / 1000;
  void player.value.play();
}
onBeforeUnmount(() => window.clearTimeout(timer));
</script>

<template>
  <audio ref="player" controls preload="none" :src="`/api/v1${url}/playback`"></audio>
  <button type="button" @click="load">Transcript</button>
  <p role="status">{{ message }}</p>
  <template v-if="result">
    <template v-if="!result.status || result.status === 'failed'">
      <p v-if="result.error" class="error">{{ result.error }}</p>
      <p>Provider: {{ result.provider }}. Processed at: {{ result.location }}.
        Check that participants consented to this processing.</p>
      <button type="button" @click="transcribe">Transcribe</button>
    </template>
    <p v-else-if="result.status !== 'completed'">Status: {{ result.status }}…</p>
    <RouterLink v-if="result.status === 'completed'" :to="`/recordings/${recordingId}/transcript`">
      Open editor</RouterLink>
    <p v-for="s in result.segments" :key="s.id">
      <button type="button" @click="play(s.start_ms)">{{ (s.start_ms / 1000).toFixed(0) }} s</button>
      <strong> {{ s.speaker }}:</strong> {{ s.text }}
    </p>
  </template>
</template>
