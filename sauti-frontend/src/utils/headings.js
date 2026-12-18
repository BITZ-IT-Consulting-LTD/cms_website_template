/**
 * Page headings are two CMS fields: the title and a highlighted ending
 * ("Get in" + "Touch"). Editors often type the whole heading in the first
 * field, which then read "Get in Touch Touch". This returns the part to show
 * before the highlight, without repeating it.
 */
export function headingLead(title, highlight) {
  const lead = String(title || '').trim()
  const end = String(highlight || '').trim()
  if (!end || !lead.toLowerCase().endsWith(end.toLowerCase())) return lead
  const rest = lead.slice(0, lead.length - end.length)
  // Only whole words: "Resources" must not be cut by a highlight of "sources".
  return rest && !/\s$/.test(rest) ? lead : rest.trim()
}
