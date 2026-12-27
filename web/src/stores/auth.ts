import { defineStore } from "pinia";
import { ref } from "vue";

import { api } from "../api";

export interface User {
  name: string;
  email: string;
  language: string;
  timezone: string;
  is_admin: boolean;
}

export const useAuth = defineStore("auth", () => {
  const user = ref<User | null>(null);

  async function load(): Promise<void> {
    user.value = await api<User>("/auth/me").catch(() => null);
  }
  async function login(email: string, password: string): Promise<void> {
    await api("/auth/login", { email, password });
    await load();
  }
  async function end(path: "/auth/logout" | "/auth/sessions/revoke-others"): Promise<void> {
    await api(path, undefined, "POST");
    if (path === "/auth/logout") user.value = null;
  }
  return { user, load, login, end };
});
