<template>
  <div class="min-h-screen bg-white">
    <!-- Hero Banner -->
    <header class="hero-banner" style="padding-top: clamp(70px, 15vw, 90px);">
      <div class="hero-overlay"></div>
      <div class="container-custom hero-content-wrapper">
        <div class="hero-text">
          <h1 class="hero-title">
            {{ headingLead(siteContent.getContent('contact_page_title', 'Get in'), siteContent.getContent('contact_page_title_highlight', 'Touch')) }} <span class="text-accent-yellow">{{ siteContent.getContent('contact_page_title_highlight', 'Touch') }}</span>
          </h1>
          <p class="hero-subtitle">
            {{ siteContent.getContent('contact_page_description', 'Have a question or need to report a concern? Choose the channel that works best for you.') }}
          </p>
        </div>
      </div>
    </header>

    <div class="container-custom section-padding !pt-12">


      <div class="grid grid-cols-1 lg:grid-cols-2 gap-8 md:gap-12 lg:gap-16">
        <!-- Left Column: Contact Channels -->
        <div class="space-y-6 md:space-y-8">
          <div>
            <h2 class="text-lg md:text-2xl lg:text-3xl font-bold text-secondary mb-3 md:mb-4 lg:mb-6">{{ siteContent.getContent('contact_channels_title', 'Contact Channels') }}</h2>
            <p class="text-xs md:text-sm lg:text-base text-black/60 font-semibold mb-6 md:mb-8 lg:mb-10 leading-relaxed">
              {{ siteContent.getContent('contact_channels_description', 'Choose the best way to reach us for your needs.') }}
            </p>
          </div>

          <!-- Channel Cards -->
          <div v-if="loading" class="space-y-6">
            <AppLoader />
          </div>
          <div v-else class="space-y-3 lg:space-y-4">
            <template v-for="contact in channels" :key="contact.id">
               <a :href="getLink(contact)"
                  :target="isExternalHttpLink(getLink(contact)) ? '_blank' : '_self'"
                  :rel="isExternalHttpLink(getLink(contact)) ? 'noopener noreferrer' : null"
                  class="block bg-neutral-offwhite rounded-lg lg:rounded-xl p-3.5 md:p-4 lg:p-5 transition-colors hover:bg-neutral-offwhite/80 group">
                  <div class="flex items-center gap-3 lg:gap-4">
                    <div class="w-9 h-9 md:w-10 md:h-10 lg:w-11 lg:h-11 rounded-lg lg:rounded-xl bg-white flex items-center justify-center shrink-0"
                      :class="brandOf(contact) ? '' : 'text-primary'">
                      <BrandIcon v-if="brandOf(contact)" :name="brandOf(contact)" class="w-4 h-4 lg:w-5 lg:h-5" />
                      <component v-else :is="getIcon(contact)" class="w-4 h-4 lg:w-5 lg:h-5" />
                    </div>
                    <div class="min-w-0">
                      <h3 class="text-sm md:text-base lg:text-lg font-bold text-secondary mb-0.5">{{ contact.name }}</h3>
                      <p class="text-xs md:text-sm text-black/60 font-semibold leading-snug mb-1">
                        <span class="block text-sm md:text-base font-bold text-neutral-black break-words">{{ displayValue(contact) }}</span>
                        <span v-if="contact.description">{{ contact.description }}</span>
                      </p>
                      <div class="flex items-center gap-2 text-primary font-bold text-[10px] md:text-xs uppercase tracking-wider">
                        <span>{{ getActionLabel(contact) }}</span>
                        <ArrowRight class="w-3 h-3 md:w-3.5 md:h-3.5" />
                      </div>
                    </div>
                  </div>
               </a>
               <!-- Additional values for this channel (e.g. a second email/phone) -->
               <div v-if="contact.extra_values?.length" class="pl-12 md:pl-14 lg:pl-[3.75rem] -mt-1.5 mb-1.5 space-y-1">
                 <a v-for="(extraValue, index) in contact.extra_values" :key="index"
                    :href="getLinkForValue(contact, extraValue)"
                    :target="isExternalHttpLink(getLinkForValue(contact, extraValue)) ? '_blank' : '_self'"
                    :rel="isExternalHttpLink(getLinkForValue(contact, extraValue)) ? 'noopener noreferrer' : null"
                    class="block text-[10px] md:text-xs font-semibold text-black/60 hover:text-primary transition-colors">
                   {{ extraValue }}
                 </a>
               </div>
            </template>

            <!-- Default Fallback if no contacts -->
            <div v-if="channels.length === 0" class="bg-neutral-offwhite rounded-lg lg:rounded-xl p-3.5 md:p-4 lg:p-5">
                <div class="flex items-center gap-3 lg:gap-4">
                   <div class="w-9 h-9 md:w-10 md:h-10 lg:w-11 lg:h-11 rounded-lg lg:rounded-xl bg-white text-primary flex items-center justify-center shrink-0">
                      <Mail class="w-4 h-4 lg:w-5 lg:h-5" />
                   </div>
                   <div class="min-w-0">
                      <h3 class="text-sm md:text-base lg:text-lg font-bold text-secondary mb-0.5">{{ siteContent.getContent('contact_fallback_email_title', 'Email Us') }}</h3>
                       <p class="text-xs md:text-sm text-black/60 font-semibold leading-snug mb-1">
                        {{ siteContent.getContent('contact_fallback_email_description', 'For general inquiries and information.') }}
                      </p>
                      <a :href="`mailto:${siteContent.getContent('contact_fallback_email_address', 'sautichl@mglsd.go.ug')}`" class="flex items-center gap-2 text-primary font-bold text-[10px] md:text-xs uppercase tracking-wider">
                        <span>{{ siteContent.getContent('contact_action_send_email', 'Send Email') }}</span>
                        <ArrowRight class="w-3 h-3 md:w-3.5 md:h-3.5" />
                      </a>
                   </div>
                </div>
            </div>
          </div>
        </div>

        <!-- Right Column: Verification & Form -->
        <div class="space-y-6 md:space-y-8">
          <!-- Form Card -->
          <div class="bg-neutral-white border-2 border-neutral-offwhite rounded-xl lg:rounded-2xl p-5 md:p-6 lg:p-10 relative overflow-hidden">

            <div class="mb-5 md:mb-6 lg:mb-8">
              <h3 class="text-lg md:text-xl lg:text-2xl font-bold text-secondary mb-1 md:mb-2">{{ siteContent.getContent('contact_form_title', 'Send a Message') }}</h3>
              <p class="text-xs md:text-sm text-black/60 font-semibold">{{ siteContent.getContent('contact_form_subtitle', 'We typically respond within 24 hours.') }}</p>
            </div>

            <!-- Requests for help must reach the case team, not the general inbox -->
            <div v-if="!feedbackSubmitted" class="mb-6 rounded-xl border border-emergency/30 bg-emergency/5 p-4">
              <p class="text-sm md:text-base font-bold text-neutral-black mb-1">{{ siteContent.getContent('contact_help_notice_title', 'Do you or someone else need help?') }}</p>
              <p class="text-xs md:text-sm font-semibold text-black/70 mb-3">{{ siteContent.getContent('contact_help_notice_text', 'Please do not use this form. Call 116 free at any time, or report a case so our team can act on it right away.') }}</p>
              <div class="flex flex-wrap gap-2">
                <a :href="telHref(settingsStore.settings.hotline_number || '116')" class="inline-flex items-center gap-2 rounded-full bg-emergency px-4 py-2 text-sm font-bold text-white hover:brightness-95">
                  <Phone class="w-4 h-4" /> Call {{ settingsStore.settings.hotline_number || '116' }}
                </a>
                <router-link to="/report" class="inline-flex items-center rounded-full bg-secondary px-4 py-2 text-sm font-bold text-white hover:brightness-110">
                  {{ siteContent.getContent('contact_help_notice_button', 'Report a case') }}
                </router-link>
              </div>
            </div>

            <form v-if="!feedbackSubmitted" @submit.prevent="submitFeedback" class="space-y-4 md:space-y-6">
              <div class="space-y-2">
                <label for="name" class="text-[10px] md:text-xs font-black uppercase text-secondary/50 tracking-widest pl-3 md:pl-4">{{ siteContent.getContent('contact_form_name_label', 'Your Name') }}</label>
                <input v-model="feedbackForm.name" id="name" type="text" required :placeholder="siteContent.getContent('contact_form_name_placeholder', 'John Doe')"
                  class="w-full bg-neutral-offwhite border-none rounded-[1.5rem] py-3 md:py-4 px-4 md:px-6 text-sm md:text-base font-bold text-secondary placeholder:text-black/20 focus:ring-0 focus:bg-neutral-offwhite/80 transition-all" />
              </div>

              <div class="space-y-2">
                <label for="email" class="text-[10px] md:text-xs font-black uppercase text-secondary/50 tracking-widest pl-3 md:pl-4">{{ siteContent.getContent('contact_form_email_label', 'Email Address') }}</label>
                <input v-model="feedbackForm.email" id="email" type="email" :placeholder="siteContent.getContent('contact_form_email_placeholder', 'name@example.com')"
                  class="w-full bg-neutral-offwhite border-none rounded-[1.5rem] py-3 md:py-4 px-4 md:px-6 text-sm md:text-base font-bold text-secondary placeholder:text-black/20 focus:ring-0 focus:bg-neutral-offwhite/80 transition-all" />
              </div>

              <div class="space-y-2">
                <label for="message" class="text-[10px] md:text-xs font-black uppercase text-secondary/50 tracking-widest pl-3 md:pl-4">{{ siteContent.getContent('contact_form_message_label', 'How can we help?') }}</label>
                <textarea v-model="feedbackForm.message" id="message" required :placeholder="siteContent.getContent('contact_form_message_placeholder', 'Type your message here...')"
                  class="w-full h-32 md:h-40 bg-neutral-offwhite border-none rounded-[1.5rem] py-3 md:py-4 px-4 md:px-6 text-sm md:text-base font-bold text-secondary placeholder:text-black/20 focus:ring-0 focus:bg-neutral-offwhite/80 transition-all resize-none"></textarea>
              </div>

              <p v-if="feedbackError" role="alert" class="rounded-xl bg-emergency/10 px-4 py-3 text-sm font-bold text-emergency">{{ feedbackError }}</p>

              <div class="pt-2 md:pt-4">
                 <button :disabled="feedbackSubmitting" type="submit"
                  class="w-full bg-secondary text-neutral-white text-sm md:text-base font-bold py-3 md:py-5 rounded-[2rem] hover:brightness-110 transition-all flex items-center justify-center gap-2 md:gap-3">
                  <span v-if="feedbackSubmitting">{{ siteContent.getContent('contact_form_sending', 'Sending...') }}</span>
                  <span v-else>{{ siteContent.getContent('contact_form_submit', 'Send Message') }}</span>
                  <ArrowRight class="w-4 h-4 md:w-5 md:h-5" v-if="!feedbackSubmitting" />
                </button>
              </div>
            </form>

            <div v-else class="py-8 md:py-10 lg:py-12 text-center">
              <div class="w-16 h-16 md:w-20 md:h-20 bg-secondary/10 rounded-full flex items-center justify-center mx-auto mb-4 md:mb-6 text-secondary">
                <CheckCircle class="w-8 h-8 md:w-10 md:h-10" />
              </div>
              <h3 class="text-xl md:text-2xl font-bold text-secondary mb-2">{{ siteContent.getContent('contact_success_title', 'Message Sent!') }}</h3>
              <p class="text-sm md:text-base text-black/50 font-bold mb-6 md:mb-8">{{ siteContent.getContent('contact_success_message', 'Thank you for reaching out. We will get back to you shortly.') }}</p>
              <button @click="resetFeedbackForm" class="text-sm md:text-base text-primary font-bold hover:underline">{{ siteContent.getContent('contact_send_another', 'Send another message') }}</button>
            </div>
          </div>

           <!-- Trust Signal -->
          <div class="px-4 md:px-6 flex items-start gap-3 md:gap-4 opacity-60">
             <ShieldCheck class="w-4 h-4 md:w-5 md:h-5 text-secondary shrink-0 mt-0.5 md:mt-1" />
             <p class="text-[10px] md:text-xs font-bold text-secondary leading-relaxed">
               {{ siteContent.getContent('contact_trust_signal', 'Your communication is secure. This service is operated under the mandate of the Ministry of Gender, Labour and Social Development.') }}
             </p>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
  import { headingLead } from '@/utils/headings'
  import { computed, onMounted, ref, reactive } from 'vue'
  import { useSettingsStore } from '@/store/settings'
  import { useSiteContent } from '@/composables/useSiteContent'
  import { api } from '@/utils/axios'
  import { toWaMeNumber } from '@/utils/phone'
  import { isSmsContact, readableLink, smsHref, telHref } from '@/utils/contacts'
  import { useSocialLinks } from '@/composables/useSocialLinks'
  import AppLoader from '@/components/common/AppLoader.vue'
  import BaseCTA from '@/components/common/BaseCTA.vue'
  import BrandIcon from '@/components/common/BrandIcon.vue'
  import {
    Phone,
    Mail,
    MapPin,
    MessageSquare,
    ArrowRight,
    CheckCircle,
    ShieldCheck,
    Globe,
    Send
  } from 'lucide-vue-next'

  defineOptions({
    name: 'ContactPage'
  })

  const settingsStore = useSettingsStore()
  const siteContent = useSiteContent('contact')
  const contacts = ref([])
  const loading = ref(true)
  const feedbackForm = reactive({ name: '', email: '', message: '' })
  const feedbackSubmitting = ref(false)
  const feedbackSubmitted = ref(false)
  const feedbackError = ref('')

  // CMS icon name -> brand. These get the official brand mark (BrandIcon); Call,
  // Email, SMS, Location and Portal keep the house-style icon below.
  const BRANDS = {
    facebook: 'facebook',
    twitter: 'x',
    x: 'x',
    instagram: 'instagram',
    youtube: 'youtube',
    video: 'tiktok',       // TikTok has historically been seeded with icon='video'
    tiktok: 'tiktok',
    whatsapp: 'whatsapp',
    linkedin: 'linkedin',
  }
  const brandOf = (contact) => BRANDS[contact.icon]

  const { socialLinks, whatsappNumber, whatsappUrl } = useSocialLinks()

  // The channels from the CMS, with three guarantees: each platform appears
  // once (Twitter and X are the same), social links are the official ones used
  // across the site, and WhatsApp is always listed.
  const channels = computed(() => {
    const seen = new Set()
    const list = []
    for (const contact of contacts.value) {
      const brand = brandOf(contact)
      if (brand) {
        if (seen.has(brand)) continue
        seen.add(brand)
      }
      if (brand && socialLinks.value[brand]) {
        const name = /^twitter$/i.test(contact.name) ? 'X (Twitter)' : contact.name
        list.push({ ...contact, name, value: socialLinks.value[brand] })
      } else {
        list.push(contact)
      }
    }
    if (contacts.value.length && !seen.has('whatsapp')) {
      const afterPhones = list.map(c => c.type).lastIndexOf('phone') + 1
      list.splice(afterPhones, 0, {
        id: 'whatsapp', name: 'WhatsApp', type: 'phone', icon: 'whatsapp', value: whatsappNumber.value,
        url: whatsappUrl.value, description: 'Chat with us on WhatsApp',
      })
    }
    return list
  })

  const getIcon = (contact) => {
    if (contact.type === 'email' || contact.icon === 'envelope') return Mail
    if (contact.type === 'location' || contact.icon === 'map-pin' || contact.icon === 'location-marker') return MapPin
    if (contact.icon === 'globe') return Globe
    if (contact.icon === 'message-square') return MessageSquare
    if (contact.icon === 'send' || contact.icon === 'sms') return Send
    if (contact.icon === 'phone') return Phone
    return Phone
  }

  const getLinkForValue = (contact, value) => {
    if (isSmsContact(contact)) return smsHref(value) || null
    if (contact.type === 'email') return `mailto:${value}`
    if (contact.type === 'location') return `https://maps.google.com/?q=${encodeURIComponent(value)}`
    if (contact.type === 'phone') {
      // Seeded/CMS values are often Uganda LOCAL format (e.g. '0743889999'),
      // which wa.me rejects — normalise to international format first.
      if (contact.icon === 'whatsapp') return `https://wa.me/${toWaMeNumber(value)}`
      return telHref(value)
    }
    return /^https?:\/\//i.test(value) ? value : null
  }

  const getLink = (contact) => contact.url || getLinkForValue(contact, contact.value)

  // What visitors see on the card: the number, address or account itself.
  const displayValue = (contact) =>
    /^https?:\/\//i.test(contact.value) ? readableLink(contact.value) : contact.value

  // Only http(s) links are external — mailto:/tel: links must keep opening in the same tab.
  const isExternalHttpLink = (link) => typeof link === 'string' && /^https?:\/\//i.test(link)

  const getActionLabel = (contact) => {
     if (contact.type === 'email') return 'Email Us'
     if (contact.type === 'location') return 'Get Directions'
     if (isSmsContact(contact)) return 'Send SMS'
     if (contact.type === 'phone') {
       if (contact.icon === 'whatsapp') return 'Chat on WhatsApp'
       return 'Call Now'
     }
     if (contact.icon === 'globe') return 'Open Portal'
     if (contact.icon === 'video') return 'Visit TikTok'
     if (contact.icon === 'facebook') return 'Visit Facebook'
     if (contact.icon === 'twitter') return 'Visit X'
     if (contact.icon === 'instagram') return 'Visit Instagram'
     if (contact.icon === 'youtube') return 'Visit YouTube'
     return 'Visit Link'
  }

  const fetchContacts = async () => {
    loading.value = true
    try {
      const response = await api.get('/content/contacts/')
      contacts.value = response.data || []
    } catch (error) {
       // Keep valid fallback data for demo reliability if API fails
      contacts.value = [
        { id: 1, name: 'Call', type: 'phone', icon: 'phone', value: '116', description: 'Free, confidential hotline available 24/7' },
        { id: 2, name: 'WhatsApp', type: 'phone', icon: 'whatsapp', value: '0743889999', description: 'Chat with us on WhatsApp' },
        { id: 3, name: 'Email', type: 'email', icon: 'envelope', value: 'sautichl@mglsd.go.ug', description: 'Send us an email for inquiries' },
        { id: 4, name: 'Online Reporting', type: 'social', icon: 'globe', value: 'https://sauti.mglsd.go.ug', description: 'Report cases online through our portal' },
        { id: 5, name: 'SMS', type: 'other', icon: 'message-square', value: 'Hello to 116', description: 'Send SMS to 116 and follow chatbot prompts' },
        { id: 6, name: 'Facebook', type: 'social', icon: 'facebook', value: 'https://www.facebook.com/share/14W6eurox1o/', description: 'Follow us on Facebook' },
        { id: 7, name: 'X', type: 'social', icon: 'twitter', value: 'https://x.com/sauti116?s=21', description: 'Follow us on X (Twitter)' },
        { id: 8, name: 'TikTok', type: 'social', icon: 'video', value: 'https://www.tiktok.com/@sauti116helplineuganda?_r=1&_t=ZS-952NtlMMSIs', description: 'Follow us on TikTok' },
        { id: 9, name: 'Instagram', type: 'social', icon: 'instagram', value: 'https://www.instagram.com/sauti116helpline?igsh=MTdyNjgwOG42ZjB2dA%3D%3D&utm_source=qr', description: 'Follow us on Instagram' },
        { id: 10, name: 'YouTube', type: 'social', icon: 'youtube', value: 'https://www.youtube.com/@Sauti116HelplineUganda', description: 'Follow us on YouTube' },
        { id: 11, name: 'Office Location', type: 'location', icon: 'location-marker', value: 'Ministry of Gender, Labour & Social Development, Kampala, Uganda', description: 'Visit our head office' },
      ]
    } finally {
      loading.value = false
    }
  }

  const submitFeedback = async () => {
    if (!feedbackForm.message.trim()) return
    feedbackSubmitting.value = true
    feedbackError.value = ''
    try {
      await api.post('/contact/feedback/', feedbackForm)
      feedbackSubmitted.value = true
    } catch (err) {
      console.error('Message not sent:', err)
      // Someone may be asking for help here, so never leave them thinking it arrived.
      feedbackError.value = 'Your message was not sent. Please try again, or call 116 free if you need help now.'
    } finally {
      feedbackSubmitting.value = false
    }
  }

  const resetFeedbackForm = () => {
    feedbackSubmitted.value = false
    feedbackForm.name = ''
    feedbackForm.email = ''
    feedbackForm.message = ''
  }

  onMounted(async () => {
    fetchContacts()
    siteContent.fetchContent()
    settingsStore.fetchGlobalSettings()
  })
</script>

<style scoped>
/* Hero Banner */
/* Hero banner styles are global now — see .hero-banner et al. in main.css */
</style>