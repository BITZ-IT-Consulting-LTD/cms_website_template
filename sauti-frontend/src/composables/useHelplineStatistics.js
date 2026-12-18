import { ref, watch } from 'vue'
import { api } from '@/utils/axios'

const FRESH_FOR = 5 * 60 * 1000
// Kept between visits to the page, so going back to it is instant.
const cache = new Map()

async function load(url, params) {
  const key = `${url}?${new URLSearchParams(params)}`
  const saved = cache.get(key)
  if (saved && Date.now() - saved.at < FRESH_FOR) return saved.data
  const { data } = await api.get(url, { params })
  cache.set(key, { at: Date.now(), data })
  return data
}

/** Helpline totals, and the charts for the chosen period and case type. */
export function useHelplineStatistics() {
  const totals = ref(null)
  const charts = ref(null)
  const period = ref('year')
  const caseType = ref('abuse')
  const loading = ref(true)
  const failed = ref(false)
  let latest = 0

  async function refresh() {
    const request = ++latest
    loading.value = true
    try {
      const [stats, data] = await Promise.all([
        load('/dashboard/helpline-stats/', {}),
        load('/dashboard/helpline-charts/', { period: period.value, case_type: caseType.value }),
      ])
      // A slower, older choice must not replace a newer one.
      if (request !== latest) return
      totals.value = stats
      charts.value = data
      failed.value = false
    } catch (error) {
      if (request !== latest) return
      console.warn('Helpline statistics unavailable:', error.message)
      // Figures for another period would be misleading under the new choice.
      charts.value = null
      failed.value = true
    } finally {
      if (request === latest) loading.value = false
    }
  }

  watch([period, caseType], refresh)

  return { totals, charts, period, caseType, loading, failed, refresh }
}
