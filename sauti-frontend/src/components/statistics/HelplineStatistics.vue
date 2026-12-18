<template>
  <section aria-labelledby="statistics-title">
    <div class="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-8">
      <div>
        <h2 id="statistics-title" class="text-2xl lg:text-3xl font-bold text-secondary mb-2">
          {{ text('statistics_dashboard_title', 'Live Statistics') }}
        </h2>
        <p class="text-sm lg:text-base text-black/60 font-semibold">
          {{ text('statistics_dashboard_subtitle', 'Real-time data from the Sauti 116 Helpline') }}
        </p>
      </div>
      <p v-if="updatedAt" class="self-start md:self-auto inline-flex items-center gap-2 px-4 py-2 rounded-full bg-secondary/10 text-secondary text-xs font-bold">
        <BarChart class="w-4 h-4" />
        {{ text('resources_live_data_badge', 'Live Data') }} · Updated {{ updatedAt }}
      </p>
    </div>

    <!-- Totals since the helpline started; the filters below do not change them -->
    <dl class="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-3 sm:gap-4 mb-10">
      <div v-for="card in cards" :key="card.key" class="rounded-2xl p-4 sm:p-6 shadow-lg text-white flex flex-col-reverse justify-end" :class="card.tone">
        <dt class="text-white/90 text-xs font-bold tracking-wider uppercase">{{ card.label }}</dt>
        <dd class="text-2xl sm:text-3xl font-black mb-1 tabular-nums">
          <span v-if="loading && !totals" class="block h-8 sm:h-9 w-24 rounded bg-white/30 animate-pulse"><span class="sr-only">Loading</span></span>
          <template v-else>{{ totals ? Number(totals[card.key]).toLocaleString() : '–' }}</template>
        </dd>
      </div>
    </dl>

    <!-- Filters -->
    <div class="bg-neutral-offwhite rounded-2xl p-4 mb-6 flex flex-col sm:flex-row sm:flex-wrap sm:items-end gap-4">
      <label class="block sm:w-56">
        <span class="block text-xs font-bold text-secondary uppercase tracking-wider mb-1.5">{{ text('resources_filter_time_period', 'Time Period') }}</span>
        <select v-model="period" class="filter-select">
          <option v-for="option in PERIODS" :key="option.value" :value="option.value">{{ option.label }}</option>
        </select>
      </label>
      <label class="block sm:w-64">
        <span class="block text-xs font-bold text-secondary uppercase tracking-wider mb-1.5">{{ text('resources_filter_case_type', 'Case Type') }}</span>
        <select v-model="caseType" class="filter-select">
          <option v-for="option in caseTypes" :key="option.value" :value="option.value">{{ option.label }}</option>
        </select>
      </label>
      <p class="flex items-center gap-2 text-primary-dark text-xs font-semibold sm:pb-3 min-h-[1rem]" role="status">
        <template v-if="loading">
          <span class="w-4 h-4 rounded-full border-2 border-primary/25 border-t-primary animate-spin" aria-hidden="true"></span>
          {{ text('resources_loading_charts', 'Loading...') }}
        </template>
      </p>
    </div>

    <div v-if="failed" role="alert" class="rounded-2xl border border-black/10 bg-neutral-offwhite p-8 text-center">
      <p class="font-semibold text-secondary mb-4">{{ text('resources_stats_unavailable', 'Live statistics are not available right now. Please try again later.') }}</p>
      <button type="button" class="btn btn-outline" :disabled="loading" @click="refresh">Try again</button>
    </div>

    <div v-else class="space-y-6 transition-opacity" :class="{ 'opacity-50': loading && charts }" :aria-busy="loading">
      <StatBars :title="text('resources_chart_categories_title', 'Cases by Main Category')"
        :subtitle="text('resources_chart_categories_subtitle', 'Abuse, counselling, and information and inquiry cases')"
        :series-label="text('resources_case_type_all', 'All cases')" :data="charts?.mainCategories" :loading="!charts" />

      <div class="grid grid-cols-1 lg:grid-cols-2 gap-6 items-start">
        <StatBars v-for="chart in breakdowns" :key="chart.key" :title="chart.title" :subtitle="chart.subtitle"
          :series-label="shownCaseType" :data="charts?.[chart.key]" :loading="!charts" :show-share="!chart.top" />
      </div>

      <p class="text-xs text-black/60 font-semibold">
        {{ text('resources_stats_people_note', 'Gender, region, age and district count each person recorded on a case. One case can involve more than one person, so these totals can be higher than the number of cases.') }}
      </p>
    </div>
  </section>
</template>

<script setup>
import { computed, onMounted, onUnmounted } from 'vue'
import { BarChart } from 'lucide-vue-next'
import StatBars from '@/components/statistics/StatBars.vue'
import { useHelplineStatistics } from '@/composables/useHelplineStatistics'

const props = defineProps({
  // useSiteContent('resources') of the page that shows this
  siteContent: { type: Object, required: true },
})

const text = (key, fallback) => props.siteContent.getContent(key, fallback) || fallback

const { totals, charts, period, caseType, loading, failed, refresh } = useHelplineStatistics()

const PERIODS = [
  { value: 'month', label: 'This month' },
  { value: 'last_month', label: 'Last month' },
  { value: 'quarter', label: 'Last 3 months' },
  { value: 'half', label: 'Last 6 months' },
  { value: 'year', label: 'This year' },
  { value: 'last_year', label: 'Last year' },
  { value: 'all', label: 'All time' },
]

const caseTypes = computed(() => [
  { value: 'abuse', label: text('resources_case_type_abuse', 'Abuse cases') },
  { value: 'counselling', label: text('resources_case_type_counselling', 'Counselling cases') },
  { value: 'information', label: text('resources_case_type_information', 'Information and inquiry cases') },
  { value: 'all', label: text('resources_case_type_all', 'All cases') },
])

// Follows the data on screen, not the menu, while a new choice loads.
const shownCaseType = computed(() => {
  const shown = charts.value?.case_type || caseType.value
  return caseTypes.value.find((type) => type.value === shown)?.label
})

const cards = computed(() => [
  { key: 'total_calls', label: text('stats_kpi_calls', 'Total Calls'), tone: 'bg-primary-dark' },
  { key: 'total_cases', label: text('stats_kpi_cases', 'Total Cases'), tone: 'bg-secondary' },
  { key: 'total_gbv_cases', label: text('stats_kpi_gbv', 'Total GBV Cases'), tone: 'bg-[#B45309]' },
  { key: 'total_sea_cases', label: text('stats_kpi_sea', 'Total SEA Cases'), tone: 'bg-[#C4161C]' },
  { key: 'total_migrant_workers', label: text('stats_kpi_migrant', 'Migrant Workers'), tone: 'bg-[#4D7C0F]' },
])

const breakdowns = computed(() => [
  { key: 'categoryBySex', title: text('resources_chart_gender_title', 'Cases by Gender'), subtitle: text('resources_chart_gender_subtitle', 'Distribution of reported cases by gender') },
  { key: 'categoryByRegion', title: text('resources_chart_region_title', 'Cases by Region'), subtitle: text('resources_chart_region_subtitle', 'Geographic distribution of reported cases') },
  { key: 'categoryByAgeGroup', title: text('resources_chart_age_title', 'Cases by Age Group'), subtitle: text('resources_chart_age_subtitle', 'Age demographics of reported cases') },
  { key: 'categoryByDistrict', title: text('resources_chart_district_title', 'Top Districts'), subtitle: text('resources_chart_district_subtitle', 'Districts with highest case volumes'), top: true },
])

const updatedAt = computed(() => {
  if (!charts.value?.updated_at) return ''
  const date = new Date(charts.value.updated_at)
  const time = date.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' })
  // After an outage the last known figures can be days old: say so.
  return date.toDateString() === new Date().toDateString()
    ? time
    : `${date.toLocaleDateString('en-GB', { day: 'numeric', month: 'short' })}, ${time}`
})

let timer = null
onMounted(() => {
  refresh()
  timer = setInterval(() => { if (!document.hidden) refresh() }, 10 * 60 * 1000)
})
onUnmounted(() => clearInterval(timer))
</script>

<style scoped>
.filter-select {
  @apply w-full rounded-xl border border-black/10 bg-white px-4 py-2.5 text-sm font-bold text-secondary shadow-sm outline-none focus:border-primary focus:ring-1 focus:ring-primary;
}
</style>
