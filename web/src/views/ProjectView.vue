<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";

import { api } from "../api";

interface Member { user_id: string | null; email: string; role: string }

const router = useRouter();
const url = `/projects/${useRoute().params.id}`;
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
async function destroy(): Promise<void> {
  if (!confirm("Delete this project? You can restore it for 30 days.")) return;
  await run(() => api(url, undefined, "DELETE"));
  await router.push("/");
}
onMounted(() => run(async () => {}));
</script>

<template>
  <section class="card">
    <RouterLink to="/">← Projects</RouterLink>
    <p role="status" class="error">{{ message }}</p>
    <template v-if="project">
      <h1>{{ project.title }}</h1>
      <p>Your role: {{ project.role }}</p>
      <template v-if="project.role === 'owner'">
        <h2>Members</h2>
        <p v-for="m in members" :key="m.email">
          {{ m.email }} ({{ m.role }})
          <button v-if="m.role !== 'owner'" @click="remove(m)">Remove</button>
        </p>
        <form @submit.prevent="invite">
          <input v-model="email" type="email" required aria-label="Email to invite">
          <select v-model="role" aria-label="Role">
            <option value="analyst">Analyst</option><option value="viewer">Viewer</option>
          </select>
          <button>Invite</button>
        </form>
        <button v-if="project.archived_at || project.deleted_at"
          @click="run(() => api(`${url}/restore`, undefined, 'POST'))">Restore</button>
        <button v-else @click="run(() => api(`${url}/archive`, undefined, 'POST'))">Archive</button>
        <button v-if="!project.deleted_at" @click="destroy">Delete</button>
      </template>
    </template>
  </section>
</template>
