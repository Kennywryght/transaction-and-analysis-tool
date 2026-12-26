<script setup lang="ts">
import { onMounted, ref } from "vue";

const status = ref("Checking the server…");

onMounted(async () => {
  try {
    const response = await fetch("/api/v1/health/ready");
    status.value = response.ok ? "Server is ready." : "Server is up, but a service is unavailable.";
  } catch {
    status.value = "Cannot reach the server. Check that the API is running.";
  }
});
</script>

<template>
  <header>Transcription and Analysis Tool</header>
  <main><p role="status">{{ status }}</p></main>
</template>

<style>
body { margin: 0; background: #f5f8fd; color: #142033; font: 16px Inter, system-ui, sans-serif; }
header { background: #0b1f3a; color: #fff; padding: 16px 24px; }
main { padding: 24px; }
</style>
