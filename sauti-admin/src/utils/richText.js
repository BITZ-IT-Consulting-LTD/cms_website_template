const HAS_TAG = /<\/?[a-z][^>]*>/i

/**
 * Posts written before the rich-text editor are plain text with blank lines
 * between paragraphs. Turn those into HTML; leave HTML alone.
 * The public article page (BlogDetailPage.vue) splits old posts the same way.
 */
export function textToHtml(text) {
  const raw = String(text || '')
  if (!raw.trim() || HAS_TAG.test(raw)) return raw
  const escaped = raw.replace(/\r\n?/g, '\n').replace(/</g, '&lt;')
  const separator = /\n\s*\n/.test(escaped.trim()) ? /\n\s*\n/ : /\n/
  return escaped
    .split(separator)
    .map((part) => part.trim())
    .filter(Boolean)
    .map((part) => `<p>${part.replace(/\n/g, '<br>')}</p>`)
    .join('')
}

/** The words of an HTML or plain-text body, with a space between paragraphs. */
export function htmlToText(html) {
  const spaced = textToHtml(html).replace(/<\/(p|h\d|li|blockquote)>|<br\s*\/?>/gi, '$& ')
  return (new DOMParser().parseFromString(spaced, 'text/html').body.textContent || '').replace(/\s+/g, ' ').trim()
}
