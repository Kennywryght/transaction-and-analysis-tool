<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import { useRouter } from "vue-router";

import { api } from "../api";
import { useAuth } from "../stores/auth";

const auth = useAuth();
const router = useRouter();
const form = reactive({ name: auth.user?.name ?? "", language: auth.user?.language ?? "en",
  timezone: auth.user?.timezone ?? "Africa/Blantyre" });
const usage = ref<{ storage_mb: number; storage_limit_mb: number | null; minutes: number;
  minute_limit: number | null }>();
const password = ref("");
const message = ref("");

async function run(action: () => Promise<unknown>): Promise<void> {
  message.value = "";
  try {
    await action();
  } catch (error) {
    message.value = error instanceof Error ? error.message : "Something went wrong.";
  }
}
const save = () => run(async () => {
  await api("/account", form, "PATCH");
  await auth.load();
  message.value = "Saved.";
});
const destroy = () => run(async () => {
  if (!confirm("Delete your account and the projects you own?")) return;
  await api("/account/delete", { password: password.value });
  auth.user = null;
  await router.push("/login");
});
onMounted(() => run(async () => { usage.value = await api("/account/usage"); }));
</script>

<template>
  <section class="card">
    <h1>Your account</h1>
    <p role="status">{{ message }}</p>
    <p v-if="usage" class="panel">
      Storage: {{ usage.storage_mb }} MB of {{ usage.storage_limit_mb ?? "unlimited" }}.
      Transcription: {{ usage.minutes }} minutes of {{ usage.minute_limit ?? "unlimited" }}.</p>
    <form @submit.prevent="save">
      <label>Name <input v-model="form.name" required maxlength="100"></label>
      <label>Preferred language <select v-model="form.language">
        <option value="en">English</option><option value="ny">Chichewa</option></select></label>
      <label>Time zone <input v-model="form.timezone" required></label>
      <button>Save</button>
    </form>
    <details>
      <summary>Delete account</summary>
      <p>You lose access immediately. Projects you own are removed from other members and can be
        recovered for 30 days. Ask an administrator within that time to restore your account.</p>
      <form @submit.prevent="destroy">
        <label>Your password <input v-model="password" type="password" required></label>
        <button>Delete my account</button>
      </form>
    </details>
  </section>
</template>
