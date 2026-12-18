/** Lower-cased text for searching. Safe for numbers, null and undefined. */
export const searchText = (...values) =>
  values
    .filter((value) => value !== null && value !== undefined)
    .join(' ')
    .toLowerCase()

/** A timestamp's calendar day ("2026-12-16") in the viewer's own time zone. */
export function localDay(value) {
  const date = value ? new Date(value) : null
  if (!date || Number.isNaN(date.getTime())) return ''
  const pad = (n) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}

/** Whether a timestamp falls between two date-picker values, both inclusive and optional. */
export function inDateRange(value, from, to) {
  if (!from && !to) return true
  const day = localDay(value)
  return !!day && (!from || day >= from) && (!to || day <= to)
}

/** "EMOTIONAL_PSYCHOLOGICAL" or "child_neglect" -> "Emotional Psychological", "Child Neglect". */
export const titleCase = (value) =>
  String(value)
    .split(/[_\s]+/)
    .filter(Boolean)
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1).toLowerCase())
    .join(' ')

/** A readable message from a failed API call, naming the fields the server rejected. */
export function apiErrorMessage(error, fallback = 'Something went wrong. Please try again.') {
  const status = error?.response?.status
  const data = error?.response?.data
  if (!error?.response) return 'Could not reach the server. Check your connection and try again.'
  if (status === 403) return data?.detail || 'You do not have permission to do this.'
  if (data?.detail) return data.detail
  if (status >= 500 || !data || typeof data !== 'object') return fallback
  const text = (value) =>
    Array.isArray(value) ? value.map(text).join(' ') : value && typeof value === 'object' ? '' : String(value)
  const parts = Object.entries(data).map(([field, value]) =>
    field === 'non_field_errors' ? text(value) : `${titleCase(field)}: ${text(value)}`
  )
  return parts.join(' ') || fallback
}
