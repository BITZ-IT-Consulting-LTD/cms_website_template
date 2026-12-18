import { computed } from 'vue'
import { useSettingsStore } from '@/store/settings'
import { toWaMeNumber } from '@/utils/phone'

const SOURCES = {
  x: ['social_twitter', 'footer_social_x_url', 'home_social_twitter_url'],
  instagram: ['social_instagram', 'footer_social_instagram_url', 'home_social_instagram_url'],
  facebook: ['social_facebook', 'footer_social_facebook_url', 'home_social_facebook_url'],
  tiktok: ['social_tiktok', 'footer_social_tiktok_url', 'home_social_tiktok_url'],
  youtube: ['social_youtube', 'footer_social_youtube_url', 'home_social_youtube_url'],
  linkedin: ['social_linkedin'],
}

const DEFAULTS = {
  x: 'https://x.com/sauti116',
  instagram: 'https://www.instagram.com/sauti116helpline',
  facebook: 'https://www.facebook.com/share/14W6eurox1o/',
  tiktok: 'https://www.tiktok.com/@sauti116helplineuganda',
  youtube: 'https://www.youtube.com/@Sauti116HelplineUganda',
}

/**
 * The one place every page gets its social links from, so the footer, home and
 * contact pages cannot disagree.
 *
 * Profiles & Social > Official Profiles in the CMS comes first. The older
 * footer and home fields are only read while an official profile is empty.
 */
export function useSocialLinks() {
  const store = useSettingsStore()
  const first = (keys) => keys.map((k) => String(store.settings?.[k] || '').trim()).find(Boolean)

  const socialLinks = computed(() => {
    const links = {}
    for (const [name, keys] of Object.entries(SOURCES)) {
      const link = first(keys) || DEFAULTS[name]
      if (link) links[name] = link
    }
    return links
  })

  const whatsappNumber = computed(
    () => first(['social_whatsapp', 'footer_social_whatsapp_number']) || '0743889999'
  )
  // Official Profiles also accepts a full WhatsApp link instead of a number.
  const whatsappUrl = computed(() =>
    /^https?:\/\//i.test(whatsappNumber.value)
      ? whatsappNumber.value
      : `https://wa.me/${toWaMeNumber(whatsappNumber.value)}`
  )

  return { socialLinks, whatsappNumber, whatsappUrl }
}
