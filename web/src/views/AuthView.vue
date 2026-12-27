<script setup lang="ts">
import { computed, reactive, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";

import { api } from "../api";
import { useAuth } from "../stores/auth";

const route = useRoute();
const router = useRouter();
const auth = useAuth();
const form = reactive({ name: "", email: "", password: "" });
const message = ref("");
const failed = ref(false);
const busy = ref(false);

const titles: Record<string, string> = {
  login: "Sign in", register: "Create account", forgot: "Reset your password",
  verify: "Verify your email", reset: "Choose a new password",
};
const mode = computed(() => String(route.name));
watch(mode, () => { message.value = ""; form.password = ""; });

async function submit(): Promise<void> {
  busy.value = true;
  failed.value = false;
  message.value = "";
  const token = new URLSearchParams(route.hash.slice(1)).get("token") ?? "";
  try {
    if (mode.value === "login") {
      await auth.login(form.email, form.password);
      await router.push("/");
    } else if (mode.value === "register") {
      await api("/auth/register", form);
      message.value = "If this address is new, a verification link is on its way.";
    } else if (mode.value === "forgot") {
      await api("/auth/password-reset", { email: form.email });
      message.value = "If an account exists, a reset link is on its way.";
    } else if (mode.value === "verify") {
      await api("/auth/verify", { token });
      message.value = "Email verified. You can now sign in.";
    } else {
      await api("/auth/password-reset/confirm", { token, password: form.password });
      message.value = "Password changed. You can now sign in.";
    }
  } catch (error) {
    failed.value = true;
    message.value = error instanceof Error ? error.message : "Something went wrong.";
  } finally {
    busy.value = false;
  }
}
</script>

<template>
  <form class="card auth" @submit.prevent="submit">
    <h1>{{ titles[mode] }}</h1>
    <label v-if="mode === 'register'">Name
      <input v-model="form.name" required maxlength="100" autocomplete="name"></label>
    <label v-if="['login', 'register', 'forgot'].includes(mode)">Email
      <input v-model="form.email" type="email" required autocomplete="email"></label>
    <label v-if="['login', 'register', 'reset'].includes(mode)">Password
      <input v-model="form.password" type="password" required maxlength="128"
        :minlength="mode === 'login' ? undefined : 12"
        :autocomplete="mode === 'login' ? 'current-password' : 'new-password'"></label>
    <small v-if="mode === 'register' || mode === 'reset'">At least 12 characters.</small>
    <button :disabled="busy">{{ busy ? "Please wait…" : titles[mode] }}</button>
    <p role="status" :class="{ error: failed }">{{ message }}</p>
    <nav>
      <RouterLink to="/login">Sign in</RouterLink>
      <RouterLink to="/register">Create account</RouterLink>
      <RouterLink to="/forgot">Forgot password?</RouterLink>
    </nav>
  </form>
</template>
