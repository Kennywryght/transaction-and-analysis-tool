import { createRouter, createWebHistory } from "vue-router";

import { useAuth } from "./stores/auth";
import AuthView from "./views/AuthView.vue";
import HomeView from "./views/HomeView.vue";
import ProjectView from "./views/ProjectView.vue";

const form = (name: string) => ({ path: `/${name}`, name, component: AuthView });

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", name: "home", component: HomeView, meta: { private: true } },
    { path: "/projects/:id", component: ProjectView, meta: { private: true } },
    ...["login", "register", "forgot", "verify", "reset"].map(form),
    { path: "/:rest(.*)", redirect: "/" },
  ],
});

router.beforeEach(async (to) => {
  const auth = useAuth();
  if (!to.meta.private) return true;
  if (!auth.user) await auth.load();
  return auth.user ? true : { name: "login" };
});
