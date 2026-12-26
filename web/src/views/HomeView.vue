<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";

import { api } from "../api";
import { useAuth } from "../stores/auth";

const auth = useAuth();
const router = useRouter();
const message = ref("");

async function signOut(): Promise<void> {
  await auth.end("/auth/logout");
  await router.push("/login");
}
async function signOutOthers(): Promise<void> {
  await auth.end("/auth/sessions/revoke-others");
  message.value = "Other sessions have been signed out.";
}

const projects = ref<{ id: string; title: string; role: string; updated_at: string;
  archived_at: string | null; deleted_at: string | null }[]>([]);
const title = ref("");
const load = async () => (projects.value = await api("/projects"));
onMounted(load);
async function create(): Promise<void> {
  await api("/projects", { title: title.value });
  title.value = "";
  await load();
}
</script>

<template>
  <section class="card">
    <h1>Welcome, {{ auth.user?.name }}</h1>
    <p>{{ auth.user?.email }}</p>
    <h2>Projects</h2>
    <form @submit.prevent="create">
      <input v-model="title" required maxlength="200" aria-label="Project title"
        placeholder="New project title">
      <button>Create</button>
    </form>
    <p v-for="p in projects" :key="p.id">
      <RouterLink :to="`/projects/${p.id}`">{{ p.title }}</RouterLink>
      ({{ p.role }}{{ p.deleted_at ? ", deleted" : p.archived_at ? ", archived" : "" }},
      updated {{ new Date(p.updated_at).toLocaleDateString() }})
    </p>
    <button @click="signOut">Sign out</button>
    <button @click="signOutOthers">Sign out other sessions</button>
    <p role="status">{{ message }}</p>
  </section>
</template>
