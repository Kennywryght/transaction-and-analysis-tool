<script setup lang="ts">
defineProps<{ references: { id: string; code_id: string; quote: string; flagged: boolean }[];
  codes: { id: string; name: string; colour: string }[] }>();
defineEmits<{ remove: [id: string] }>();
</script>

<template>
  <p v-for="r in references" :key="r.id"
    :style="{ borderLeft: `6px solid ${codes.find((c) => c.id === r.code_id)?.colour}`,
      paddingLeft: '8px' }">
    <strong>{{ codes.find((c) => c.id === r.code_id)?.name }}</strong>: “{{ r.quote }}”
    <span v-if="r.flagged">⚠ needs review: remove and code again</span>
    <button type="button" @click="$emit('remove', r.id)">Remove</button>
  </p>
</template>
