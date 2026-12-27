<script setup lang="ts">
import { computed } from "vue";
import { useRoute, useRouter } from "vue-router";

import { useAuth } from "./stores/auth";

const route = useRoute();
const router = useRouter();
const auth = useAuth();
const inside = computed(() => !!route.meta.private && !!auth.user);
const project = computed(() =>
  route.path.startsWith("/projects/") ? String(route.params.id) : "");

async function signOut(): Promise<void> {
  await auth.end("/auth/logout");
  await router.push("/login");
}
</script>

<template>
  <header class="top">
    <RouterLink to="/">Transcription and Analysis Tool</RouterLink>
    <span v-if="inside">{{ auth.user?.name }}
      <button type="button" @click="signOut">Sign out</button></span>
  </header>
  <div :class="{ shell: inside }">
    <nav v-if="inside" class="side" aria-label="Main">
      <RouterLink to="/">Projects</RouterLink>
      <RouterLink to="/account">Account</RouterLink>
      <RouterLink v-if="auth.user?.is_admin" to="/admin">Users</RouterLink>
      <template v-if="project">
        <RouterLink :to="`/projects/${project}`">Overview</RouterLink>
        <RouterLink :to="`/projects/${project}/codebook`">Codebook</RouterLink>
        <RouterLink :to="`/projects/${project}/cases`">Cases</RouterLink>
        <RouterLink :to="`/projects/${project}/analysis`">Search and themes</RouterLink>
        <RouterLink :to="`/projects/${project}/reports`">Reports</RouterLink>
      </template>
    </nav>
    <main><RouterView :key="route.path" /></main>
  </div>
</template>

<style>
.top { background: var(--navy); color: #fff; padding: 12px 24px; display: flex;
  justify-content: space-between; align-items: center; gap: 16px; min-height: 64px; }
.top a { color: #fff; font-weight: 600; text-decoration: none; }
.top button { margin: 0 0 0 12px; }
.shell { display: grid; grid-template-columns: 224px minmax(0, 1fr); }
.side { flex-direction: column; flex-wrap: nowrap; gap: 4px; padding: 16px;
  border-right: 1px solid var(--line); background: var(--surface);
  min-height: calc(100vh - 64px); }
.side a { padding: 8px 12px; border-radius: 8px; text-decoration: none; color: var(--ink); }
.side a.router-link-exact-active { background: #e3ecfb; color: var(--blue); font-weight: 600; }
main { padding: 24px 16px; }
@media (max-width: 1023px) {
  .shell { display: block; }
  .side { flex-direction: row; flex-wrap: wrap; min-height: 0; border-right: 0;
    border-bottom: 1px solid var(--line); }
}
</style>
