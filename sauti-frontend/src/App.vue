<template>
  <div id="app" class="flex flex-col min-h-screen" :style="themeStyles">

    <AppHeader />



    <!-- Mobile Emergency FAB (P1 Reachability) -->
    <!-- Left off the report page: it covered the form's Send button, and the
         page has its own Call 116 and chat buttons. -->
    <div v-if="!onReportForm" class="fixed bottom-20 right-4 z-[70] lg:hidden">
      <a :href="`tel:${settingsStore.settings.hotline_number || '116'}`"
        class="flex flex-col items-center justify-center w-14 h-14 bg-emergency text-neutral-white rounded-full shadow-[0_0_30px_rgba(198,40,40,0.4)] animate-emergency-glow border-2 border-white/20 no-underline">
        <PhoneIcon class="w-6 h-6" stroke-width="2.5" />
        <span class="text-[8px] font-black uppercase mt-0.5 leading-none">116</span>
      </a>
    </div>

    <main id="main-content" class="flex-grow" role="main">
      <router-view v-slot="{ Component }">
        <Transition name="fade" mode="out-in">
          <component :is="Component" />
        </Transition>
      </router-view>
    </main>

    <AppFooter />

    <div :class="{ 'hidden lg:block': onReportForm }">
      <FloatingChatBot />
    </div>
  </div>
</template>

<script setup>
  import { onMounted } from 'vue'
  import { useRoute } from 'vue-router'
  import AppHeader from '@/components/layout/AppHeader.vue'
  import AppFooter from '@/components/layout/AppFooter.vue'
  import FloatingChatBot from '@/components/giz/FloatingChatBot.vue'
  import { XMarkIcon, PhoneIcon } from '@heroicons/vue/24/outline'

  // Import Giz styles
  import '@/assets/giz-css/giz-scoped.css'
  import { useSettingsStore } from '@/store/settings'
  import { computed } from 'vue'

  const route = useRoute()
  const onReportForm = computed(() => route.path.replace(/\/$/, '') === '/report')

  const settingsStore = useSettingsStore()
  const orgProfile = computed(() => settingsStore.orgProfile)

  function quickExit() {
    // Redirect to google and replace state to prune history
    window.location.replace('https://www.google.com')
  }

  function hexToRgb(hex) {
    if (!hex) return null
    hex = hex.replace('#', '')
    if (hex.length === 3) {
      hex = hex.split('').map(c => c + c).join('')
    }
    const r = parseInt(hex.substring(0, 2), 16)
    const g = parseInt(hex.substring(2, 4), 16)
    const b = parseInt(hex.substring(4, 6), 16)
    return isNaN(r) || isNaN(g) || isNaN(b) ? null : `${r} ${g} ${b}`
  }

  const themeStyles = computed(() => {
    if (!orgProfile.value) return {}

    const styles = {
      '--color-primary': hexToRgb(orgProfile.value.primary_color || '#0066A3'),
      '--color-secondary': hexToRgb(orgProfile.value.secondary_color || '#0F172A'),
      '--color-hotline': hexToRgb(orgProfile.value.hotline_color || '#EA580C'),
      '--color-emergency': hexToRgb(orgProfile.value.emergency_color || '#C62828'),
    }

    // Add all granular brand colors as dynamic variables mapping to --color-* channels
    if (orgProfile.value.brand_colors && Array.isArray(orgProfile.value.brand_colors)) {
      orgProfile.value.brand_colors.forEach(c => {
        const key = `--color-${c.id.replace(/_/g, '-')}`
        const rgb = hexToRgb(c.value)
        if (rgb) {
          styles[key] = rgb
        }
      })
    }

    return styles
  })

  onMounted(() => {
    console.log('Sauti Frontend Loaded')
    // Fire-and-forget: renders immediately with cached data, fetches fresh in background
    settingsStore.fetchGlobalSettings().catch(err => {
      console.error('Background settings fetch failed:', err)
    })
  })
</script>

<style>

  .fade-enter-active,
  .fade-leave-active {
    transition: opacity 0.3s ease;
  }

  .fade-enter-from,
  .fade-leave-to {
    opacity: 0;
  }
</style>
