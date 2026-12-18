/** Helpers for showing the contact channels kept in the CMS. */

const SMS_ICONS = ['message-square', 'send', 'sms']

export const isSmsContact = (contact) => SMS_ICONS.includes(contact?.icon)
export const isWhatsAppContact = (contact) => contact?.icon === 'whatsapp'

export const telHref = (value) => `tel:${String(value || '').replace(/[^\d+]/g, '')}`

/**
 * SMS channels are written the way people read them: "Text to 8500",
 * "Hello to 116", or just "8500". Opens the messaging app with the number, and
 * the keyword when there is one. Returns '' when there is no number in it.
 */
export function smsHref(value) {
  const text = String(value || '').trim()
  const number = text.match(/(\+?\d[\d\s-]*\d)\D*$/)
  if (!number) return ''
  const keyword = text.slice(0, number.index).match(/^(.+?)\s+to\s*$/i)?.[1]?.trim() || ''
  const body = /^(text|sms|send( an?)?( sms| text)?|message)$/i.test(keyword) ? '' : keyword
  // "?&body=" is the form both Android and iOS accept.
  return `sms:${number[1].replace(/[^\d+]/g, '')}${body ? `?&body=${encodeURIComponent(body)}` : ''}`
}

/** "https://www.youtube.com/@Sauti116?x=1" -> "@Sauti116", others -> "site.com". */
export function readableLink(value) {
  try {
    const url = new URL(value)
    const host = url.hostname.replace(/^www\./, '')
    const parts = url.pathname.split('/').filter(Boolean)
    if (parts.length === 1) return parts[0].startsWith('@') ? parts[0] : `${host}/${parts[0]}`
    return host
  } catch {
    return String(value || '')
  }
}
