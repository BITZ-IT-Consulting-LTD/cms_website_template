<!-- ResourcesPage.vue - Updated 2026-03-06 with chart improvements -->
<template>
  <div class="min-h-screen bg-white">
    <!-- Hero Banner -->
    <header class="hero-banner" style="padding-top: clamp(70px, 15vw, 90px);">
      <div class="hero-overlay"></div>
      <div class="container-custom hero-content-wrapper">
        <div class="hero-text">
          <h1 class="hero-title">
            {{ headingLead(siteContent.getContent('resources_page_title', 'Resources'), siteContent.getContent('resources_page_title_highlight', 'and Statistics')) }} <span class="text-accent-yellow">{{ siteContent.getContent('resources_page_title_highlight', 'and Statistics') }}</span>
          </h1>
          <p class="hero-subtitle">
            {{ siteContent.getContent('resources_page_subtitle', 'Access our library of official reports, awareness materials, and real-time helpline statistics.') }}
          </p>
        </div>
      </div>
    </header>

    <div class="container-custom section-padding !pt-12">
      <div class="container-custom section-rhythm">

        <!-- ============================================ -->
        <!-- STATISTICS DASHBOARD SECTION                 -->
        <!-- ============================================ -->
        <HelplineStatistics :site-content="siteContent" class="mb-20" />

        <!-- ============================================ -->
        <!-- SECTION DIVIDER                              -->
        <!-- ============================================ -->
        <div class="my-20 flex items-center gap-6">
          <div class="flex-1 h-px bg-gray-200"></div>
          <div class="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-neutral-offwhite border border-gray-200">
            <FileText class="w-4 h-4 text-primary" />
            <span class="text-xs font-black tracking-widest text-secondary/60 uppercase">{{ siteContent.getContent('resources_downloads_divider', 'Downloads') }}</span>
          </div>
          <div class="flex-1 h-px bg-gray-200"></div>
        </div>

        <!-- ============================================ -->
        <!-- DOWNLOADABLE RESOURCES SECTION               -->
        <!-- ============================================ -->
        <section aria-labelledby="downloads-heading">
          <div class="flex flex-col md:flex-row md:items-end justify-between gap-6 mb-12">
            <div>
              <h2 id="downloads-heading" class="campaign-header text-2xl lg:text-3xl text-secondary mb-4">
                {{ siteContent.getContent('resources_downloads_title', 'Downloadable Resources') }}
              </h2>
              <p class="text-black/60 font-bold text-lg">
                {{ siteContent.getContent('resources_downloads_subtitle', 'Public awareness materials and official guidance.') }}
              </p>
            </div>
            <div class="pill bg-primary/10 text-primary flex items-center gap-2">
              <svg v-if="loading && filteredResources.length" class="animate-spin h-3 w-3" viewBox="0 0 24 24">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" fill="none"></circle>
                <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
              </svg>
              {{ filteredResources.length }} {{ siteContent.getContent('resources_available', 'resources available') }}
            </div>
          </div>

          <!-- Search & Filters -->
          <div class="bg-neutral-offwhite rounded-[2.5rem] p-8 mb-16 shadow-none">
            <div class="flex flex-col gap-4">
              <!-- Search Bar -->
              <div class="flex-1 relative group">
                <Search
                  class="absolute left-6 top-1/2 transform -translate-y-1/2 w-6 h-6 text-primary group-focus-within:text-secondary transition-colors" />
                <input v-model="search" type="text" :placeholder="siteContent.getContent('resources_search_placeholder', 'Search resources by title or description...')"
                  class="w-full pl-16 pr-6 py-4 bg-white shadow-sm border-none focus:ring-0 focus:shadow-md rounded-2xl font-bold text-secondary outline-none transition-all" />
              </div>

              <!-- Filter Dropdowns -->
              <div class="flex flex-col md:flex-row gap-4">
                <!-- Category Filter -->
                <div class="relative flex-1">
                  <select v-model="category"
                    class="w-full appearance-none pl-6 pr-12 py-4 bg-white shadow-sm border-none focus:ring-0 focus:shadow-md rounded-2xl font-bold text-secondary tracking-widest text-[10px] outline-none transition-all cursor-pointer">
                    <option value="">{{ siteContent.getContent('resources_all_categories', 'All Categories') }}</option>
                    <option v-for="cat in categories" :key="cat.slug || cat.id" :value="cat.slug || cat.id">
                      {{ cat.name }}
                    </option>
                  </select>
                  <ChevronDown
                    class="absolute right-4 top-1/2 -translate-y-1/2 w-4 h-4 text-primary pointer-events-none" />
                </div>

                <!-- Format Filter -->
                <div class="relative flex-1">
                  <select v-model="format"
                    class="w-full appearance-none pl-6 pr-12 py-4 bg-white shadow-sm border-none focus:ring-0 focus:shadow-md rounded-2xl font-bold text-secondary tracking-widest text-[10px] outline-none transition-all cursor-pointer">
                    <option value="">{{ siteContent.getContent('resources_all_formats', 'All Formats') }}</option>
                    <option value="audio">Audio</option>
                    <option value="document">Document</option>
                  </select>
                  <ChevronDown
                    class="absolute right-4 top-1/2 -translate-y-1/2 w-4 h-4 text-primary pointer-events-none" />
                </div>

                <!-- Language Filter -->
                <div class="relative flex-1">
                  <select v-model="language"
                    class="w-full appearance-none pl-6 pr-12 py-4 bg-white shadow-sm border-none focus:ring-0 focus:shadow-md rounded-2xl font-bold text-secondary tracking-widest text-[10px] outline-none transition-all cursor-pointer">
                    <option value="">{{ siteContent.getContent('resources_all_languages', 'All Languages') }}</option>
                    <option value="en">English</option>
                    <option value="lg">Luganda</option>
                    <option value="sw">Swahili</option>
                  </select>
                  <ChevronDown
                    class="absolute right-4 top-1/2 -translate-y-1/2 w-4 h-4 text-primary pointer-events-none" />
                </div>
              </div>
            </div>
          </div>

          <!-- Resources Loading - Only show full loader on initial load with no data -->
          <AppLoader v-if="loading && !filteredResources.length" :message="siteContent.getContent('resources_loading', 'Loading resources...')" />

          <!-- Enhanced Resources Grid (No Images - CMS Driven) -->
          <div v-else-if="filteredResources.length" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-8" :class="{ 'opacity-60': loading }">
            <article v-for="resource in filteredResources" :key="resource.id" :id="`resource-${resource.slug}`"
              class="group bg-white rounded-3xl shadow-lg border border-gray-100 transition-all duration-500 hover:shadow-2xl hover:border-primary/30 transform hover:-translate-y-2 overflow-hidden flex flex-col"
              :class="{ 'ring-4 ring-primary/40': route.query.resource === resource.slug }">

              <!-- Content -->
              <div class="p-8 flex-1 flex flex-col">
                <!-- Type Badge Only -->
                <div class="flex items-start justify-end mb-6">
                  <div class="px-3 py-1 rounded-full flex items-center gap-2"
                       :class="isAudio(resource) ? 'bg-hotline/10 text-hotline' : 'bg-primary/10 text-primary'">
                    <span class="text-xs font-bold uppercase tracking-wider">
                      {{ isAudio(resource) ? 'Audio' : 'Document' }}
                    </span>
                  </div>
                </div>

                <h3 class="text-2xl font-bold text-secondary mb-4 leading-tight line-clamp-2 group-hover:text-primary transition-colors">
                  {{ resource.title }}
                </h3>

                <!-- Expandable Description -->
                <div class="text-base text-black/60 leading-relaxed mb-6 flex-1">
                  <p :class="expandedDescriptions[resource.id] ? '' : 'line-clamp-3'">
                    {{ resource.description }}
                  </p>
                  <button
                    v-if="resource.description && resource.description.length > 150"
                    @click="toggleDescription(resource.id)"
                    class="text-primary hover:text-secondary text-sm font-bold mt-2 transition-colors"
                  >
                    {{ expandedDescriptions[resource.id] ? siteContent.getContent('resources_show_less', '− Show less') : siteContent.getContent('resources_read_more', '+ Read more') }}
                  </button>
                </div>

                <!-- Audio Player (if audio) -->
                <div v-if="isAudio(resource) && resource.file" class="mb-6 p-4 bg-neutral-offwhite rounded-2xl">
                  <audio :src="resource.file" controls class="w-full"></audio>
                </div>

                <!-- Download Button & Stats -->
                <div class="flex items-center justify-between pt-6 border-t border-gray-100 mt-auto">
                  <button
                    v-if="resource.file"
                    type="button"
                    class="btn btn-primary !py-3 !px-6 !text-sm"
                    :disabled="downloadingSlug === resource.slug"
                    @click="downloadResource(resource)"
                  >
                    {{ downloadingSlug === resource.slug ? siteContent.getContent('resources_downloading', 'Downloading...') : siteContent.getContent('resources_download', 'Download') }}
                  </button>
                  <span v-if="resource.download_count" class="text-sm text-black/40 font-semibold">
                    {{ resource.download_count }} {{ siteContent.getContent('resources_downloads_count', 'downloads') }}
                  </span>
                </div>

                <!-- Share Row: same platform set as the article share row, sharing
                     a stable per-resource URL (?resource=<slug>) rather than a
                     Download-only affordance. -->
                <div class="flex items-center flex-wrap gap-1.5 pt-4 mt-4 border-t border-gray-100">
                  <span class="text-[9px] font-black uppercase tracking-widest text-black/30 mr-1">
                    {{ siteContent.getContent('resources_share_label', 'Share') }}
                  </span>
                  <button v-for="social in socialShareButtons" :key="social.name" type="button"
                    @click="social.action(resource)"
                    class="w-7 h-7 rounded-lg bg-neutral-offwhite flex items-center justify-center hover:scale-110 hover:bg-primary/10 transition-all"
                    :aria-label="`Share ${resource.title} on ${social.label}`">
                    <BrandIcon :name="social.name" class="w-3.5 h-3.5" />
                  </button>
                  <button type="button" @click="copyResourceLink(resource)"
                    class="w-7 h-7 rounded-lg bg-neutral-offwhite flex items-center justify-center hover:scale-110 hover:bg-primary/10 transition-all"
                    :aria-label="`Copy link to ${resource.title}`">
                    <Check v-if="copiedSlug === resource.slug" class="w-3.5 h-3.5 text-primary" />
                    <Link2 v-else class="w-3.5 h-3.5 text-black/50" />
                  </button>
                </div>
                <p v-if="shareToastSlug === resource.slug" role="status"
                  class="text-[11px] font-bold text-primary mt-2">
                  {{ shareToastMessage }}
                </p>
              </div>
            </article>
          </div>

          <!-- Empty State -->
          <div v-else
            class="text-center py-24 bg-neutral-offwhite/30 rounded-[3rem] border-2 border-dashed border-primary max-w-2xl mx-auto">
            <div
              class="w-20 h-20 bg-neutral-white rounded-2xl flex items-center justify-center mx-auto mb-6 shadow-sm border-2 border-primary">
              <Search class="w-10 h-10 text-primary" />
            </div>
            <h3 class="text-2xl font-bold text-secondary mb-2">{{ siteContent.getContent('resources_no_results', 'No Resources Found') }}</h3>
            <p class="text-black/50 font-bold mb-8">{{ siteContent.getContent('resources_no_results_subtitle', 'Try adjusting your search criteria.') }}</p>
            <button @click="search = ''; category = ''; language = ''; format = ''" class="btn btn-outline">{{ siteContent.getContent('resources_clear_filters', 'Clear all filters') }}</button>
          </div>

          <!-- Pagination -->
          <div v-if="pagination.next || pagination.previous" class="mt-20 flex justify-center gap-6">
            <button :disabled="!pagination.previous || loading" @click="prevPage"
              class="btn btn-outline px-8">{{ siteContent.getContent('resources_previous', 'Previous') }}</button>
            <button :disabled="!pagination.next || loading" @click="nextPage" class="btn btn-outline px-8">{{ siteContent.getContent('resources_next', 'Next') }}</button>
          </div>
        </section>

      </div>
    </div>
  </div>
</template>

<script setup>
  import { headingLead } from '@/utils/headings'
  import { ref, watch, onMounted, computed, nextTick } from 'vue'
  import { useRoute } from 'vue-router'
  import { useResourcesStore } from '@/store/resources'
  import { useSiteContent } from '@/composables/useSiteContent'
  import { api } from '@/utils/axios'
  import AppLoader from '@/components/common/AppLoader.vue'
  import BaseCTA from '@/components/common/BaseCTA.vue'
  import BrandIcon from '@/components/common/BrandIcon.vue'
  import {
    Search,
    ChevronDown,
    FileText,
    Link2,
    Check
  } from 'lucide-vue-next'
  import HelplineStatistics from '@/components/statistics/HelplineStatistics.vue'

  defineOptions({
    name: 'ResourcesPage'
  })

  const resourcesStore = useResourcesStore()
  const siteContent = useSiteContent('resources')
  const route = useRoute()
  const downloadingSlug = ref(null)

  const resources = ref([])
  const loading = ref(true)
  const search = ref('')
  const category = ref('')
  const language = ref('')
  const format = ref('')
  const categories = ref([])
  const pagination = ref({ count: 0, next: null, previous: null })
  const expandedDescriptions = ref({})

  onMounted(async () => {
    siteContent.fetchContent()
    fetchList()
    try {
      const cats = await resourcesStore.fetchCategories()
      categories.value = Array.isArray(cats) ? cats : []
    } catch (error) {
      console.error('Error loading resource categories:', error)
    }
  })

  // Filtered resources based on format (client-side filtering)
  const filteredResources = computed(() => {
    if (!format.value) return resources.value

    return resources.value.filter(resource => {
      if (format.value === 'audio') {
        return isAudio(resource)
      } else if (format.value === 'document') {
        return !isAudio(resource)
      }
      return true
    })
  })

  // Toggle description expansion
  function toggleDescription(resourceId) {
    expandedDescriptions.value[resourceId] = !expandedDescriptions.value[resourceId]
  }

  const page = ref(1)
  watch([category, language], () => fetchList(1))

  // Wait for a pause in typing rather than asking the server per letter.
  let searchTimer = null
  watch(search, () => {
    clearTimeout(searchTimer)
    searchTimer = setTimeout(() => fetchList(1), 300)
  })

  let latestList = 0
  async function fetchList(toPage = page.value) {
    const request = ++latestList
    page.value = toPage
    loading.value = true
    try {
      const params = { status: 'PUBLISHED' }
      if (toPage > 1) params.page = toPage
      if (search.value) params.search = search.value
      if (category.value) params.category = category.value
      if (language.value) params.language = language.value
      await resourcesStore.fetchResources(params)
      if (request !== latestList) return
      resources.value = Array.isArray(resourcesStore.resources) ? resourcesStore.resources : []
      pagination.value = resourcesStore.pagination || { count: 0, next: null, previous: null }
    } catch (error) {
      if (request !== latestList) return
      console.error('Error fetching resources:', error)
      resources.value = []
    } finally {
      if (request === latestList) loading.value = false
    }
  }

  async function downloadResource(resource) {
    if (!resource?.slug || !resource?.file) return
    // Open first: browsers block windows opened after waiting for the server.
    window.open(resource.file, '_blank', 'noopener,noreferrer')
    downloadingSlug.value = resource.slug
    try {
      const { data } = await api.resources.countDownload(resource.slug)
      resource.download_count = data.download_count
    } catch (error) {
      // The visitor has the file; only the count was missed.
      console.warn('Download not counted:', error.message)
    } finally {
      downloadingSlug.value = null
    }
  }

  // --- Share row -----------------------------------------------------------
  // Resources have no dedicated detail route, so the "stable per-resource URL"
  // is this same listing page with a `?resource=<slug>` query param (query
  // params — unlike hash fragments — are visible to the server/crawlers and
  // to this page's own onMounted/watch below, which scrolls to + highlights
  // the named card). Built from the canonical public base URL so a link
  // shared from a dev host/IP still resolves for the recipient.
  function getPublicOrigin() {
    const configuredBase = (import.meta.env.VITE_PUBLIC_BASE_URL || '').replace(/\/+$/, '')
    return configuredBase || (window.location.origin + (import.meta.env.BASE_URL || '/').replace(/\/+$/, ''))
  }

  function resourceShareUrl(resource) {
    return `${getPublicOrigin()}/resources?resource=${encodeURIComponent(resource.slug)}`
  }

  const copiedSlug = ref(null)
  const shareToastSlug = ref(null)
  const shareToastMessage = ref('')

  async function copyResourceLink(resource, message = 'Link copied') {
    const url = resourceShareUrl(resource)
    try {
      if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(url)
      } else {
        window.prompt('Copy this link:', url)
      }
    } catch (err) {
      window.prompt('Copy this link:', url)
    }
    copiedSlug.value = resource.slug
    shareToastSlug.value = resource.slug
    shareToastMessage.value = message
    setTimeout(() => {
      copiedSlug.value = null
      shareToastSlug.value = null
    }, 2500)
  }

  function shareResourceOnFacebook(resource) {
    window.open(`https://www.facebook.com/sharer/sharer.php?u=${encodeURIComponent(resourceShareUrl(resource))}`, '_blank', 'width=600,height=400')
  }

  function shareResourceOnTwitter(resource) {
    window.open(`https://twitter.com/intent/tweet?url=${encodeURIComponent(resourceShareUrl(resource))}&text=${encodeURIComponent(resource.title || '')}`, '_blank', 'width=600,height=400')
  }

  function shareResourceOnWhatsApp(resource) {
    window.open(`https://wa.me/?text=${encodeURIComponent((resource.title ? resource.title + ' - ' : '') + resourceShareUrl(resource))}`, '_blank')
  }

  function shareResourceOnLinkedIn(resource) {
    window.open(`https://www.linkedin.com/sharing/share-offsite/?url=${encodeURIComponent(resourceShareUrl(resource))}`, '_blank', 'width=600,height=500')
  }

  function shareResourceOnTelegram(resource) {
    window.open(`https://t.me/share/url?url=${encodeURIComponent(resourceShareUrl(resource))}&text=${encodeURIComponent(resource.title || '')}`, '_blank')
  }

  function shareResourceByEmail(resource) {
    window.location.href = `mailto:?subject=${encodeURIComponent(resource.title || 'Sauti 116 resource')}&body=${encodeURIComponent(resourceShareUrl(resource))}`
  }

  // Instagram and TikTok have no web share-intent URL. Prefer the native
  // share sheet (surfaces the visitor's installed apps, Instagram/TikTok
  // included); fall back to copy-link with an explicit toast so the button
  // never silently does nothing.
  async function shareResourceViaNativeOrCopy(resource, platformLabel) {
    const url = resourceShareUrl(resource)
    if (navigator.share) {
      try {
        await navigator.share({ title: resource.title || 'Sauti 116 resource', url })
        return
      } catch (err) {
        if (err?.name === 'AbortError') return
      }
    }
    await copyResourceLink(resource, `Link copied — paste it in ${platformLabel}`)
  }

  const shareResourceOnInstagram = (resource) => shareResourceViaNativeOrCopy(resource, 'Instagram')
  const shareResourceOnTikTok = (resource) => shareResourceViaNativeOrCopy(resource, 'TikTok')

  const socialShareButtons = [
    { name: 'facebook', label: 'Facebook', action: shareResourceOnFacebook },
    { name: 'x', label: 'X', action: shareResourceOnTwitter },
    { name: 'whatsapp', label: 'WhatsApp', action: shareResourceOnWhatsApp },
    { name: 'linkedin', label: 'LinkedIn', action: shareResourceOnLinkedIn },
    { name: 'telegram', label: 'Telegram', action: shareResourceOnTelegram },
    { name: 'instagram', label: 'Instagram', action: shareResourceOnInstagram },
    { name: 'tiktok', label: 'TikTok', action: shareResourceOnTikTok },
    { name: 'email', label: 'Email', action: shareResourceByEmail },
  ]

  // Scroll to + highlight the resource named by ?resource=<slug> (from a
  // shared card link) once the list has loaded.
  watch(filteredResources, async (list) => {
    if (!route.query.resource || !list.length) return
    await nextTick()
    const el = document.getElementById(`resource-${route.query.resource}`)
    if (el) el.scrollIntoView({ behavior: 'smooth', block: 'center' })
  }, { once: true })

  function nextPage() {
    if (pagination.value.next) fetchList(page.value + 1)
  }

  function prevPage() {
    if (pagination.value.previous) fetchList(page.value - 1)
  }

  function isAudio(resource) {
    const type = (resource.file_type || '').toLowerCase()
    const url = (resource.file || '').toLowerCase()
    const exts = ['mp3', 'm4a', 'wav', 'ogg']
    return exts.some(ext => type.includes(ext) || url.endsWith(`.${ext}`))
  }
</script>

<style scoped>
/* Hero Banner */
/* Hero banner styles are global now — see .hero-banner et al. in main.css */

</style>
