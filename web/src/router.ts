import { createRouter, createWebHistory } from "vue-router";

import { useAuth } from "./stores/auth";
import AuthView from "./views/AuthView.vue";
import TranscriptView from "./views/TranscriptView.vue";
import CodebookView from "./views/CodebookView.vue";
import AnalysisView from "./views/AnalysisView.vue";
import ReportsView from "./views/ReportsView.vue";
import CasesView from "./views/CasesView.vue";
import AccountView from "./views/AccountView.vue";
import AdminView from "./views/AdminView.vue";
import HomeView from "./views/HomeView.vue";
import ProjectView from "./views/ProjectView.vue";

const form = (name: string) => ({ path: `/${name}`, name, component: AuthView });

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", name: "home", component: HomeView, meta: { private: true } },
    { path: "/projects/:id", component: ProjectView, meta: { private: true } },
    { path: "/recordings/:id/transcript", component: TranscriptView, meta: { private: true } },
    { path: "/projects/:id/codebook", component: CodebookView, meta: { private: true } },
    { path: "/projects/:id/analysis", component: AnalysisView, meta: { private: true } },
    { path: "/projects/:id/reports", component: ReportsView, meta: { private: true } },
    { path: "/projects/:id/cases", component: CasesView, meta: { private: true } },
    { path: "/account", component: AccountView, meta: { private: true } },
    { path: "/admin", component: AdminView, meta: { private: true } },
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
