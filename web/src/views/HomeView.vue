<script setup lang="ts">
import { ref } from "vue";
import { useRouter } from "vue-router";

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
</script>

<template>
  <section class="card">
    <h1>Welcome, {{ auth.user?.name }}</h1>
    <p>{{ auth.user?.email }}</p>
    <p>Projects arrive in the next increment.</p>
    <button @click="signOut">Sign out</button>
    <button @click="signOutOthers">Sign out other sessions</button>
    <p role="status">{{ message }}</p>
  </section>
</template>
