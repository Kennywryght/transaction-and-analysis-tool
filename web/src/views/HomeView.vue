<script setup lang="ts">
import { onMounted, ref } from "vue";

import { api } from "../api";
import { useAuth } from "../stores/auth";

const auth = useAuth();
const message = ref("");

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
    <h1>Your projects</h1>
    <form @submit.prevent="create">
      <label>New project <input v-model="title" required maxlength="200"
        placeholder="e.g. Health access study"></label>
      <button>Create project</button>
    </form>
    <p v-if="!projects.length">No projects yet. Create your first one above.</p>
    <div class="tiles">
      <RouterLink v-for="p in projects" :key="p.id" class="panel tile" :to="`/projects/${p.id}`">
        <h3>{{ p.title }}</h3>
        <span class="badge">{{ p.deleted_at ? "deleted" : p.archived_at ? "archived" : p.role }}
        </span>
        <small>Updated {{ new Date(p.updated_at).toLocaleDateString() }}</small>
      </RouterLink>
    </div>
    <p><button type="button" @click="signOutOthers">Sign out other devices</button>
      <span role="status">{{ message }}</span></p>
  </section>
</template>
