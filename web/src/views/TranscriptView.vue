<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";

import { api } from "../api";
import SegmentCodes from "../components/SegmentCodes.vue";
import RedactionPanel from "../components/RedactionPanel.vue";

interface Segment { id: string; start_ms: number; end_ms: number; speaker: string; text: string;
  version: number; state?: "unsaved" | "saving" | "failed"; timer?: number;
  history?: { speaker: string; text: string; changed_at: string }[] }
interface Result { transcript_id: string; review_status: string; segments: Segment[] }

const router = useRouter();
const route = useRoute();
const url = `/recordings/${String(route.params.id)}`;
const data = ref<Result>();
const player = ref<HTMLAudioElement>();
const now = ref(0);
const speed = ref(1);
const message = ref("");
let cursor = 0;
function jump(): void { // open at the linked passage (FR-071)
  const ms = Number(route.query.t);
  if (route.query.t !== undefined && player.value) player.value.currentTime = ms / 1000;
}
async function scrollCurrent(): Promise<void> {
  if (route.query.t === undefined) return;
  now.value = (player.value?.currentTime ?? 0) * 1000;
  await nextTick();
  document.querySelector("article.current")?.scrollIntoView({ block: "center" });
}
let selection = { id: "", start: 0, end: 0 };
const codeName = ref("");
interface Coding { project_id: string; codes: { id: string; name: string; colour: string;
  deleted_at: string | null }[];
  references: { id: string; segment_id: string; code_id: string; quote: string;
    flagged: boolean }[] }
const coding = ref<Coding>();

const base = () => `/transcripts/${data.value?.transcript_id}`;
const unsaved = () => data.value?.segments.some((s) => s.state);
const loadCoding = async () => {
  coding.value = await api<Coding>(`${base()}/references`);
};
const load = async () => {
  data.value = await api<Result>(`${url}/transcription`);
  await loadCoding();
};
function select(s: Segment, event: Event): void {
  const box = event.target as HTMLTextAreaElement;
  const chars = (i: number) => [...box.value.slice(0, i)].length; // match server offsets
  cursor = box.selectionStart;
  selection = { id: s.id, start: chars(box.selectionStart), end: chars(box.selectionEnd) };
}
async function apply(s: Segment): Promise<void> {
  const name = codeName.value.trim();
  if (s.state || selection.id !== s.id || selection.start === selection.end || !name) {
    message.value = "Type a code name, select saved text in the segment, then choose Code.";
    return;
  }
  try {
    const found = coding.value?.codes.find(
      (c) => !c.deleted_at && c.name.toLowerCase() === name.toLowerCase());
    const code = found ?? await api<{ id: string }>(
      `/projects/${coding.value?.project_id}/codes`, { name });
    await api("/coding-references", { transcript_id: data.value?.transcript_id,
      segment_id: s.id, code_id: code.id, start: selection.start, end: selection.end });
    message.value = "";
    await loadCoding();
  } catch (error) { fail(error); }
}
async function uncode(id: string): Promise<void> {
  try {
    await api(`/coding-references/${id}`, undefined, "DELETE");
    await loadCoding();
  } catch (error) { fail(error); }
}
const fail = (error: unknown) => {
  message.value = error instanceof Error ? error.message : "Something went wrong.";
};

function changed(s: Segment): void {
  if (s.state !== "saving") s.state = "unsaved";
  window.clearTimeout(s.timer);
  s.timer = window.setTimeout(() => save(s), 1000);
}
async function save(s: Segment): Promise<void> {
  if (s.state === "saving") return changed(s);
  const sent = { text: s.text, speaker: s.speaker, version: s.version };
  if (!sent.speaker.trim()) return;
  s.state = "saving";
  try {
    s.version = (await api<{ version: number }>(`${base()}/segments/${s.id}`, sent, "PATCH")).version;
    const same = s.text === sent.text && s.speaker === sent.speaker;
    s.state = same ? undefined : "unsaved";
    if (!same) changed(s);
    message.value = "";
    await loadCoding();
  } catch (error) {
    s.state = "failed";
    fail(error);
  }
}
/** Structural actions run only when every edit is saved. */
async function act(path: string, body: object, method = "POST"): Promise<void> {
  if (unsaved()) { message.value = "Wait until your changes are saved."; return; }
  try {
    await api(`${base()}${path}`, body, method);
    message.value = "";
    await load();
  } catch (error) { fail(error); }
}
function rename(old: string): void {
  const name = prompt(`Rename every "${old}" to:`, old)?.trim();
  if (name && name !== old) void act("/speakers", { old, new: name });
}
function merge(s: Segment, index: number): void {
  const next = data.value?.segments[index + 1];
  if (next) void act(`/segments/${s.id}/merge-next`,
    { version: s.version, next_version: next.version });
}
async function history(s: Segment): Promise<void> {
  s.history = await api(`${base()}/segments/${s.id}/history`);
}
function seek(ms: number): void {
  if (player.value) { player.value.currentTime = ms / 1000; void player.value.play(); }
}
function skip(seconds: number): void {
  if (player.value) player.value.currentTime += seconds;
}
function keys(event: KeyboardEvent): void {
  if (!event.altKey || !player.value) return;
  if (event.code === "KeyP") {
    if (player.value.paused) void player.value.play();
    else player.value.pause();
  } else if (event.code === "ArrowLeft") skip(-5);
  else return;
  event.preventDefault();
}
const warn = (event: BeforeUnloadEvent) => { if (unsaved()) event.preventDefault(); };
const stopGuard = router.beforeEach(() => !unsaved() || confirm("Leave without saving changes?"));

onMounted(() => {
  window.addEventListener("keydown", keys);
  window.addEventListener("beforeunload", warn);
  load().catch(fail);
});
onBeforeUnmount(() => {
  window.removeEventListener("keydown", keys);
  window.removeEventListener("beforeunload", warn);
  stopGuard();
});
</script>

<template>
  <section class="editor">
    <button type="button" @click="router.back()">← Back</button>
    <div class="player">
      <audio ref="player" controls :src="`/api/v1${url}/playback`"
        @loadedmetadata="jump" @seeked="scrollCurrent"
        @timeupdate="now = (player?.currentTime ?? 0) * 1000"></audio>
      <button type="button" @click="skip(-5)">Back 5 s</button>
      <label>Speed
        <select v-model.number="speed" @change="player && (player.playbackRate = speed)">
          <option v-for="x in [0.5, 0.75, 1, 1.25, 1.5, 2]" :key="x" :value="x">{{ x }}x</option>
        </select></label>
      <small>Alt+P play or pause, Alt+← back 5 seconds</small>
    </div>
    <p role="status" class="error">{{ message }}</p>
    <label>Code name <input v-model="codeName" list="codes" maxlength="80"
      placeholder="New or existing code"></label>
    <datalist id="codes">
      <option v-for="c in coding?.codes.filter((x) => !x.deleted_at)" :key="c.id" :value="c.name" />
    </datalist>
    <RouterLink v-if="coding" :to="`/projects/${coding.project_id}/codebook`">Codebook</RouterLink>
    <RedactionPanel v-if="data?.transcript_id" :transcript-id="data.transcript_id" />
    <label v-if="data">Review status
      <select :value="data.review_status"
        @change="act('/status', { status: ($event.target as HTMLSelectElement).value }, 'PUT')">
        <option value="draft">Draft</option><option value="in_review">In review</option>
        <option value="reviewed">Reviewed</option>
      </select></label>
    <article v-for="(s, i) in data?.segments" :key="s.id"
      :class="{ current: now >= s.start_ms && now < s.end_ms }">
      <div class="row">
      <button type="button" @click="seek(s.start_ms)">▶ {{ Math.floor(s.start_ms / 1000) }} s</button>
      <input v-model="s.speaker" aria-label="Speaker" maxlength="100" @input="changed(s)">
      <small> {{ s.state ?? "saved" }}</small>
      </div>
      <textarea v-model="s.text" rows="3" aria-label="Transcript text" @input="changed(s)"
        @blur="select(s, $event)"></textarea>
      <div class="row">
      <button type="button" @click="apply(s)">Code selection</button>
      <button v-if="s.state === 'failed'" type="button" @click="save(s)">Retry save</button>
      <button type="button" @click="act(`/segments/${s.id}/split`,
        { offset: cursor, version: s.version })">Split at cursor</button>
      <button type="button" @click="merge(s, i)">Merge with next</button>
      <button type="button" @click="rename(s.speaker)">Rename speaker everywhere</button>
      <button type="button" @click="history(s)">History</button>
      </div>
      <aside>
      <SegmentCodes :references="coding?.references.filter((r) => r.segment_id === s.id) ?? []"
        :codes="coding?.codes ?? []" @remove="uncode" />
      </aside>
      <p v-for="v in s.history" :key="v.changed_at">
        <small>{{ new Date(v.changed_at).toLocaleString() }}, {{ v.speaker }}: {{ v.text }}</small>
      </p>
    </article>
  </section>
</template>

<style scoped>
.editor { max-width: 1100px; margin: auto; display: grid; gap: 8px; }
.player { position: sticky; top: 0; z-index: 1; background: var(--surface); padding: 12px 16px;
  border: 1px solid var(--line); border-radius: 8px; display: flex; flex-wrap: wrap; gap: 8px;
  align-items: center; }
.player audio { flex: 1 1 280px; }
article { display: grid; grid-template-columns: minmax(0, 1fr) 280px; gap: 8px 16px;
  background: var(--surface); border: 1px solid var(--line); border-left: 4px solid transparent;
  border-radius: 8px; padding: 16px; }
article > * { grid-column: 1; }
article > aside { grid-column: 2; grid-row: 1 / span 4; font-size: 14px;
  border-left: 1px solid var(--line); padding-left: 16px; }
article.current { border-left-color: var(--teal); background: #eef8f7; }
textarea { width: 100%; font-size: 17px; line-height: 1.6; }
@media (max-width: 1023px) {
  article { grid-template-columns: minmax(0, 1fr); }
  article > aside { grid-column: 1; grid-row: auto; border-left: 0; padding-left: 0; }
}
</style>
