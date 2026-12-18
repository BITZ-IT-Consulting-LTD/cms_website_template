<template>
  <header ref="headerEl" :class="mobileMenuOpen ? 'z-[80]' : 'z-50'"
    class="absolute top-0 left-0 right-0 bg-white/95 backdrop-blur-md shadow-sm transition-all duration-300">
    <!-- Skip link handled in App.vue for better first-element accessibility -->
    <nav class="w-full px-4 sm:px-6 2xl:px-12" aria-label="Main Navigation">
      <div class="flex items-center justify-between gap-3" style="height: clamp(60px, 5vw + 40px, 80px);">
        <!-- Logo + Brand Name. The name is dropped where the full menu needs the room. -->
        <router-link to="/" class="flex items-center gap-2 group no-underline min-w-0 xl:shrink-0"
          :aria-label="brandName">
          <img src="/assets/sauti-logo.jpeg" alt="" class="h-10 lg:h-12 w-auto object-contain shrink-0" />
          <span class="text-base sm:text-xl 2xl:text-2xl font-black text-secondary tracking-tight truncate xl:hidden min-[1700px]:inline">{{ brandName }}</span>
        </router-link>

        <!-- Full menu: only from 1280px, where all nine links fit next to the buttons -->
        <div class="hidden xl:flex flex-1 items-center justify-center gap-4 2xl:gap-6">
          <router-link v-for="link in navLinks" :key="link.to" :to="link.to"
            class="text-neutral-black font-semibold transition-all duration-300 hover:text-primary relative py-2 after:absolute after:bottom-0 after:left-0 after:right-0 after:h-0.5 after:bg-primary after:scale-x-0 after:transition-transform after:duration-300 hover:after:scale-x-100 whitespace-nowrap text-base 2xl:text-lg"
            active-class="text-primary !after:scale-x-100">
            {{ link.label }}
          </router-link>
        </div>

        <!-- Right Actions -->
        <div class="flex items-center gap-2 2xl:gap-3 shrink-0">
          <BaseCTA :href="`tel:${settings.hotline_number || '116'}`" variant="emergency" external
            class="!rounded-full !px-4 2xl:!px-6 !py-2.5 shadow-lg hover:shadow-xl gap-2 !border-0 flex items-center group"
            :aria-label="siteContent.getContent('header_call_aria', 'Call Emergency Helpline 116')">
            <Phone class="w-4 h-4 text-white group-hover:rotate-12 transition-transform" stroke-width="2.5" />
            <span class="text-xs 2xl:text-sm font-bold whitespace-nowrap">{{ siteContent.getContent('header_call_button', 'Call 116') }}</span>
          </BaseCTA>

          <BaseCTA to="/report" variant="primary"
            class="!hidden md:!inline-flex !rounded-full !px-4 2xl:!px-6 !py-2.5 !text-xs 2xl:!text-sm !font-bold !bg-[#006837] hover:!bg-[#005529] !border-0 text-white shadow-lg hover:shadow-xl whitespace-nowrap">
            {{ siteContent.getContent('header_report_button', 'Report a case') }}
          </BaseCTA>

          <button ref="menuButton" type="button"
            class="xl:hidden inline-flex items-center justify-center w-11 h-11 rounded-full text-secondary hover:bg-primary/10 focus:outline-none focus-visible:ring-2 focus-visible:ring-primary"
            :aria-expanded="mobileMenuOpen" aria-controls="mobile-menu"
            :aria-label="mobileMenuOpen ? 'Close menu' : 'Open menu'" @click="mobileMenuOpen = !mobileMenuOpen">
            <X v-if="mobileMenuOpen" class="w-6 h-6" />
            <Menu v-else class="w-6 h-6" />
          </button>
        </div>
      </div>

      <!-- Menu for phones, tablets and small laptops -->
      <div v-if="mobileMenuOpen" id="mobile-menu"
        class="xl:hidden border-t border-black/5 py-3 overflow-y-auto"
        style="max-height: calc(100vh - var(--header-height, 70px));">
        <ul class="grid sm:grid-cols-2 lg:grid-cols-3 gap-1">
          <li v-for="link in navLinks" :key="link.to">
            <router-link :to="link.to"
              class="block px-4 py-3 rounded-xl text-base font-semibold text-neutral-black hover:text-primary hover:bg-primary/5"
              active-class="text-primary bg-primary/10" @click="mobileMenuOpen = false">
              {{ link.label }}
            </router-link>
          </li>
        </ul>
        <BaseCTA to="/report" variant="primary" @click="mobileMenuOpen = false"
          class="md:!hidden w-full mt-3 !rounded-full !py-3 !text-sm !font-bold !bg-[#006837] !border-0 text-white">
          {{ siteContent.getContent('header_report_button', 'Report a case') }}
        </BaseCTA>
      </div>
    </nav>
  </header>
</template>

<script setup>
  import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
  import { useRoute } from 'vue-router'
  import { useSettingsStore } from '@/store/settings'
  import { useSiteContent } from '@/composables/useSiteContent'
  import BaseCTA from '@/components/common/BaseCTA.vue'
  import { Phone, Menu, X } from 'lucide-vue-next'

  const settingsStore = useSettingsStore()
  const siteContent = useSiteContent('header')
  const route = useRoute()
  const mobileMenuOpen = ref(false)
  const headerEl = ref(null)
  const menuButton = ref(null)

  const settings = computed(() => settingsStore.settings)
  const brandName = computed(() => siteContent.getContent('header_brand_name', 'Sauti 116 Helpline'))

  // Navigation links - customizable via CMS
  const navLinks = computed(() => [
    { to: '/', label: siteContent.getContent('header_nav_home', 'Home') },
    { to: '/about', label: siteContent.getContent('header_nav_about', 'Who We Are') },
    { to: '/operations', label: siteContent.getContent('header_nav_operations', 'Operations') },
    { to: '/videos', label: siteContent.getContent('header_nav_videos', 'Videos') },
    { to: '/blogs', label: siteContent.getContent('header_nav_blogs', 'Blogs') },
    { to: '/news', label: siteContent.getContent('header_nav_news', 'News') },
    { to: '/resources', label: siteContent.getContent('header_nav_resources', 'Resources') },
    { to: '/faqs', label: siteContent.getContent('header_nav_faqs', 'FAQs') },
    { to: '/contact', label: siteContent.getContent('header_nav_contact', 'Contact Us') }
  ])

  watch(() => route.fullPath, () => { mobileMenuOpen.value = false })

  function onKeydown(event) {
    if (event.key !== 'Escape' || !mobileMenuOpen.value) return
    mobileMenuOpen.value = false
    menuButton.value?.focus()
  }

  function onPointerDown(event) {
    if (mobileMenuOpen.value && !headerEl.value?.contains(event.target)) mobileMenuOpen.value = false
  }

  // Height of the bar itself (not the open menu), used to size the menu.
  function updateHeaderHeight() {
    const bar = headerEl.value?.querySelector('nav > div')
    if (bar) document.documentElement.style.setProperty('--header-height', `${bar.offsetHeight}px`)
  }

  onMounted(() => {
    siteContent.fetchContent()
    updateHeaderHeight()
    window.addEventListener('resize', updateHeaderHeight)
    document.addEventListener('keydown', onKeydown)
    document.addEventListener('pointerdown', onPointerDown)
  })

  onUnmounted(() => {
    window.removeEventListener('resize', updateHeaderHeight)
    document.removeEventListener('keydown', onKeydown)
    document.removeEventListener('pointerdown', onPointerDown)
  })
</script>
