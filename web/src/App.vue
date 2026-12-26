<template>
  <header>Transcription and Analysis Tool</header>
  <main><RouterView /></main>
</template>

<style>
body { margin: 0; background: #f5f8fd; color: #142033; font: 16px Inter, system-ui, sans-serif; }
header { background: #0b1f3a; color: #fff; padding: 16px 24px; }
main { padding: 24px 16px; }
.card { max-width: 400px; margin: auto; padding: 24px; background: #fff; display: grid;
  gap: 16px; border: 1px solid #d5ddeb; border-radius: 8px; }
h1 { font-size: 24px; margin: 0; }
label { display: grid; gap: 8px; }
input, button { font: inherit; padding: 8px; border-radius: 8px; }
input { border: 1px solid #4a5a73; }
button { border: 0; background: #1d5fd1; color: #fff; cursor: pointer; }
button:disabled { opacity: 0.6; }
a { color: #1d5fd1; }
nav { display: flex; flex-wrap: wrap; gap: 16px; }
.error { color: #b3261e; }
</style>
