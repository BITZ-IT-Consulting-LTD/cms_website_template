<template>
  <section class="stat-card" :aria-labelledby="titleId">
    <h3 :id="titleId" class="text-lg font-black text-secondary">{{ title }}</h3>
    <p class="text-xs text-black/60 font-semibold mt-0.5">{{ subtitle }}</p>
    <p v-if="seriesLabel" class="flex items-center gap-2 text-xs font-bold text-secondary mt-3">
      <span class="w-2.5 h-2.5 rounded-sm bg-primary" aria-hidden="true"></span>{{ seriesLabel }}
    </p>

    <!-- First load -->
    <div v-if="loading" class="mt-5 space-y-4 animate-pulse" aria-hidden="true">
      <div v-for="n in 5" :key="n" class="space-y-2">
        <div class="h-3 w-24 rounded bg-gray-200"></div>
        <div class="h-3 rounded bg-gray-200" :style="{ width: `${95 - n * 14}%` }"></div>
      </div>
    </div>

    <p v-else-if="!total" class="mt-6 py-10 text-center text-sm font-semibold text-black/60">
      {{ emptyText }}
    </p>

    <!-- Every bar carries its own figure, so the list is also the data table. -->
    <ul v-else class="mt-5 space-y-3.5">
      <li v-for="row in rows" :key="row.label" class="group">
        <div class="flex items-baseline justify-between gap-3 text-sm">
          <span class="font-semibold text-neutral-black/80 break-words min-w-0">{{ row.label }}</span>
          <span class="shrink-0 font-bold text-secondary tabular-nums">
            {{ row.value.toLocaleString() }}
            <span v-if="showShare" class="inline-block w-11 text-right text-xs font-semibold text-black/60">{{ row.share }}</span>
          </span>
        </div>
        <div class="mt-1.5 h-2.5 rounded-r bg-black/[0.05]" aria-hidden="true">
          <div class="h-full rounded-r bg-primary transition-all duration-500 group-hover:brightness-90"
            :style="{ width: `${row.width}%` }"></div>
        </div>
      </li>
    </ul>
  </section>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  title: { type: String, required: true },
  subtitle: { type: String, default: '' },
  seriesLabel: { type: String, default: '' },
  // { labels: [], datasets: [{ data: [] }] }
  data: { type: Object, default: null },
  loading: { type: Boolean, default: false },
  // Off for "top" lists, whose rows are not the whole.
  showShare: { type: Boolean, default: true },
  emptyText: { type: String, default: 'Nothing recorded for this period.' },
})

const titleId = computed(() => `stat-${props.title.toLowerCase().replace(/[^a-z0-9]+/g, '-')}`)
const values = computed(() => props.data?.datasets?.[0]?.data || [])
const total = computed(() => values.value.reduce((sum, value) => sum + value, 0))

function percent(value) {
  const share = (value / total.value) * 100
  return value && share < 1 ? '<1%' : `${Math.round(share)}%`
}

const rows = computed(() => {
  const max = Math.max(...values.value, 1)
  return (props.data?.labels || []).map((label, i) => ({
    label,
    value: values.value[i],
    share: percent(values.value[i]),
    width: values.value[i] ? Math.max((values.value[i] / max) * 100, 0.5) : 0,
  }))
})
</script>

<style scoped>
.stat-card {
  background: white;
  border-radius: 1.5rem;
  padding: 1.25rem;
  border: 1px solid rgba(0, 0, 0, 0.06);
  box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
}

@media (min-width: 640px) {
  .stat-card {
    padding: 1.5rem;
  }
}
</style>
