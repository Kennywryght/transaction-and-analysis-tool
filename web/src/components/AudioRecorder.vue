<script setup lang="ts">
/* FR-028 record with pause and resume; FR-029 keep on the device until uploaded. */
import { onBeforeUnmount, onMounted, ref } from "vue";

import { useAuth } from "../stores/auth";

const props = defineProps<{ projectId: string; consent: boolean }>();
const emit = defineEmits<{ ready: [file: File | undefined] }>();
const LIMIT = 30 * 60;
const prefix = `${useAuth().user?.email}:${props.projectId}:`;
const state = ref<"idle" | "recording" | "paused" | "done">("idle");
const seconds = ref(0);
const preview = ref("");
const error = ref("");
let recorder: MediaRecorder | undefined;
let timer: number | undefined;
let count = 0;

function store<T>(mode: IDBTransactionMode, run: (s: IDBObjectStore) => IDBRequest<T>): Promise<T> {
  return new Promise((resolve, reject) => {
    const open = indexedDB.open("tat-drafts", 1);
    open.onupgradeneeded = () => open.result.createObjectStore("chunks");
    open.onerror = () => reject(open.error);
    open.onsuccess = () => {
      const tx = open.result.transaction("chunks", mode);
      const request = run(tx.objectStore("chunks"));
      tx.oncomplete = () => { open.result.close(); resolve(request.result); };
      tx.onabort = () => { open.result.close(); reject(tx.error); };
    };
  });
}
const range = () => IDBKeyRange.bound(prefix, `${prefix}\uffff`);

async function restore(): Promise<void> {
  const chunks = await store<Blob[]>("readonly", (s) => s.getAll(range()));
  if (!chunks.length) return;
  const type = chunks[0].type;
  const extension = type.includes("mp4") ? "m4a" : type.includes("ogg") ? "ogg" : "webm";
  const keys = await store<IDBValidKey[]>("readonly", (s) => s.getAllKeys(range()));
  const started = Number(String(keys[0]).split(":").at(-2));
  const file = new File(chunks, `recording-${started}.${extension}`,
    { type, lastModified: started }); // stable, so an interrupted upload resumes
  URL.revokeObjectURL(preview.value);
  preview.value = URL.createObjectURL(file);
  state.value = "done";
  emit("ready", file);
}

async function start(): Promise<void> {
  error.value = "";
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const current = new MediaRecorder(stream, { audioBitsPerSecond: 64000 });
    const started = Date.now();
    const writes: Promise<unknown>[] = [];
    count = seconds.value = 0;
    current.ondataavailable = ({ data }) => {
      if (!data.size) return;
      const key = `${prefix}${started}:${String(count++).padStart(6, "0")}`;
      writes.push(store("readwrite", (s) => s.put(data, key)).catch(() => {
        error.value = "This device could not save the recording. Stop and check free space.";
      }));
    };
    current.onstop = async () => {
      window.clearInterval(timer);
      stream.getTracks().forEach((t) => t.stop());
      await Promise.all(writes);
      await restore();
    };
    current.start(1000);
    recorder = current;
    state.value = "recording";
    timer = window.setInterval(() => {
      if (state.value === "recording" && ++seconds.value >= LIMIT) current.stop();
    }, 1000);
  } catch {
    error.value = "Cannot record. Allow microphone access and try again.";
  }
}
function toggle(): void {
  if (state.value === "recording") { recorder?.pause(); state.value = "paused"; }
  else { recorder?.resume(); state.value = "recording"; }
}
async function clear(): Promise<void> {
  await store("readwrite", (s) => s.delete(range()));
  URL.revokeObjectURL(preview.value);
  preview.value = "";
  state.value = "idle";
  emit("ready", undefined);
}
function discard(): void {
  if (confirm("Delete this recording from your device?")) void clear();
}
defineExpose({ clear });
onMounted(() => restore().catch(() => (error.value = "Saved recordings are unavailable.")));
onBeforeUnmount(() => { if (recorder?.state !== "inactive") recorder?.stop(); });
</script>

<template>
  <div>
    <button v-if="state === 'idle'" type="button" :disabled="!consent" @click="start">
      Record in browser</button>
    <small v-if="state === 'idle' && !consent"> Confirm consent below first.</small>
    <template v-if="state === 'recording' || state === 'paused'">
      <span role="status">{{ state }} {{ Math.floor(seconds / 60) }}:{{
        String(seconds % 60).padStart(2, "0") }} / 30:00 </span>
      <button type="button" @click="toggle">{{ state === "paused" ? "Resume" : "Pause" }}</button>
      <button type="button" @click="recorder?.stop()">Stop</button>
    </template>
    <template v-if="state === 'done'">
      <p>Saved on this device, not yet uploaded.</p>
      <audio controls :src="preview"></audio>
      <button type="button" @click="discard">Discard</button>
    </template>
    <p class="error">{{ error }}</p>
  </div>
</template>
