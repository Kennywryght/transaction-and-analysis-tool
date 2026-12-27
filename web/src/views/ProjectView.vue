<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";

import { api } from "../api";
import RecordingsPanel from "../components/RecordingsPanel.vue";

interface Member { user_id: string | null; email: string; role: string }

const router = useRouter();
const id = String(useRoute().params.id);
const url = `/projects/${id}`;
const project = ref<{ title: string; role: string; archived_at: string | null;
  deleted_at: string | null }>();
const members = ref<Member[]>([]);
const email = ref("");
const role = ref("analyst");
const message = ref("");

async function load(): Promise<void> {
  project.value = await api(url);
  if (project.value?.role === "owner") members.value = await api(`${url}/members`);
}
async function run(action: () => Promise<unknown>): Promise<void> {
  message.value = "";
  try {
    await action();
    await load();
  } catch (error) {
    message.value = error instanceof Error ? error.message : "Something went wrong.";
  }
}
const invite = () => run(async () => {
  await api(`${url}/members`, { email: email.value, role: role.value });
  email.value = "";
});
const remove = (m: Member) => run(() => api(
  m.user_id ? `${url}/members/${m.user_id}` : `${url}/invitations/${m.email}`,
  undefined, "DELETE"));
const changeRole = (m: Member, event: Event) => run(() => api(
  `${url}/members/${m.user_id}`, { role: (event.target as HTMLSelectElement).value }, "PATCH"));
async function destroy(): Promise<void> {
  if (!confirm("Delete this project? You can restore it for 30 days.")) return;
  await run(() => api(url, undefined, "DELETE"));
  await router.push("/");
}
onMounted(() => run(async () => {}));
</script>

<template>
  <section class="card">
    <p role="status" class="error">{{ message }}</p>
    <template v-if="project">
      <div class="row between">
        <h1>{{ project.title }}</h1>
        <span class="badge">{{ project.role }}</span>
      </div>
      <RecordingsPanel v-if="project.role !== 'viewer'" :project-id="id" />
      <p v-else class="panel">Approved reports will appear here.</p>
      <details v-if="project.role === 'owner'">
        <summary>Members ({{ members.length }})</summary>
        <p v-for="m in members" :key="m.email" class="row between">
          <span>{{ m.email }} <span class="badge">{{ m.role }}</span></span>
          <select v-if="m.user_id && m.role !== 'owner'" :value="m.role"
            :aria-label="`Role of ${m.email}`" @change="changeRole(m, $event)">
            <option value="analyst">Analyst</option><option value="viewer">Viewer</option>
          </select>
          <button v-if="m.role !== 'owner'" type="button" class="danger" @click="remove(m)">
            Remove</button>
        </p>
        <form class="row" @submit.prevent="invite">
          <input v-model="email" type="email" required aria-label="Email to invite"
            placeholder="Email to invite">
          <select v-model="role" aria-label="Role">
            <option value="analyst">Analyst</option><option value="viewer">Viewer</option>
          </select>
          <button>Invite</button>
        </form>
      </details>
      <details v-if="project.role === 'owner'">
        <summary>Project settings</summary>
        <p><a :href="`/api/v1${url}/export.zip`">Download project archive (redacted text, all audio)</a></p>
        <p class="row">
          <button v-if="project.archived_at || project.deleted_at" type="button"
            @click="run(() => api(`${url}/restore`, undefined, 'POST'))">Restore</button>
          <button v-else type="button"
            @click="run(() => api(`${url}/archive`, undefined, 'POST'))">Archive</button>
          <button v-if="!project.deleted_at" type="button" class="danger" @click="destroy">
            Delete project</button>
        </p>
      </details>
    </template>
  </section>
</template>
