<script setup lang="ts">
import { onMounted, ref } from "vue";

import { api } from "../api";

interface Row { id: string; name: string; email: string; disabled: boolean; is_admin: boolean; storage_mb: number;
  storage_limit_mb: number | null; minutes: number; minute_limit: number | null;
  deletion_requested_at: string | null }

const users = ref<Row[]>([]);
const message = ref("");
const load = async () => { users.value = await api("/admin/users"); };
const limit = (v: unknown) => (v === "" || v === null ? null : Number(v));

async function save(u: Row): Promise<void> {
  try {
    await api(`/admin/users/${u.id}`, { disabled: u.disabled, is_admin: u.is_admin,
      storage_limit_mb: limit(u.storage_limit_mb), minute_limit: limit(u.minute_limit) }, "PATCH");
    message.value = `Saved ${u.email}.`;
    await load();
  } catch (error) {
    message.value = error instanceof Error ? error.message : "Something went wrong.";
  }
}
onMounted(() => load().catch((e) => (message.value = e.message)));
</script>

<template>
  <section class="card">
    <h1>Users and limits</h1>
    <p role="status">{{ message }}</p>
    <form v-for="u in users" :key="u.id" @submit.prevent="save(u)">
      <strong>{{ u.email }}</strong>
      <span v-if="u.deletion_requested_at" class="badge">deletion requested</span>
      <label>Storage limit (MB), used {{ u.storage_mb }}
        <input v-model="u.storage_limit_mb" type="number" min="0"></label>
      <label>Minute limit, used {{ u.minutes }}
        <input v-model="u.minute_limit" type="number" min="0"></label>
      <label><span><input v-model="u.is_admin" type="checkbox"> Administrator</span></label>
      <label><span><input v-model="u.disabled" type="checkbox"> Disabled</span></label>
      <button>Save</button>
    </form>
  </section>
</template>
